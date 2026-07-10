import frappe

MANAGER_ROLES = {"System Manager", "RenewVault Manager"}


def _is_manager(user=None):
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	return bool(MANAGER_ROLES & set(frappe.get_roles(user)))


def tracked_item_query(user=None):
	user = user or frappe.session.user
	if _is_manager(user):
		return ""
	return (
		f"(`tabTracked Item`.`owner_person`={frappe.db.escape(user)} "
		f"or `tabTracked Item`.`assignee`={frappe.db.escape(user)})"
	)


def tracked_item_has_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if _is_manager(user):
		return True
	return user in (doc.owner_person, doc.assignee)
