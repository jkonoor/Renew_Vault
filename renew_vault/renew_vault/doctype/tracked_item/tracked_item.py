import frappe
from frappe.model.document import Document

from renew_vault.status import CANCELLED, compute_status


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

	@frappe.whitelist()
	def renew(self, new_expiry: str, attachment: str | None = None):
		if self.status == CANCELLED:
			frappe.throw("Cancelled items cannot be renewed")
		frappe.get_doc(
			doctype="Renewal History",
			tracked_item=self.name,
			old_expiry=self.expiry_date,
			new_expiry=new_expiry,
			renewed_by=frappe.session.user,
			renewed_on=frappe.utils.now(),
			attachment=attachment,
		).insert()
		self.expiry_date = new_expiry
		self.save()
