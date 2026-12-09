#!/usr/bin/env python3
"""Local-first campaign review; no publishing or external API requests."""
import argparse, csv, html, json, re
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from datetime import date

def load(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def review(row, merchants, today):
    issues=[]
    mid=(row.get("Awin_MID") or "").strip()
    name=(row.get("Merchant_Name") or "").strip()
    url=(row.get("Affiliate_Tracking_URL") or "").strip()
    if name or mid or url:
        merchant=merchants.get(mid)
        if not merchant or merchant.get("name","").casefold()!=name.casefold():
            issues.append("Merchant name/ID not verified")
        try:
            u=urlsplit(url); q=parse_qs(u.query)
            if u.scheme!="https" or u.hostname not in ("www.awin1.com","awin1.com") or (q.get("awinmid") or q.get("mid") or [""])[0]!=mid:
                issues.append("Tracking URL mismatch")
            if merchant and url!=merchant.get("approved_url"):
                issues.append("Link not explicitly approved")
        except ValueError:
            issues.append("Invalid tracking URL")
        if not row.get("Compliance_Disclosure"):
            issues.append("Missing disclosure")
        if (row.get("Promo_Code") or "").strip() and row.get("Promo_Verified")!="yes":
            issues.append("Offer/code needs verification")
    elif row.get("Partner_Tag"):
        issues.append("Partnership unverified")
    try:
        if date.fromisoformat(row.get("Date",""))<today:
            issues.append("Past scheduled date")
    except ValueError:
        issues.append("Invalid or missing schedule date")
    if not row.get("Headline_Hook"):
        issues.append("Missing hook")
    if row.get("Content_Approved")!="yes":
        issues.append("Content/media review required")
    return issues

def render(rows, merchants, today):
    counts={"Review required":0,"Approved for manual production":0}
    out=[]
    esc=lambda x:html.escape(str(x or ""),quote=True)
    for row in rows:
        issues=review(row,merchants,today)
        status="Review required" if issues else "Approved for manual production"
        counts[status]+=1
        out.append("<tr>"+"".join("<td>"+esc(v)+"</td>" for v in (row.get("Date"),row.get("Merchant_Name") or row.get("Content_Pillar"),row.get("Headline_Hook"),status,"; ".join(issues)))+"</tr>")
    cards="".join("<article><strong>"+str(v)+"</strong><span>"+esc(k)+"</span></article>" for k,v in counts.items())
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Brazen Creator OS</title><style>
body{font:16px system-ui;background:#07152e;color:#eef4ff;margin:0;padding:clamp(16px,4vw,48px)}h1{font-size:clamp(28px,5vw,48px);margin:0}p{color:#b9cce4}section{display:flex;gap:16px;flex-wrap:wrap;margin:24px 0}article{background:#132544;border:1px solid #31435e;border-radius:14px;padding:22px;flex:1;min-width:160px}strong{display:block;font-size:40px;color:#56d9f5}span{display:block}input{font:inherit;padding:12px;border-radius:8px;width:min(95%,460px);margin:12px 0}main{overflow:auto}table{border-collapse:collapse;width:100%;min-width:750px}th,td{text-align:left;padding:12px;border-bottom:1px solid #31435e;vertical-align:top}th{color:#56d9f5}footer{margin-top:24px;color:#b9cce4}</style><h1>BRAZEN / OS</h1><p>Local campaign review • """+esc(today)+""" • No automatic publishing</p><section>"""+cards+"""</section><label for="filter">Search campaign queue</label><br><input id="filter" placeholder="Merchant, title, status…"><main><table><thead><tr><th>Date</th><th>Merchant / pillar</th><th>Hook</th><th>Status</th><th>Review flags</th></tr></thead><tbody>"""+''.join(out)+"""</tbody></table></main><footer>Approval is a local editorial flag, not a guarantee of offer validity. Recheck merchant terms and prices before publication.</footer><script>document.getElementById('filter').addEventListener('input',e=>{for(const r of document.querySelectorAll('tbody tr'))r.hidden=!r.textContent.toLowerCase().includes(e.target.value.toLowerCase())})</script></html>"""

def selftest():
    row={"Awin_MID":"123","Merchant_Name":"Example","Affiliate_Tracking_URL":"https://www.awin1.com/awclick.php?mid=123&id=1","Compliance_Disclosure":"Ad","Date":"2099-01-01","Headline_Hook":"Example","Content_Approved":"yes"}
    merchants={"123":{"name":"Example","approved_url":row["Affiliate_Tracking_URL"]}}
    assert not review(row,merchants,date(2026,12,9))
    assert review(dict(row,Awin_MID="999"),merchants,date(2026,12,9))
    assert review(dict(row,Promo_Code="SAVE"),merchants,date(2026,12,9))
    assert review(dict(row,Date="2020-01-01"),merchants,date(2026,12,9))
    assert "&lt;script&gt;" in render([dict(row,Headline_Hook="<script>")],merchants,date(2026,12,9))
    print("5 checks passed")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("csvs",nargs="*")
    p.add_argument("--merchants",type=Path)
    p.add_argument("--output",type=Path,default=Path("private-output/dashboard.html"))
    p.add_argument("--selftest",action="store_true")
    a=p.parse_args()
    if a.selftest:
        selftest(); return
    if not a.csvs: p.error("Provide at least one local CSV")
    merchants=json.loads(a.merchants.read_text(encoding="utf-8")) if a.merchants else {}
    rows=[row for path in a.csvs for row in load(path)]
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(render(rows,merchants,date.today()),encoding="utf-8")
    print(f"Reviewed {len(rows)} rows; dashboard: {a.output}")
if __name__=="__main__":
    main()
