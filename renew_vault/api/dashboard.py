import frappe
from frappe.query_builder.functions import Count

from renew_vault.permissions import is_manager
from renew_vault.status import ACTIVE, CANCELLED, EXPIRED, EXPIRING_SOON

STATUSES = [ACTIVE, EXPIRING_SOON, EXPIRED, CANCELLED]


@frappe.whitelist()
def get_summary():
	if not is_manager():
		frappe.throw("Not permitted", frappe.PermissionError)
	Item = frappe.qb.DocType("Tracked Item")
	rows = (
		frappe.qb.from_(Item).select(Item.status, Count(Item.name).as_("count")).groupby(Item.status).run(as_dict=True)
	)
	counts = {row.status: row.count for row in rows}
	return {
		"counts": {status: counts.get(status, 0) for status in STATUSES},
		"total": sum(counts.values()),
		"needs_attention": frappe.get_all(
			"Tracked Item",
			filters={"status": ["in", [EXPIRING_SOON, EXPIRED]]},
			fields=["name", "title", "status", "expiry_date"],
			order_by="expiry_date asc",
		),
	}
