# Brazen Creator Stack OS — unified review branch

Combines the existing Phase 1 script/video studio and Brazen affiliate review engine in one local Streamlit application. Existing draft PRs remain separate; no publishing or deployments are performed.

## Run locally (Mac)
```bash
git clone https://github.com/mrgamastudios/travel-ugc-agent-system.git
cd travel-ugc-agent-system
git switch creator-os-unified
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
python brazen_hub/review.py --selftest
streamlit run app.py --server.address 127.0.0.1
```

Install FFmpeg and Ollama separately; see docs/CREATOR_OS.md. Campaign review itself needs neither. Local model and voice synthesis may require additional setup and an eligible ElevenLabs plan.

## Campaign workflow
1. Export a CSV from Drive/Canva and upload in Campaign dashboard. Required column: Headline_Hook. Use Date (ISO YYYY-MM-DD), Merchant_Name, Awin_MID, Affiliate_Tracking_URL, Compliance_Disclosure, Caption_EN, Caption_PTBR, Call_To_Action, Canva_Template_Format and Visual_Direction_for_Canva.
2. Upload a private merchant JSON mapping verified ID strings to {name, approved_url}. Never commit it.
3. Review actual merchant terms, content, rights and current offer. Set Content_Approved=yes, Merchant_Terms_Approved=yes and Offer_Verified_Date to today's ISO date only after checks. Set Promo_Verified=yes only for confirmed codes. The system does not approve ads automatically.
4. Import corrected CSV. Export only rows passing checks for Canva. Generate a JSON production pack and unpublished Shopify page body; paste/import manually. Select an approved campaign for local bilingual script generation.
5. Upload footage and optional narration in Script & Video and render with FFmpeg. Review output, captions and rights manually before publishing.

Unsupported affiliate networks stay in manual review. This is not an automatic connection to Impact, CJ, Canva, Shopify, Drive, Stay22 or Travelpayouts. No credentials, private CSVs or personal voice assets are in the repository. Do not host the local dashboard publicly. No real publishing API is enabled.

Awin programme reference: https://help.awin.com/apidocs/get-program-information

## Tests
GitHub Actions executes the original core tests, integration tests and the existing Brazen validator self-test, using synthetic data only. Live Ollama/FFmpeg and paid ElevenLabs calls are not tested in CI.
