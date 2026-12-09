# Brazen Creator OS

Local-first content review for existing Canva CSVs. Requires Python 3.10+, no dependencies. Run from this directory.

```sh
python review.py --selftest
python review.py private-input/campaigns.csv --merchants private-input/merchants.json
```
Open `private-output/dashboard.html` locally. Never commit real merchant exports, personal voice IDs, credentials or campaign CSVs to this public repository. Merchant JSON maps verified IDs to exact campaign names and explicitly approved tracking URLs, e.g. `{"123":{"name":"Example","approved_url":"https://www.awin1.com/awclick.php?mid=123&id=1"}}`. Check merchant name, ID, link, market, rights, disclosure and offer terms manually; add `Content_Approved=yes` and `Promo_Verified=yes` only after actual review. Existing Canva CSVs are compatible; partner-tag-only rows are held. No Canva, Shopify or ElevenLabs API calls, scheduled publishing, or live deal checks are included yet. Run manual export/review/import; use Shopify draft pages and Canva bulk create. Recheck offer availability before publication. Do not host private dashboards on GitHub Pages.
