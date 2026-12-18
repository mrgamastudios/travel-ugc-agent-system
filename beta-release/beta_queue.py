#!/usr/bin/env python3
"""Offline beta release planner: generates tasks, never sends, spends or publishes."""
from __future__ import annotations
import argparse
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
STATES = {"ready", "blocked", "in_progress", "done"}
ENTRY_STATES = {"received", "pending", "forecast", "refunded"}
ENTRY_KINDS = {"service", "affiliate", "store", "other"}

def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)

def parse_date(value):
    return date.fromisoformat(value)

def money(value):
    v = Decimal(str(value))
    if not v.is_finite() or v < 0 or v != v.quantize(Decimal("0.01")):
        raise ValueError("Amounts must be nonnegative GBP, no more than two decimal places")
    return v

def valid_link_evidence(evidence, as_of):
    """Require an evidence record. This does not independently contact external websites."""
    if not isinstance(evidence, dict):
        return False
    try:
        url = urlsplit(evidence.get("url", ""))
        checked = parse_date(evidence["checked_on"])
        return (url.scheme == "https" and bool(url.hostname)
                and evidence.get("result") == "verified" and bool(evidence.get("source"))
                and 0 <= (as_of - checked).days <= 7)
    except (ValueError, KeyError, TypeError):
        return False

def valid_approval(approval, task_id, as_of):
    if not isinstance(approval, dict):
        return False
    try:
        return (approval.get("approved") is True and approval.get("scope") == task_id
                and bool(approval.get("approver")) and bool(approval.get("reference"))
                and parse_date(approval["date"]) <= as_of)
    except (KeyError, ValueError, TypeError):
        return False

def validate(config, ledger):
    errors = []
    try:
        deadline = parse_date(config["release"]["deadline"])
        if config["release"]["currency"] != "GBP" or money(config["release"]["daily_cash_target"]) <= 0:
            errors.append("Daily cash target must be a positive GBP amount")
        agents = [a["id"] for a in config["agents"]]
        tasks = config["tasks"]
        ids = [t["id"] for t in tasks]
        if len(set(agents)) != len(agents) or len(set(ids)) != len(ids):
            errors.append("Duplicate agent or task ID")
        by_id = {t["id"]: t for t in tasks}
        for t in tasks:
            name = t["id"]
            if t["agent"] not in agents:
                errors.append(f"{name}: unknown agent")
            if t["status"] not in STATES or not isinstance(t["external"], bool):
                errors.append(f"{name}: invalid status or external flag")
            if parse_date(t["due"]) > deadline:
                errors.append(f"{name}: due after deadline")
            if not isinstance(t["priority"], int) or t["priority"] < 0:
                errors.append(f"{name}: invalid priority")
            for dep in t["dependencies"]:
                if dep not in by_id or dep == name:
                    errors.append(f"{name}: invalid dependency {dep}")
            if t["external"] and t["status"] == "done":
                completed = parse_date(t["completed_on"])
                if not valid_approval(t.get("approval"), name, completed):
                    errors.append(f"{name}: completed external task has no valid approval record")
                # Historical link evidence is checked against a separately recorded completed_on date.
                if t.get("requires_verified_link") and not valid_link_evidence(t.get("link_evidence"), parse_date(t["completed_on"])):
                    errors.append(f"{name}: completed external task has no verified link evidence")
        visiting, visited = set(), set()
        def visit(task_id):
            if task_id in visiting:
                return True
            if task_id in visited:
                return False
            visiting.add(task_id)
            cycle = any(visit(d) for d in by_id[task_id]["dependencies"] if d in by_id)
            visiting.remove(task_id)
            visited.add(task_id)
            return cycle
        if any(visit(t) for t in ids):
            errors.append("Cyclic task dependencies")
        seen = set()
        for e in ledger["entries"]:
            if not e["id"] or e["id"] in seen:
                errors.append("Cash entry ID missing or duplicated")
            seen.add(e["id"])
            parse_date(e["date"])
            money(e["amount"])
            if e["status"] not in ENTRY_STATES or e["kind"] not in ENTRY_KINDS:
                errors.append(f"{e['id']}: invalid status or kind")
            if e["status"] in {"received", "refunded"} and not e.get("receipt_reference"):
                errors.append(f"{e['id']}: confirmed cash needs a receipt reference")
    except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
        errors.append(f"Invalid data: {exc}")
    return errors

def gate(task, tasks_by_id, as_of):
    if task["status"] == "done":
        return "done", []
    missing = [d for d in task["dependencies"] if tasks_by_id[d]["status"] != "done"]
    blockers = [f"dependency:{d}" for d in missing]
    if task["external"]:
        if not valid_approval(task.get("approval"), task["id"], as_of):
            blockers.append("explicit human approval")
        if task.get("requires_verified_link") and not valid_link_evidence(task.get("link_evidence"), as_of):
            blockers.append("recent verified link and eligibility evidence")
    if task["status"] == "blocked" and not blockers:
        blockers.append("manual review to move blocked task to ready")
    return ("blocked" if blockers else "ready"), blockers

def build_report(config, ledger, as_of):
    errors = validate(config, ledger)
    if errors:
        raise ValueError("; ".join(errors))
    cash = Decimal("0")
    for e in ledger["entries"]:
        if parse_date(e["date"]) == as_of:
            if e["status"] == "received":
                cash += money(e["amount"])
            elif e["status"] == "refunded":
                cash -= money(e["amount"])
    target = money(config["release"]["daily_cash_target"])
    by_id = {t["id"]: t for t in config["tasks"]}
    ready, blocked = [], []
    for t in sorted(config["tasks"], key=lambda v: (v["priority"], v["due"], v["id"])):
        state, blockers = gate(t, by_id, as_of)
        if state == "done":
            continue
        row = {k:t[k] for k in ("id","agent","title","due","priority","external")}
        row["overdue"] = parse_date(t["due"]) < as_of
        if blockers:
            row["blockers"] = blockers
            blocked.append(row)
        else:
            # External-ready still means manual execution only.
            row["next_step"] = "manual approved action" if t["external"] else "prepare or review offline"
            ready.append(row)
    return {"as_of":str(as_of),"version":config["release"]["version"],"deadline":config["release"]["deadline"],
            "cash_target_gbp":str(target), "recorded_net_cash_gbp":str(cash),
            "cash_gap_gbp":str(max(Decimal("0"), target-cash)),
            "note":"Only recorded receipts minus refunds count. This is not a bank reconciliation or sales guarantee.",
            "ready":ready,"blocked":blocked}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, default=ROOT/"release-config.json")
    p.add_argument("--ledger", type=Path, default=ROOT/"cash-ledger.json")
    p.add_argument("--date", type=date.fromisoformat, default=datetime.now(ZoneInfo("Europe/London")).date())
    p.add_argument("--validate-only", action="store_true")
    args = p.parse_args()
    try:
        config, ledger = read_json(args.config), read_json(args.ledger)
        errors = validate(config, ledger)
        if errors:
            raise ValueError("; ".join(errors))
        print("Validation passed" if args.validate_only else json.dumps(build_report(config,ledger,args.date), indent=2))
    except (OSError, ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
