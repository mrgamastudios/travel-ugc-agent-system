"""Safe local handoff from campaign review to production. No publishing."""
import csv
import io
import json
import html
from datetime import date
from urllib.parse import urlsplit
from brazen_hub.review import review

def parse_csv(raw):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
        raise ValueError("CSV requires unique column headers")
    if "Headline_Hook" not in reader.fieldnames:
        raise ValueError("CSV requires Headline_Hook; map source columns first")
    rows = []
    for row in reader:
        if None in row:
            raise ValueError("CSV has more values than headers")
        rows.append({k: v or "" for k, v in row.items()})
    return rows

def merchant_catalog(raw):
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("Merchant catalogue must be an object keyed by ID")
    for mid, merchant in data.items():
        if not mid.isdecimal() or not isinstance(merchant, dict):
            raise ValueError("Invalid merchant record")
        if not isinstance(merchant.get("name"), str) or not isinstance(merchant.get("approved_url"), str):
            raise ValueError("Merchant name and approved_url required")
    return data

def campaign_issues(row, merchants, today):
    issues = review(row, merchants, today)
    # Fail closed for unsupported affiliate networks, even if the imported row says approved.
    external = any(row.get(k) for k in ("Affiliate_Link", "Affiliate_URL", "Tracking_Link", "Referral_Link", "Affiliate_Network"))
    if external and not row.get("Awin_MID"):
        issues.append("External network needs separately verified workflow")
    if row.get("Awin_MID"):
        if row.get("Merchant_Terms_Approved") != "yes":
            issues.append("Merchant terms and campaign permission need review")
        try:
            verified = date.fromisoformat(row.get("Offer_Verified_Date", ""))
            if verified != today:
                issues.append("Recheck merchant/link today")
        except ValueError:
            issues.append("Missing offer verification date")
    return list(dict.fromkeys(issues))

def queue(rows, merchants, today):
    return [{"row": r, "issues": campaign_issues(r, merchants, today)} for r in rows]

def export_approved(items):
    rows = [x["row"] for x in items if not x["issues"]]
    if not rows:
        return b""
    keys = list(dict.fromkeys(k for r in rows for k in r))
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=keys)
    writer.writeheader()
    # Protect spreadsheet opening against formula injection.
    def safe(v):
        return "'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")) else v
    writer.writerows({k: safe(v) for k, v in r.items()} for r in rows)
    return buf.getvalue().encode("utf-8-sig")

def landing_draft(item):
    if item["issues"]:
        raise ValueError("Resolve campaign issues before creating a landing-page draft")
    row = item["row"]
    esc = lambda v: html.escape(str(v or ""), quote=True)
    title = row.get("Headline_Hook", "")
    url = row.get("Affiliate_Tracking_URL", "")
    if url and urlsplit(url).scheme != "https":
        raise ValueError("HTTPS required")
    link = ('<p><strong>AD / PUBLICIDADE — Affiliate link / Link de afiliado.</strong></p>'
            '<p><a rel="sponsored nofollow noopener" href="' + esc(url) + '">'
            + esc(row.get("Call_To_Action") or "Visit merchant") + '</a></p>') if url else ""
    return {"title": title, "isPublished": False,
            "body": "<h2>"+esc(title)+"</h2><p>"+esc(row.get("Caption_EN"))+
                    '</p><p lang="pt-BR">'+esc(row.get("Caption_PTBR"))+"</p>"+link}

def production_pack(item):
    if item["issues"]:
        raise ValueError("Campaign needs review")
    row = item["row"]
    return {"status":"manual_production_only", "headline":row.get("Headline_Hook"),
            "captions":{"en":row.get("Caption_EN"),"pt_br":row.get("Caption_PTBR")},
            "voice_scripts":{"en":row.get("Voiceover_EN") or row.get("Script_EN"),
                             "pt_br":row.get("Voiceover_PTBR") or row.get("Script_PTBR")},
            "canva":{"format":row.get("Canva_Template_Format"),"visual_direction":row.get("Visual_Direction_for_Canva")},
            "shopify_draft":landing_draft(item)}
