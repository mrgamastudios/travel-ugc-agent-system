# Embrassy Beta Release Desk — 0.1.0-beta

Example release: 1 January 2027; example gross receipts target: £160/day, not a guarantee. This is a dependency-aware release and revenue queue with seven named agent roles; it is not a deployed or continuously executing autonomous agent system. Keep each existing application intact and bring it under the shared release review process.

## Run (Python 3.10+, standard library only)

```sh
cp cash-ledger.example.json cash-ledger.json
cp release-config.json release-private.json
python beta_queue.py --config release-private.json --validate-only
python beta_queue.py --config release-private.json --date 2026-12-18
python -m unittest -v
```

- `release-config.json` is the example release plan and agent role registry. Edit your ignored local copy `release-private.json` instead. Mark tasks done only after actual completion; blocked tasks need reviewed status changes. Keep product and campaign URLs in explicit evidence records after genuine checks.
- Copy `cash-ledger.example.json` to the ignored local `cash-ledger.json`, which starts empty: add actual transactions with unique id, date, kind (service/affiliate/store/other), amount GBP, status (received/pending/forecast/refunded), and a receipt reference for received/refunded. Use redacted internal identifiers, not bank data. Pending commission is not rent cash.
- The report displays recorded net cash, the shortfall, ready work and blocked work. It does not query a bank or promise revenue.
- External actions need a specific approval record containing approved=true, scope (task id), approver, reference and date. Where the task needs a link, record the actual HTTPS URL, checked_on, result=verified, and source. This offline tool validates evidence shape/age (7 days), not live link truth. Never manually create fake evidence to bypass review.
- External-ready status still means a human-approved manual action: the runner has no send, publish, purchase, deployment, key, or network capability. Store/affiliate checks and approvals must happen in the relevant connected platform.
- Review the queue each day with the release agent. Prioritize paid deliverables over new branding/backlog unless necessary to close a sale. Keep private financial data out of source control.

## Release acceptance

- Reconciled registry and existing applications preserved.
- One honest paid-service offer and clear fulfillment/payment policy; no unverified physical stock published.
- Affiliate market, terms, link and ad-disclosure verification documented for each campaign.
- QA tests green; unresolved issues disclosed; approval for any live deployment.
- Cash reporting separates recorded received cash from pending or forecast commissions.
