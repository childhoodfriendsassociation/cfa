# CFA Website Asset Management

## Source of truth
The `assets/logos/` and `assets/images/` folders in this repository are the source of truth for approved public CFA website artwork. Website pages should reference assets with relative paths such as `./assets/images/event-photo.webp`. Do not use Google Drive sharing URLs for public website images.

## Adding an image
1. Confirm it is approved for public display and contains no private member or financial information.
2. Upload it to `assets/logos/` or `assets/images/`.
3. Use a descriptive lowercase filename; do not reuse a filename for a different image unless replacing it intentionally.
4. Update the page reference in the same reviewed change.
5. Verify the deployed page on desktop and mobile before removing the old external copy.

Never upload private member documents, ID images, payment evidence, or confidential records to this public repository.

## Migration safety
Existing external image links must remain until the corresponding original file is copied into this repository and verified. This prevents broken images during migration.
