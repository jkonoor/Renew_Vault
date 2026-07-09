import frappe
from frappe.model.document import Document
from frappe.utils import cint


class RenewVaultSettings(Document):
	def validate(self):
		if cint(self.expiring_soon_days) <= 0:
			frappe.throw("Expiring Soon Days must be greater than zero")
		if cint(self.escalation_interval) <= 0:
			frappe.throw("Escalation Interval must be greater than zero")
