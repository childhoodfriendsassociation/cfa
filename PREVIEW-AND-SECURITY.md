# CFA Admin Dashboard — Safe Preview & Security Notes

This work is isolated on `feature/cfa-digital-management-dashboard`. It does not change `main`, the existing public website, Google Apps Script backend source, or GitHub Pages settings.

## Open the visual demo

Preview URL:

https://raw.githack.com/childhoodfriendsassociation/cfa/feature/cfa-digital-management-dashboard/admin-dashboard.html?demo=1

The demo mode:
- Uses clearly labelled fictional sample transactions.
- Does not call the live Apps Script API.
- Does not ask for an administrator password.
- Hides live refresh and logout controls.
- Is intended only for visual review on desktop/mobile.

This preview is served by a third-party static-file preview service, not GitHub Pages. Never enter a real admin password or sensitive information on a third-party preview.

## Current dashboard scope

- Existing Admin verification action is reused.
- Existing Apps Script read endpoint is reused.
- Member-wise contribution ledger, member statements, current-month contribution status, recent transactions and manual refresh.
- Property payment tracker based on `sec-payment` API records and the configured purchase value in the dashboard.
- Member contribution entries use the existing `save_transaction` action with member target keys.
- Property payment entries use the same action with target `sec-payment`.
- After a write reports success, the dashboard attempts to reload the API data before confirming the updated view.
- Monthly income/expense report, property payment register, receipt printing, member/full-ledger CSV exports, bank-field activity summary, indicative forecast and read-only transaction quality checks.

## Important verification limits

- The Apps Script backend source is not included in this repository and has not been changed by this feature branch.
- The dashboard assumes the existing `save_transaction` action accepts the current payload for both member targets and `sec-payment`. This must be confirmed against the deployed Apps Script before live financial use.
- No real financial test entry has been submitted. A code-level success response and subsequent API reload still need to be tested with an authorized, low-value test transaction and reconciled against the Sheet.
- Bank activity is a summary of the recorded Bank From / Bank To text fields. It is not a verified bank balance or bank reconciliation.
- Forecast is an indicative average based on the last three calendar months of available API records.
- Duplicate-reference and incomplete-entry checks are warnings, not a full audit log. The current API response does not provide a verified creator/edit history.
- The admin password is held in page memory during the logged-in session because the existing write action expects it. It is not written to local storage by this dashboard, but the API authorization design still needs review.
- The read API's authorization and unauthenticated data exposure have not been verified. The client-side login screen alone is not server-side access control.

Do not treat this as a production-private financial portal until API authorization, write permissions, CORS from the final hosting origin, and all totals have been verified against the authoritative Google Sheet.

## Verification status

- [x] Dashboard changes committed on the feature branch.
- [x] Demo mode avoids live API calls.
- [x] JavaScript syntax validation passed after the latest dashboard update.
- [x] Static checks found no duplicate element IDs or missing literal DOM IDs.
- [ ] Test demo preview in a real browser and on mobile.
- [ ] Confirm the deployed Apps Script accepts the income and `sec-payment` write payloads.
- [ ] Test one authorized low-value entry and verify the saved Sheet row and API read-back.
- [ ] Verify read API authorization and member-data exposure.
- [ ] Reconcile totals and the configured property purchase value with the authoritative records.
- [ ] Review before merging or deploying.

## Deployment policy

Do not change GitHub Pages settings, merge into `main`, or deploy to the live site without explicit approval.
