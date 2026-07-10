import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, today

from renew_vault.api.dashboard import get_summary


class TestDashboard(FrappeTestCase):
	def _make_item(self, days_to_expiry, cancel=False):
		item = frappe.get_doc(
			doctype="Tracked Item",
			title=f"Dashboard Test {frappe.generate_hash(length=6)}",
			expiry_date=add_days(today(), days_to_expiry),
		).insert()
		if cancel:
			item.cancel()
		return item

	def test_counts_and_needs_attention(self):
		baseline = get_summary()

		active = self._make_item(60)
		expiring_soon = self._make_item(7)
		expired = self._make_item(-5)
		self._make_item(60, cancel=True)

		summary = get_summary()

		self.assertEqual(summary["counts"]["Active"] - baseline["counts"]["Active"], 1)
		self.assertEqual(summary["counts"]["Expiring Soon"] - baseline["counts"]["Expiring Soon"], 1)
		self.assertEqual(summary["counts"]["Expired"] - baseline["counts"]["Expired"], 1)
		self.assertEqual(summary["counts"]["Cancelled"] - baseline["counts"]["Cancelled"], 1)
		self.assertEqual(summary["total"] - baseline["total"], 4)

		needs_attention = {row.name for row in summary["needs_attention"]}
		self.assertIn(expiring_soon.name, needs_attention)
		self.assertIn(expired.name, needs_attention)
		self.assertNotIn(active.name, needs_attention)

	def test_get_summary_blocks_user_without_system_manager_role(self):
		email = f"dashboard-test-{frappe.generate_hash(length=6)}@example.com"
		user = frappe.get_doc(doctype="User", email=email, first_name="Dashboard Test", send_welcome_email=0).insert(
			ignore_permissions=True
		)
		self.addCleanup(frappe.set_user, "Administrator")
		self.addCleanup(user.delete, ignore_permissions=True)

		frappe.set_user(email)
		self.assertRaises(frappe.PermissionError, get_summary)

	def test_get_summary_allows_renewvault_manager_role(self):
		email = f"dashboard-manager-{frappe.generate_hash(length=6)}@example.com"
		user = frappe.get_doc(
			doctype="User",
			email=email,
			first_name="Dashboard Manager",
			send_welcome_email=0,
			roles=[{"role": "RenewVault Manager"}],
		).insert(ignore_permissions=True)
		self.addCleanup(frappe.set_user, "Administrator")
		self.addCleanup(user.delete, ignore_permissions=True)

		frappe.set_user(email)
		summary = get_summary()

		self.assertIn("counts", summary)
