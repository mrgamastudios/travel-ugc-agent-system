import json
from datetime import date
import streamlit as st
from brazen_hub.integration import parse_csv, merchant_catalog, queue, export_approved, production_pack
from brazen_hub.review import render

def campaign_panel():
    st.header("Brazen — Campaign command centre")
    st.caption("Local CSV import • Review gates • Canva and Shopify handoff • Nothing publishes")
    uploads = st.file_uploader("Campaign CSVs from Drive / Canva", type=["csv"], accept_multiple_files=True, key="campaign_csvs")
    catalog = st.file_uploader("Private verified merchant JSON", type=["json"], key="merchant_catalog")
    if not uploads:
        st.info("Import your existing 90-day content calendar to start.")
        return
    try:
        merchants = merchant_catalog(catalog.getvalue()) if catalog else {}
        rows = [row for f in uploads for row in parse_csv(f.getvalue())]
        today = date.today()
        items = queue(rows, merchants, today)
    except (ValueError, UnicodeError) as exc:
        st.error(str(exc))
        return
    ready = [i for i in items if not i["issues"]]
    a,b,c = st.columns(3)
    a.metric("Campaigns", len(items))
    b.metric("Review required", len(items)-len(ready))
    c.metric("Approved for manual production", len(ready))
    query = st.text_input("Search campaigns").casefold()
    st.dataframe([{"Date":i["row"].get("Date"),"Merchant":i["row"].get("Merchant_Name"),"Headline":i["row"].get("Headline_Hook"),"Status":"Review required" if i["issues"] else "Approved","Flags":"; ".join(i["issues"])} for i in items if query in " ".join(i["row"].values()).casefold()], use_container_width=True)
    # HTML uses full review status, not the older standalone validator alone.
    st.download_button("Export review report (JSON)", json.dumps(items, ensure_ascii=False, indent=2), "campaign-review.json", "application/json")
    if ready:
        st.download_button("Canva CSV — approved rows only", export_approved(items), "canva-approved.csv", "text/csv")
        selected = st.selectbox("Select approved campaign", range(len(ready)), format_func=lambda i: ready[i]["row"].get("Headline_Hook",""))
        pack = production_pack(ready[selected])
        st.download_button("Download production pack", json.dumps(pack, ensure_ascii=False, indent=2), "production-pack.json", "application/json")
        st.download_button("Shopify landing page HTML draft", pack["shopify_draft"]["body"], "landing-draft.html", "text/html")
        if st.button("Use selected campaign in script studio"):
            st.session_state["content_idea"] = pack["headline"]
            st.success("Campaign selected. Open Script & Video.")
    else:
        st.warning("No campaigns have passed review. Correct the source CSV and upload again. No automatic approval.")
