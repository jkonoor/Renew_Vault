from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, today

from renew_vault.reminders import run_daily


class TestReminders(FrappeTestCase):
	def _make_item(self, days_before, days_to_expiry=None):
		return frappe.get_doc(
			doctype="Tracked Item",
			title=f"Reminder Test {frappe.generate_hash(length=6)}",
			expiry_date=add_days(today(), days_to_expiry if days_to_expiry is not None else days_before),
			assignee="Administrator",
			reminder_rules=[{"days_before": days_before}],
		).insert()

	def test_sends_and_logs_reminder_due_today(self):
		item = self._make_item(days_before=7)
		with patch("renew_vault.reminders.frappe.sendmail") as sendmail:
			run_daily()
		sendmail.assert_called_once()
		logs = frappe.get_all("Reminder Log", filters={"tracked_item": item.name})
		self.assertEqual(len(logs), 1)
		log = frappe.get_doc("Reminder Log", logs[0].name)
		self.assertEqual(log.rule_days_before, 7)
		self.assertEqual(log.status, "Success")
		self.assertEqual(log.recipient, "Administrator")

	def test_rerun_same_day_does_not_duplicate(self):
		item = self._make_item(days_before=7)
		with patch("renew_vault.reminders.frappe.sendmail"):
			run_daily()
			run_daily()
		logs = frappe.get_all("Reminder Log", filters={"tracked_item": item.name})
		self.assertEqual(len(logs), 1)

	def test_no_reminder_when_not_due(self):
		item = self._make_item(days_before=7, days_to_expiry=60)
		with patch("renew_vault.reminders.frappe.sendmail") as sendmail:
			run_daily()
		sendmail.assert_not_called()
		logs = frappe.get_all("Reminder Log", filters={"tracked_item": item.name})
		self.assertEqual(len(logs), 0)

	def test_send_failure_is_logged_and_does_not_raise(self):
		item = self._make_item(days_before=7)
		with patch("renew_vault.reminders.frappe.sendmail", side_effect=Exception("bad recipient")):
			run_daily()
		logs = frappe.get_all(
			"Reminder Log", filters={"tracked_item": item.name}, fields=["status", "error"]
		)
		self.assertEqual(len(logs), 1)
		self.assertEqual(logs[0].status, "Failed")
		self.assertEqual(logs[0].error, "bad recipient")

	def test_reminder_log_is_immutable(self):
		item = self._make_item(days_before=7)
		with patch("renew_vault.reminders.frappe.sendmail"):
			run_daily()
		log = frappe.get_doc(
			"Reminder Log", frappe.get_all("Reminder Log", filters={"tracked_item": item.name})[0].name
		)
		log.status = "Failed"
		self.assertRaises(frappe.ValidationError, log.save)

	def test_reminder_log_cannot_be_deleted(self):
		item = self._make_item(days_before=7)
		with patch("renew_vault.reminders.frappe.sendmail"):
			run_daily()
		log_name = frappe.get_all("Reminder Log", filters={"tracked_item": item.name})[0].name
		self.assertRaises(frappe.ValidationError, frappe.delete_doc, "Reminder Log", log_name)

	def _make_expired_item(self, days_expired):
		return frappe.get_doc(
			doctype="Tracked Item",
			title=f"Escalation Test {frappe.generate_hash(length=6)}",
			expiry_date=add_days(today(), -days_expired),
			assignee="Administrator",
		).insert()

	def test_escalates_expired_item_at_interval(self):
		item = self._make_expired_item(days_expired=7)
		with patch("renew_vault.reminders.frappe.sendmail") as sendmail:
			run_daily()
		sendmail.assert_called_once()
		logs = frappe.get_all(
			"Reminder Log", filters={"tracked_item": item.name}, fields=["rule_days_before", "status"]
		)
		self.assertEqual(len(logs), 1)
		self.assertFalse(logs[0].rule_days_before)
		self.assertEqual(logs[0].status, "Success")

	def test_no_escalation_before_interval(self):
		item = self._make_expired_item(days_expired=3)
		with patch("renew_vault.reminders.frappe.sendmail") as sendmail:
			run_daily()
		sendmail.assert_not_called()
		logs = frappe.get_all("Reminder Log", filters={"tracked_item": item.name})
		self.assertEqual(len(logs), 0)

	def test_escalation_rerun_same_day_does_not_duplicate(self):
		item = self._make_expired_item(days_expired=7)
		with patch("renew_vault.reminders.frappe.sendmail"):
			run_daily()
			run_daily()
		logs = frappe.get_all("Reminder Log", filters={"tracked_item": item.name})
		self.assertEqual(len(logs), 1)

	def test_escalation_uses_configured_interval(self):
		frappe.db.set_single_value("RenewVault Settings", "escalation_interval", 5)
		item = self._make_expired_item(days_expired=5)
		with patch("renew_vault.reminders.frappe.sendmail") as sendmail:
			run_daily()
		sendmail.assert_called_once()
		logs = frappe.get_all("Reminder Log", filters={"tracked_item": item.name})
		self.assertEqual(len(logs), 1)

	def test_recomputes_stale_status(self):
		item = self._make_expired_item(days_expired=1)
		frappe.db.set_value("Tracked Item", item.name, "status", "Active")
		with patch("renew_vault.reminders.frappe.sendmail"):
			run_daily()
		self.assertEqual(frappe.db.get_value("Tracked Item", item.name, "status"), "Expired")

	def test_cancelled_item_is_skipped_by_daily_job(self):
		item = self._make_expired_item(days_expired=7)
		item.cancel()
		with patch("renew_vault.reminders.frappe.sendmail") as sendmail:
			run_daily()
		sendmail.assert_not_called()
		self.assertEqual(frappe.db.get_value("Tracked Item", item.name, "status"), "Cancelled")
		logs = frappe.get_all("Reminder Log", filters={"tracked_item": item.name})
		self.assertEqual(len(logs), 0)

	def test_recompute_skips_row_with_null_expiry_date_without_crashing(self):
		null_expiry_item = self._make_item(days_before=7)
		frappe.db.set_value("Tracked Item", null_expiry_item.name, "expiry_date", None)
		other_item = self._make_item(days_before=7)
		with patch("renew_vault.reminders.frappe.sendmail") as sendmail:
			run_daily()
		sendmail.assert_called_once()
		logs = frappe.get_all("Reminder Log", filters={"tracked_item": other_item.name})
		self.assertEqual(len(logs), 1)
