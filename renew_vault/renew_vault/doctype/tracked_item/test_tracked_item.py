import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, today

from renew_vault.status import ACTIVE, EXPIRED, EXPIRING_SOON, compute_status


class TestTrackedItem(FrappeTestCase):
	def test_compute_status_branches(self):
		day = today()
		self.assertEqual(compute_status(add_days(day, -1), day), EXPIRED)
		self.assertEqual(compute_status(add_days(day, 7), day), EXPIRING_SOON)
		self.assertEqual(compute_status(add_days(day, 60), day), ACTIVE)

	def test_status_set_on_save(self):
		item = frappe.get_doc(
			doctype="Tracked Item",
			title="Contract A",
			expiry_date=add_days(today(), 7),
		).insert()
		self.assertEqual(item.status, EXPIRING_SOON)
