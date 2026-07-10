import frappe
from frappe.model.document import Document

from renew_vault.status import compute_status


class TrackedItem(Document):
	def validate(self):
		expiring_soon_days = frappe.db.get_single_value("RenewVault Settings", "expiring_soon_days") or 30
		self.status = compute_status(
			self.expiry_date, frappe.utils.today(), expiring_soon_days, current_status=self.status
		)

	@frappe.whitelist()
	def cancel(self):
		self.status = "Cancelled"
		self.save()
