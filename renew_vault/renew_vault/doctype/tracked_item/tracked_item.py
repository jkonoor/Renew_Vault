import frappe
from frappe.model.document import Document

from renew_vault.status import compute_status


class TrackedItem(Document):
	def validate(self):
		self.status = compute_status(self.expiry_date, frappe.utils.today())
