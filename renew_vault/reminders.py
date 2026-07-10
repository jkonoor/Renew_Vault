import frappe
from frappe.desk.doctype.notification_log.notification_log import enqueue_create_notification
from frappe.utils import add_days, cint, getdate

from renew_vault.status import compute_status

CHANNEL_EMAIL = "Email"


def run_daily():
	today = getdate()
	_recompute_statuses(today)
	for item_name in frappe.get_all("Tracked Item", filters={"status": ["!=", "Cancelled"]}, pluck="name"):
		try:
			_send_pre_expiry_reminders(item_name, today)
			_send_escalation(item_name, today)
		except Exception:
			frappe.log_error(title="RenewVault: pre-expiry reminders", message=frappe.get_traceback())


def _recompute_statuses(today):
	expiring_soon_days = cint(frappe.db.get_single_value("RenewVault Settings", "expiring_soon_days")) or 30
	Item = frappe.qb.DocType("Tracked Item")
	rows = frappe.qb.from_(Item).select(Item.name, Item.expiry_date, Item.status).run(as_dict=True)
	for row in rows:
		if not row.expiry_date:
			continue
		new_status = compute_status(row.expiry_date, today, expiring_soon_days, current_status=row.status)
		if new_status != row.status:
			frappe.db.set_value("Tracked Item", row.name, "status", new_status)


def _send_pre_expiry_reminders(item_name, today):
	item = frappe.get_doc("Tracked Item", item_name)
	if not item.expiry_date:
		return
	for rule in item.reminder_rules:
		if getdate(item.expiry_date) != add_days(today, rule.days_before):
			continue
		if _already_sent(item_name, rule.days_before, today):
			continue
		_send(item, rule.days_before)


def _send_escalation(item_name, today):
	item = frappe.get_doc("Tracked Item", item_name)
	if not item.expiry_date or getdate(item.expiry_date) >= today:
		return
	days_expired = (today - getdate(item.expiry_date)).days
	if days_expired % _escalation_interval() != 0:
		return
	if _already_sent(item_name, None, today):
		return
	_send(item, None)


def _escalation_interval():
	return cint(frappe.db.get_single_value("RenewVault Settings", "escalation_interval")) or 7


def _already_sent(item_name, days_before, today):
	days_before_filter = (
		["rule_days_before", "is", "not set"] if days_before is None else ["rule_days_before", "=", days_before]
	)
	return bool(
		frappe.db.exists(
			"Reminder Log",
			[
				["tracked_item", "=", item_name],
				days_before_filter,
				["sent_on", ">=", f"{today} 00:00:00"],
				["sent_on", "<", f"{add_days(today, 1)} 00:00:00"],
			],
		)
	)


def _send(item, days_before):
	recipient = item.assignee or item.owner_person
	if days_before is None:
		subject = f"Escalation: {item.title} expired on {item.expiry_date}"
		message = f"{item.title} expired on {item.expiry_date} and still needs action."
	else:
		subject = f"Reminder: {item.title} expires on {item.expiry_date}"
		message = f"{item.title} is due to expire on {item.expiry_date}."
	status, error = "Success", None
	try:
		frappe.sendmail(
			recipients=[recipient],
			subject=subject,
			message=message,
			reference_doctype="Tracked Item",
			reference_name=item.name,
		)
		enqueue_create_notification(
			recipient,
			{
				"type": "Alert",
				"document_type": "Tracked Item",
				"document_name": item.name,
				"subject": subject,
			},
		)
	except Exception as e:
		status, error = "Failed", str(e)
		frappe.log_error(title="RenewVault: reminder send failed", message=frappe.get_traceback())
	_log(item.name, days_before, recipient, status, error)


def _log(item_name, days_before, recipient, status, error):
	frappe.get_doc(
		{
			"doctype": "Reminder Log",
			"tracked_item": item_name,
			"rule_days_before": days_before,
			"sent_on": frappe.utils.now_datetime(),
			"recipient": recipient,
			"channel": CHANNEL_EMAIL,
			"status": status,
			"error": error,
		}
	).insert(ignore_permissions=True)
