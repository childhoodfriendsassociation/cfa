# Regression tests for the summary-only public report adapter.
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_cfa_report as sync


def sample_report():
    return {
        "success": True,
        "source": "Google Sheets",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "currency": "BDT",
        "memberSummary": [
            {"member": f"Member{i}", "deposit": 100.0, "transactions": 1, "invalidAmountRows": 0}
            for i in range(9)
        ],
        "memberDeposit": {
            "total": 900.0,
            "transactions": 9,
            "membersIncluded": 9,
            "expectedMembers": 9,
            "missingTabs": [],
            "invalidAmountRows": 0,
        },
        "propertyPayment": {
            "status": "available",
            "total": 500.0,
            "transactions": 2,
            "invalidAmountRows": 0,
        },
        "unavailableReports": {
            "outstanding": "not_recorded_or_calculation_rule_not_verified",
            "income": "not_recorded",
            "expense": "not_recorded",
            "cashBalance": "not_recorded",
            "bankBalance": "not_recorded",
            "reconciliation": "not_recorded",
        },
        "privacy": {
            "individualTransactionRowsIncluded": False,
            "bankFromIncluded": False,
            "bankToIncluded": False,
            "referenceNumbersIncluded": False,
            "senderDetailsIncluded": False,
            "receiptNumbersIncluded": False,
        },
    }


class ReadOnlyReportSyncTests(unittest.TestCase):
    def test_publishes_only_aggregate_fields(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "report.json"
            with patch.object(sync, "OUTPUT", output), patch.object(sync, "fetch_report", return_value=sample_report()):
                sync.main()
            report = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(report["member_count"], 9)
            self.assertEqual(report["member_deposited_total_bdt"], "900.00")
            self.assertEqual(report["property_paid_total_bdt"], "500.00")
            self.assertNotIn("members", report)
            self.assertNotIn("memberSummary", report)
            self.assertNotIn("fund_balance_bdt", report)
            self.assertNotIn("Member0", output.read_text(encoding="utf-8"))

    def test_rejects_privacy_unsafe_api_response(self):
        unsafe = sample_report()
        unsafe["privacy"]["bankFromIncluded"] = True
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "report.json"
            with patch.object(sync, "OUTPUT", output), patch.object(sync, "fetch_report", return_value=unsafe):
                with self.assertRaises(RuntimeError):
                    sync.main()
            self.assertFalse(output.exists())

    def test_flags_incomplete_member_tab_coverage(self):
        partial = sample_report()
        partial["memberDeposit"]["membersIncluded"] = 8
        partial["memberDeposit"]["missingTabs"] = ["Jasim"]
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "report.json"
            with patch.object(sync, "OUTPUT", output), patch.object(sync, "fetch_report", return_value=partial):
                sync.main()
            report = json.loads(output.read_text(encoding="utf-8"))
            self.assertTrue(any("coverage is incomplete" in item for item in report["data_quality_warnings"]))


if __name__ == "__main__":
    unittest.main()
