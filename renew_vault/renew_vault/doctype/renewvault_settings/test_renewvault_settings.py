import frappe
from frappe.tests.utils import FrappeTestCase


class TestRenewVaultSettings(FrappeTestCase):
	def tearDown(self):
		frappe.db.set_single_value("RenewVault Settings", "expiring_soon_days", 30)
		frappe.db.set_single_value("RenewVault Settings", "escalation_interval", 7)

	def test_rejects_non_positive_expiring_soon_days(self):
		settings = frappe.get_single("RenewVault Settings")
		settings.expiring_soon_days = 0
		self.assertRaises(frappe.ValidationError, settings.save)

	def test_rejects_non_positive_escalation_interval(self):
		settings = frappe.get_single("RenewVault Settings")
		settings.escalation_interval = -1
		self.assertRaises(frappe.ValidationError, settings.save)

	def test_accepts_positive_values(self):
		settings = frappe.get_single("RenewVault Settings")
		settings.expiring_soon_days = 45
		settings.escalation_interval = 3
		settings.save()
		saved = frappe.get_single("RenewVault Settings")
		self.assertEqual(saved.expiring_soon_days, 45)
		self.assertEqual(saved.escalation_interval, 3)

	def test_set_value_with_string_typed_values_does_not_crash(self):
		"""frappe.client.set_value (the SPA's save path) sends unconverted
		string values for Int fields — validate() must cint() before comparing."""
		frappe.client.set_value(
			"RenewVault Settings",
			"RenewVault Settings",
			{"expiring_soon_days": "45", "escalation_interval": "3"},
		)
		saved = frappe.get_single("RenewVault Settings")
		self.assertEqual(saved.expiring_soon_days, 45)
		self.assertEqual(saved.escalation_interval, 3)
