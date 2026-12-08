#!/usr/bin/env python3
"""Read-only CFA public API sync; publish privacy-minimized monthly aggregates."""
from __future__ import annotations

import json
import sys
import time
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from zoneinfo import ZoneInfo

API_URL = (
    "https://script.google.com/macros/s/"
    "AKfycbwJTtTE3XYTGjw5nADnZDbPumt2DKuVLGx4BzWB5_yOSZPfMVb9m7GyINiBeRYaAwQ/exec"
)
OUTPUT = Path("cfa-report-data.json")
LAND_PRICE = Decimal("9100000.00")
TOTAL_SHARES = 12
PER_SHARE_PRICE = LAND_PRICE / TOTAL_SHARES
FRESHNESS_MAX_AGE_MINUTES = 120
DUBAI = ZoneInfo("Asia/Dubai")
MEMBERS = {
    "awal": ("আবদুল আউয়াল", 1),
    "arif": ("আরিফ হোসেন", 1),
    "babor": ("বাবর পাটোয়ারী", 2),
    "babul": ("বাবুল হোসেন", 1),
    "jasim": ("জসিম উদ্দিন", 2),
    "main": ("মঈন উদ্দিন", 1),
    "saiem": ("মোঃ সায়েম", 1),
    "selim": ("সেলিম পাটোয়ারী", 1),
    "sanawer": ("সানোয়ার কাদের", 2),
}
VALID_TARGETS = set(MEMBERS) | {"sec-payment"}
CENT = Decimal("0.01")


def parse_date(value: object) -> datetime:
    raw = str(value or "").strip()
    if not raw:
        raise ValueError("A transaction is missing its date")
    for fmt in ("%d/%m/%Y %I:%M:%S %p", "%d/%m/%Y", "%d-%m-%Y",
                "%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            pass
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return parsed.replace(tzinfo=None) if parsed.tzinfo else parsed
    except ValueError as exc:
        raise ValueError(f"Unrecognized transaction date: {raw}") from exc


def amount_to_cents(value: object) -> int:
    try:
        amount = Decimal(str(value).replace(",", "").strip())
    except (InvalidOperation, AttributeError) as exc:
        raise ValueError(f"Invalid transaction amount: {value!r}") from exc
    if not amount.is_finite():
        raise ValueError(f"Invalid transaction amount: {value!r}")
    return int(amount.quantize(CENT, rounding=ROUND_HALF_UP) * 100)


def money(cents: int) -> str:
    return f"{Decimal(cents) / 100:.2f}"


def fetch_payload() -> list:
    request = urllib.request.Request(
        API_URL,
        headers={"User-Agent": "CFA-Public-Report-Sync/2.0", "Accept": "application/json"},
    )
    last_error = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                if response.status != 200:
                    raise RuntimeError(f"CFA public API returned HTTP {response.status}")
                raw = response.read()
            payload = json.loads(raw.decode("utf-8"))
            if not isinstance(payload, list):
                raise RuntimeError("CFA API response is not a JSON array")
            if not payload:
                raise RuntimeError("CFA API returned an empty dataset; previous report retained")
            return payload
        except Exception as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"CFA public API fetch failed after 3 attempts: {last_error}")


def main() -> None:
    payload = fetch_payload()

    lifetime = {key: 0 for key in MEMBERS}
    month_member = defaultdict(int)
    month_member_count = defaultdict(int)
    month_all = defaultdict(int)
    month_all_count = defaultdict(int)
    property_lifetime = 0
    property_month = defaultdict(int)
    property_month_count = defaultdict(int)
    accepted = 0

    for row in payload:
        if not isinstance(row, dict):
            continue
        target = str(row.get("target", "")).strip()
        if target not in VALID_TARGETS:
            continue
        cents = amount_to_cents(row.get("amount", ""))
        date = parse_date(row.get("date"))
        month = date.strftime("%Y-%m")
        accepted += 1

        if target == "sec-payment":
            property_lifetime += cents
            property_month[month] += cents
            property_month_count[month] += 1
        else:
            lifetime[target] += cents
            month_member[(target, month)] += cents
            month_member_count[(target, month)] += 1
            month_all[month] += cents
            month_all_count[month] += 1

    if accepted == 0:
        raise RuntimeError("No recognized CFA transactions found; previous report retained")

    member_output = {}
    total_lifetime = 0
    total_target_cents = 0
    total_months = set(month_all) | set(property_month)

    for key, (name, shares) in MEMBERS.items():
        deposited = lifetime[key]
        target_cents = int(
            (PER_SHARE_PRICE * shares * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        )
        total_target_cents += target_cents
        due = target_cents - deposited
        total_lifetime += deposited
        monthly = {}
        for month in sorted(m for k, m in month_member if k == key):
            monthly[month] = {
                "deposited_bdt": money(month_member[(key, month)]),
                "transaction_count": month_member_count[(key, month)],
            }
        member_output[key] = {
            "name": name,
            "shares": shares,
            "target_bdt": money(target_cents),
            "lifetime_deposited_bdt": money(deposited),
            "remaining_due_bdt": money(due),
            "monthly": monthly,
        }

    monthly_output = {}
    for month in sorted(total_months):
        monthly_output[month] = {
            "member_deposits_bdt": money(month_all[month]),
            "member_transaction_count": month_all_count[month],
            "property_payments_bdt": money(property_month[month]),
            "property_payment_count": property_month_count[month],
        }

    total_due = total_target_cents - total_lifetime
    synced_utc = datetime.now(timezone.utc)
    synced_dubai = synced_utc.astimezone(DUBAI)
    report = {
        "schema_version": 2,
        "currency": "BDT",
        "source": "CFA public homepage read-only API",
        "last_sync_utc": synced_utc.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "last_sync_dubai": synced_dubai.isoformat(timespec="seconds"),
        "freshness_max_age_minutes": FRESHNESS_MAX_AGE_MINUTES,
        "source_record_count": len(payload),
        "transaction_rows_processed": accepted,
        "member_count": len(MEMBERS),
        "shares_total": TOTAL_SHARES,
        "land_price_bdt": money(int(LAND_PRICE * 100)),
        "member_target_total_bdt": money(total_target_cents),
        "member_deposited_total_bdt": money(total_lifetime),
        "member_remaining_due_total_bdt": money(total_due),
        "property_paid_total_bdt": money(property_lifetime),
        "fund_balance_bdt": money(total_lifetime - property_lifetime),
        "members": member_output,
        "monthly_totals": monthly_output,
        "sync_note": (
            "Read-only public data only. Aggregates only; individual references, "
            "bank details, credentials and admin data are excluded. "
            "A report older than freshness_max_age_minutes must be marked STALE."
        ),
    }

    temporary = OUTPUT.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(OUTPUT)
    print(
        f"SUCCESS: validated {accepted} public transaction rows from "
        f"{len(payload)} source rows. Last sync UTC: {report['last_sync_utc']}; "
        f"Dubai: {report['last_sync_dubai']}."
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"CFA public data sync FAILED: {exc}", file=sys.stderr)
        raise
