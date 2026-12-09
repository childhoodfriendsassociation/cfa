#!/usr/bin/env python3
"""Read-only sync from the private, summary-only CFA Google Sheets API.

The endpoint URL (including its API key) is supplied only through the
CFA_READONLY_API_URL GitHub Actions secret. Never print that value.
Only association-wide totals and data-quality metadata are published.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from zoneinfo import ZoneInfo

OUTPUT = Path("cfa-report-data.json")
FRESHNESS_MAX_AGE_MINUTES = 120
EXPECTED_MEMBERS = 9
DUBAI = ZoneInfo("Asia/Dubai")
CENT = Decimal("0.01")


def money(value: object, field: str) -> str:
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise RuntimeError(f"Invalid numeric field in API response: {field}") from exc
    if not amount.is_finite():
        raise RuntimeError(f"Non-finite numeric field in API response: {field}")
    return str(amount.quantize(CENT, rounding=ROUND_HALF_UP))


def parse_timestamp(value: object) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise RuntimeError("API response is missing generatedAt timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise RuntimeError("API generatedAt timestamp is invalid") from exc
    if parsed.tzinfo is None:
        raise RuntimeError("API generatedAt timestamp must include a timezone")
    now = datetime.now(timezone.utc)
    age_seconds = (now - parsed.astimezone(timezone.utc)).total_seconds()
    if age_seconds < -300:
        raise RuntimeError("API generatedAt timestamp is unexpectedly in the future")
    if age_seconds > 24 * 60 * 60:
        raise RuntimeError("API generatedAt is over 24 hours old; refusing to publish stale data")
    return parsed.astimezone(timezone.utc)


def fetch_report() -> dict:
    endpoint = os.environ.get("CFA_READONLY_API_URL", "").strip()
    if not endpoint.startswith("https://script.google.com/macros/s/") or not endpoint.endswith("/exec") and "/exec?" not in endpoint:
        raise RuntimeError("CFA_READONLY_API_URL secret is missing or is not a Google Apps Script Web App URL")
    request = urllib.request.Request(
        endpoint,
        headers={
            "User-Agent": "CFA-ReadOnly-Aggregate-Sync/3.0",
            "Accept": "application/json",
            "Cache-Control": "no-cache",
        },
    )
    last_error = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                if response.status != 200:
                    raise RuntimeError(f"CFA read-only API returned HTTP {response.status}")
                raw = response.read()
            data = json.loads(raw.decode("utf-8"))
            if not isinstance(data, dict) or data.get("success") is not True:
                # Do not include API response body: it may contain sensitive diagnostics.
                raise RuntimeError("CFA read-only API did not return a successful report")
            return data
        except Exception as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"CFA read-only API fetch failed after 3 attempts: {type(last_error).__name__}")


def main() -> None:
    source = fetch_report()
    generated = parse_timestamp(source.get("generatedAt"))

    member = source.get("memberDeposit")
    property_payment = source.get("propertyPayment")
    privacy = source.get("privacy")
    if not isinstance(member, dict) or not isinstance(property_payment, dict) or not isinstance(privacy, dict):
        raise RuntimeError("CFA API response is missing required report sections")
    if privacy.get("individualTransactionRowsIncluded") is not False:
        raise RuntimeError("Privacy validation failed: API may include transaction-level rows")
    for flag in (
        "bankFromIncluded", "bankToIncluded", "referenceNumbersIncluded",
        "senderDetailsIncluded", "receiptNumbersIncluded",
    ):
        if privacy.get(flag) is not False:
            raise RuntimeError(f"Privacy validation failed: {flag} must be false")

    included = int(member.get("membersIncluded", -1))
    expected = int(member.get("expectedMembers", -1))
    if expected != EXPECTED_MEMBERS:
        raise RuntimeError(f"Expected {EXPECTED_MEMBERS} member tabs, API reported {expected}")
    missing_tabs = member.get("missingTabs")
    if not isinstance(missing_tabs, list):
        raise RuntimeError("API missingTabs field is invalid")
    invalid_member_rows = int(member.get("invalidAmountRows", -1))
    if included < 0 or included > EXPECTED_MEMBERS or invalid_member_rows < 0:
        raise RuntimeError("API member summary counts are invalid")

    property_status = property_payment.get("status")
    property_total = None
    property_transactions = None
    invalid_property_rows = None
    if property_status == "available":
        property_total = money(property_payment.get("total"), "propertyPayment.total")
        property_transactions = int(property_payment.get("transactions", -1))
        invalid_property_rows = int(property_payment.get("invalidAmountRows", -1))
        if property_transactions < 0 or invalid_property_rows < 0:
            raise RuntimeError("API property payment counts are invalid")
    elif property_status != "not_available":
        raise RuntimeError("API property payment status is not recognized")

    synced_dubai = generated.astimezone(DUBAI)
    warnings = []
    if included != EXPECTED_MEMBERS or missing_tabs:
        warnings.append("Member tab coverage is incomplete; totals may be partial.")
    if invalid_member_rows:
        warnings.append("Some member rows have invalid or blank Amount values and were excluded.")
    if invalid_property_rows:
        warnings.append("Some property rows have invalid or blank Amount values and were excluded.")
    if property_status != "available":
        warnings.append("Property payment sheet is unavailable; no property total is published.")

    report = {
        "schema_version": 3,
        "currency": source.get("currency", "BDT"),
        "source": "CFA Google Sheets Read-only Reporting API",
        "access_mode": "READ_ONLY",
        "last_sync_utc": generated.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "last_sync_dubai": synced_dubai.isoformat(timespec="seconds"),
        "freshness_max_age_minutes": FRESHNESS_MAX_AGE_MINUTES,
        "member_count": included,
        "expected_member_count": EXPECTED_MEMBERS,
        "member_deposited_total_bdt": money(member.get("total"), "memberDeposit.total"),
        "member_transaction_count": int(member.get("transactions", -1)),
        "member_invalid_amount_rows": invalid_member_rows,
        "missing_member_tabs": missing_tabs,
        "property_payment_status": property_status,
        "property_paid_total_bdt": property_total,
        "property_transaction_count": property_transactions,
        "property_invalid_amount_rows": invalid_property_rows,
        "unavailable_reports": source.get("unavailableReports", {}),
        "data_quality_warnings": warnings,
        "privacy_note": (
            "Public aggregate only. No member names, individual balances, transaction rows, "
            "bank fields, references, sender details, or receipt numbers are published."
        ),
        "sync_note": (
            "Source is the Google Sheets read-only summary API. Reports older than "
            "freshness_max_age_minutes must be marked STALE. Missing/invalid amounts are "
            "excluded and disclosed; unavailable accounting categories are not inferred."
        ),
    }
    if report["member_transaction_count"] < 0:
        raise RuntimeError("API member transaction count is invalid")

    temp = OUTPUT.with_suffix(".json.tmp")
    temp.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(OUTPUT)
    print(
        "SUCCESS: validated read-only summary from Google Sheets. "
        f"Members included: {included}/{EXPECTED_MEMBERS}; "
        f"last sync Dubai: {report['last_sync_dubai']}."
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"CFA report sync FAILED: {exc}", file=sys.stderr)
        raise
