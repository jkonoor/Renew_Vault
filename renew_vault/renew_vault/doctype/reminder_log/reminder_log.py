import frappe
from frappe.model.document import Document


class ReminderLog(Document):
	def before_save(self):
		if not self.is_new():
			frappe.throw("Reminder Log is immutable")

	def on_trash(self):
		frappe.throw("Reminder Log is immutable")
