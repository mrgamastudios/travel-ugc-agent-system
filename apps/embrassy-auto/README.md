# Embrassy Auto × Tourer UK MVP
A standalone bilingual, mobile-first mobility planning web app. It is isolated from the Python Creator OS; it has no framework, third-party scripts, API keys or dependencies.

## Run locally
From repository root:
```sh
python3 -m http.server 8080 --bind 127.0.0.1 --directory apps/embrassy-auto
```
Open http://127.0.0.1:8080. On a phone, deploy the static folder over HTTPS on an approved private preview host; the manifest provides standalone display metadata. It does not guarantee installation support or offline operation.

## Features
- Five proposed mobility services: Go, Flex, Studio, Try2Buy, Own.
- Bilingual English / Brazilian Portuguese interface with vehicle category and intended-use planning.
- Local-only structured plan, driver screening reminders, partner research directory.
- Illustrative fixed-payment ownership cost calculator, includes zero interest and rejects excessive deposits.
- Operator readiness checklist and local plan export/delete.

## Scope and safeguards
No live inventory, bookings, payments, deposits, identity uploads, finance introductions, insurance verification, or eligibility decisions. Provider links are research contacts from the supplied business plan, not confirmed partnerships. No real customer details are included. Local storage is not encrypted or synchronised; do not enter sensitive information. Checklist is not compliance approval. Do not use this prototype to accept money or arrange regulated activity. Before public launch: validate permissions, partners, insurance, secure backend, consent/privacy, accessibility, real inventory, transaction and contract processes.

## Tests
```sh
node --test apps/embrassy-auto/core.test.cjs
# Optional browser smoke tests (requires Playwright and Chromium):
python -m pip install playwright
python -m playwright install chromium
python apps/embrassy-auto/test_app.py
```
