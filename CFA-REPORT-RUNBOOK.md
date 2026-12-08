# CFA Monthly Report Runbook

## Data source and safety
- Read only the published CFA public homepage API.
- Never request or use passwords, admin credentials, private database endpoints, or unpublished records.
- The sync output contains member/month aggregates only; individual transaction references and bank details are excluded.
- The generated file is `cfa-report-data.json`.

## Automatic sync
- GitHub Actions workflow: `.github/workflows/cfa-data-sync.yml`.
- Scheduled hourly at minute 17 (UTC); manual dispatch is also enabled.
- The workflow has a five-minute timeout, retries transient API failures up to three times, validates the response, and commits the generated aggregate file only when it changes.
- A failed or empty/invalid API response must not replace the previous valid report data.
- The workflow only writes the generated report JSON; it does not edit the CFA website or source database.

## Freshness rule
- `last_sync_utc` is the UTC timestamp of the last successful data fetch and validation.
- `last_sync_dubai` is the same timestamp in Asia/Dubai time.
- `freshness_max_age_minutes` is the maximum age allowed for describing the report as current (currently 120 minutes).
- Before presenting a report, calculate the age of `last_sync_utc` against the current time.
- If the age exceeds the threshold, clearly label the data **STALE / সর্বশেষ Sync পুরোনো** and do not describe it as live.
- If timestamp fields are absent or invalid, do not claim freshness.
- Always display the selected report month and the latest sync time.

## On-demand report procedure
1. Fetch the latest `cfa-report-data.json` from the repository default branch.
2. Verify the latest successful GitHub Actions run for the sync workflow when run metadata is available.
3. Parse `monthly_totals[YYYY-MM]` and each member's `monthly[YYYY-MM]` values for the requested month.
4. Use lifetime member balances only with an explicit as-of date; do not present current lifetime totals as historical month-end closing balances.
5. If a month has no entry, report zero only when the dataset coverage supports that conclusion; otherwise state that no record was found in the synced public data.
6. Show transaction counts, member totals, property payment totals, and any relevant comparisons using only verified values.
7. If sync failed, is stale, or the data cannot be fetched, explain the limitation and do not invent figures.

## Maintenance
- Review workflow runs at: https://github.com/childhoodfriendsassociation/cfa/actions
- Workflow source: `.github/workflows/cfa-data-sync.yml`
- Sync script: `scripts/sync_cfa_report.py`
