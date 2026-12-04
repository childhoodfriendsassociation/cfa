# CFA Admin Dashboard — Safe Preview

This work is isolated on `feature/cfa-digital-management-dashboard`. It does not change `main`, the existing website, the Google Apps Script backend, or GitHub Pages settings.

## Open the visual demo

Use this preview URL:

https://raw.githack.com/childhoodfriendsassociation/cfa/feature/cfa-digital-management-dashboard/admin-dashboard.html?demo=1

The demo mode:
- Uses only clearly labelled fictional sample transactions.
- Does not call the live Apps Script API.
- Does not ask for or accept an administrator password.
- Hides the live refresh and logout controls.
- Is intended only to review layout and navigation on desktop/mobile.

The preview is served by a third-party static-file preview service, not by GitHub Pages. Do not enter a real admin password or sensitive information on the third-party preview. If the URL does not open, use the GitHub source link below and review the code, or ask for a different preview host.

## Source

- Branch: `feature/cfa-digital-management-dashboard`
- Dashboard source: https://github.com/childhoodfriendsassociation/cfa/blob/feature/cfa-digital-management-dashboard/admin-dashboard.html

## Current dashboard scope

- Existing Admin verification action is reused for the live mode.
- Existing read-only Apps Script endpoint is reused for live transaction data.
- Financial summary, member-wise totals, current-month totals, recent transactions, member search, and manual refresh.
- No payment, transaction write, edit, or delete action is implemented.
- No new backend or storage has been introduced.

## Important security limitation — must be reviewed before live use

The dashboard's login screen is a client-side access gate. It is **not a replacement for server-side authorization**. The existing read API may return transaction data without an authenticated session; that must be independently verified and, if necessary, secured in the existing Apps Script/backend before treating this dashboard as a private financial system. This project deliberately does not modify that backend.

Do not publish this dashboard as a private financial portal until the read API's authorization and data exposure have been confirmed. Never place passwords, API secrets, or member data in this repository.

## Verification status

- [x] Dashboard file committed on feature branch.
- [x] Demo-only mode added; demo mode avoids live API calls.
- [x] Obvious CSS declaration typo corrected.
- [x] Password is no longer retained in a JavaScript variable after login.
- [ ] Test demo preview in a real browser and on mobile.
- [ ] Test live Admin verification and API CORS from the final hosting origin.
- [ ] Verify read API authorization and whether unauthenticated users can retrieve member transactions.
- [ ] Review all calculations against the association's authoritative ledger.
- [ ] Obtain approval before merging or deploying.

## Deployment policy

Do not change GitHub Pages source, merge into `main`, or deploy to the live site without explicit approval.
