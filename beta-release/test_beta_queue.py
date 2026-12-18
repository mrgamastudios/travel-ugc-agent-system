import copy
from datetime import date
import unittest
from beta_queue import ROOT, read_json, validate, build_report, valid_link_evidence

class QueueTests(unittest.TestCase):
    def setUp(self):
        self.cfg = read_json(ROOT/"release-config.json")
        self.ledger = {"entries":[]}
        self.day = date(2026,12,18)
    def test_default_valid(self):
        self.assertEqual([],validate(self.cfg,self.ledger))
    def test_cash_gap_excludes_potential(self):
        self.ledger["entries"] = [
            {"id":"a","date":str(self.day),"kind":"service","status":"received","amount":100,"receipt_reference":"invoice-001"},
            {"id":"b","date":str(self.day),"kind":"affiliate","status":"pending","amount":90},
            {"id":"c","date":str(self.day),"kind":"store","status":"forecast","amount":40},
            {"id":"d","date":str(self.day),"kind":"store","status":"refunded","amount":10,"receipt_reference":"refund-001"}
        ]
        report=build_report(self.cfg,self.ledger,self.day)
        self.assertEqual("90",report["recorded_net_cash_gbp"])
        self.assertEqual("70",report["cash_gap_gbp"])
    def test_approval_required(self):
        task=next(t for t in self.cfg["tasks"] if t["id"]=="outreach-send")
        task["status"]="ready"
        next(t for t in self.cfg["tasks"] if t["id"]=="outreach-draft")["status"]="done"
        report=build_report(self.cfg,self.ledger,self.day)
        self.assertIn("explicit human approval",next(t for t in report["blocked"] if t["id"]==task["id"])["blockers"])
    def test_external_task_never_executes(self):
        task=next(t for t in self.cfg["tasks"] if t["id"]=="outreach-send")
        task.update(status="ready",approval={"approved":True,"scope":"outreach-send","approver":"owner","reference":"review-001","date":str(self.day)})
        next(t for t in self.cfg["tasks"] if t["id"]=="outreach-draft")["status"]="done"
        report=build_report(self.cfg,self.ledger,self.day)
        self.assertEqual("manual approved action",next(t for t in report["ready"] if t["id"]==task["id"])["next_step"])
    def test_bad_link(self):
        self.assertFalse(valid_link_evidence({"url":"http://example.com","checked_on":str(self.day),"result":"verified","source":"stub"},self.day))
        self.assertFalse(valid_link_evidence({"url":"https://example.com","checked_on":"2026-12-01","result":"verified","source":"stub"}, self.day))
    def test_no_fake_receipts(self):
        self.ledger["entries"]=[{"id":"no","date":str(self.day),"kind":"service","status":"received","amount":160}]
        self.assertTrue(validate(self.cfg,self.ledger))
    def test_cycle(self):
        self.cfg["tasks"][1]["dependencies"]=["outreach-draft"]
        self.assertIn("Cyclic task dependencies", validate(self.cfg,self.ledger))
    def test_deadline(self):
        self.cfg["tasks"][0]["due"]="2027-01-02"
        self.assertTrue(validate(self.cfg,self.ledger))

if __name__=="__main__":
    unittest.main()
