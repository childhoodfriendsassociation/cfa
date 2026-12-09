# CFA Financial Report Runbook

## Data source and privacy
- The reporting workflow reads the separate Google Sheets **Read-only Reporting API**.
- Source tabs: nine member tabs plus `sec_payment`.
- The Apps Script API returns summary totals and data-quality counts only.
- Public `cfa-report-data.json` is association-wide aggregate-only. It must not contain member names, individual balances, transaction rows, bank fields, references, sender details, or receipt numbers.
- Never add passwords, API keys, spreadsheet IDs, or private ledger exports to this public repository.

## Automatic sync
- GitHub Actions workflow: `.github/workflows/cfa-data-sync.yml`.
- Scheduled hourly at minute 17 (UTC); manual dispatch is enabled.
- The workflow reads the GitHub Actions secret `CFA_READONLY_API_URL`; it never prints the secret.
- It retries transient API failures up to three times and validates the API response before replacing the report file.
- Failed, empty, invalid, stale, or privacy-unsafe responses must not replace the last valid report.
- The workflow writes only `cfa-report-data.json`; it does not edit the Google Sheet or deploy website HTML.

## Freshness
- `last_sync_utc` and `last_sync_dubai` record the API generation time.
- `freshness_max_age_minutes` is 120.
- If the age exceeds this threshold, label the data **STALE / সর্বশেষ Sync পুরোনো** and do not call it live.
- If the timestamp is absent or invalid, freshness is unknown.
- Always state the source and last sync time in reports.

## Available fields
- Association-wide member deposit total and transaction count.
- Member tab coverage count, missing tabs, and invalid amount row count.
- Property payment total/count only when `sec_payment` is available.
- Unavailable report categories are explicitly listed as unavailable.

## Not available / must not be inferred
- Member-wise balances or monthly member statements.
- Income, expense, cash balance, bank balance, and reconciliation.
- Outstanding/arrears unless a verified target and calculation rule are added to the source.
- A fund or bank balance must not be calculated as member deposits minus property payments; that difference is not a verified cash balance.
- A missing month or absent entry is not automatically proof of zero activity.

## On-demand report procedure
1. Fetch the latest `cfa-report-data.json` from the repository default branch.
2. Verify the latest successful GitHub Actions run when run metadata is available.
3. Check the sync age against the 120-minute freshness threshold.
4. Report only the available association-wide totals and quality warnings.
5. If the sync failed, is stale, or the report is partial, disclose that limitation.
6. For any member-specific or detailed financial report, use the authorized live Google Sheets source; do not use the public aggregate JSON.

## Maintenance
- Workflow runs: https://github.com/childhoodfriendsassociation/cfa/actions
- Workflow: `.github/workflows/cfa-data-sync.yml`
- Sync script: `scripts/sync_cfa_report.py`
- Integration setup: `CFA-READONLY-API-ALIGNMENT.md`
