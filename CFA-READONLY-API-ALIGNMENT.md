# CFA Read-only Google Sheets Reporting Alignment

## Scope
This branch updates the public aggregate-report pipeline to consume the separate
CFA Read-only Reporting API. It does **not** replace the existing website
transaction API, admin login, or transaction-writing workflow. Those are separate
and must continue to be treated as a different integration until separately
reviewed.

Automated transformation/privacy tests live in `scripts/test_sync_cfa_report.py`
and run through `.github/workflows/cfa-report-tests.yml` on feature-branch pushes.

## Data flow
1. The Apps Script read-only API reads the nine member tabs and `sec_payment`.
2. The API returns totals and data-quality counts only; it does not return
   transaction rows, bank fields, references, sender details, or receipt numbers.
3. GitHub Actions fetches that summary using the repository secret
   `CFA_READONLY_API_URL`.
4. `scripts/sync_cfa_report.py` validates the schema, timestamp, expected member
   count, and privacy flags, then writes only association-wide totals and
   quality metadata to `cfa-report-data.json`.

No member names, per-member balances, or transaction-level details are written
to the public report JSON by the new sync script.

## Required one-time owner setup
The new Apps Script deployment currently configured as **Only myself** cannot be
called by GitHub Actions. Keep the Apps Script source read-only and do not expose
the spreadsheet itself. To enable this workflow:

1. Rotate the API key first. Any key previously pasted into chat should be
   considered compromised.
2. Deploy the read-only Apps Script as a Web App executing as the owner. For
   external automation to call it, the deployment access must permit the request
   to reach the script; the API key check remains mandatory. This makes the
   endpoint internet-reachable, so only use the summary-only code and never add
   raw rows or write methods.
3. In the CFA GitHub repository, add an Actions repository secret named
   `CFA_READONLY_API_URL`. Its value is the new Web App `/exec` URL with the
   rotated API key as the `key` query parameter. Do not put the URL or key in
   source code, commits, issues, or chat messages.
4. Confirm the Apps Script endpoint returns a successful summary while signed
   in as owner, and then run the workflow manually after the branch is merged.

The API key is carried in a URL query parameter because Apps Script Web App
`doGet(e)` does not expose arbitrary request headers. Query-string credentials
can appear in infrastructure logs; rotate the key if exposure is suspected.
Do not use this design for transaction-level or bank data.

## Important limits
- This workflow does not modify the Google Sheet.
- It does not create income, expense, cash, bank, reconciliation, or outstanding
  figures. These remain unavailable unless separately recorded and verified.
- It does not calculate a fund/bank balance from member deposits minus property
  payments; that difference is not a verified cash or bank balance.
- The existing public homepage and admin dashboard still use the older Apps
  Script endpoint for live transaction display and authorized writes. This
  read-only reporting API must not be substituted into those screens.
- The live website is not changed by this feature branch. Review and merge are
  separate steps; GitHub Pages deployment remains under owner control.

## Verification before production
- [ ] Rotate and configure the API key securely.
- [ ] Deploy the read-only API with external request access enabled.
- [ ] Add the GitHub Actions secret `CFA_READONLY_API_URL`.
- [ ] Run the workflow and verify the API summary totals against the Google Sheet.
- [ ] Confirm the public JSON contains only association-wide totals.
- [ ] Review the changed report page/consumer for the schema v3 fields.
- [ ] Merge to `main` only after the owner approves the verified result.
