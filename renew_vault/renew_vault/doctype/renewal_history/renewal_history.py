import frappe
from frappe.model.document import Document


class RenewalHistory(Document):
	def before_save(self):
		if not self.is_new():
			frappe.throw("Renewal History is immutable")

	def on_trash(self):
		frappe.throw("Renewal History is immutable")
