from datetime import date, timedelta

import frappe

ACTIVE = "Active"
EXPIRING_SOON = "Expiring Soon"
EXPIRED = "Expired"
CANCELLED = "Cancelled"


def _as_date(value) -> date:
	return value if isinstance(value, date) else date.fromisoformat(str(value))


def compute_status(expiry_date, today, expiring_soon_days: int = 30, current_status: str = None) -> str:
	if current_status == CANCELLED:
		return CANCELLED
	if not expiry_date:
		frappe.throw("Expiry Date is required to compute status")
	expiry_date, today = _as_date(expiry_date), _as_date(today)
	if expiry_date < today:
		return EXPIRED
	if expiry_date <= today + timedelta(days=expiring_soon_days):
		return EXPIRING_SOON
	return ACTIVE


if __name__ == "__main__":
	today = date(2026, 7, 7)
	assert compute_status(today - timedelta(days=1), today) == EXPIRED
	assert compute_status(today + timedelta(days=7), today) == EXPIRING_SOON
	assert compute_status(today + timedelta(days=60), today) == ACTIVE
	assert compute_status(today - timedelta(days=1), today, current_status=CANCELLED) == CANCELLED
	print("status.py self-check passed")
