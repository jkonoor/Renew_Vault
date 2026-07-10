import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate, today

from renew_vault.status import ACTIVE, CANCELLED, EXPIRED, EXPIRING_SOON, compute_status


class TestTrackedItem(FrappeTestCase):
	def test_compute_status_branches(self):
		day = today()
		self.assertEqual(compute_status(add_days(day, -1), day), EXPIRED)
		self.assertEqual(compute_status(add_days(day, 7), day), EXPIRING_SOON)
		self.assertEqual(compute_status(add_days(day, 60), day), ACTIVE)

	def test_status_set_on_save(self):
		item = frappe.get_doc(
			doctype="Tracked Item",
			title="Contract A",
			expiry_date=add_days(today(), 7),
		).insert()
		self.assertEqual(item.status, EXPIRING_SOON)

	def test_status_uses_configured_expiring_soon_days(self):
		frappe.db.set_single_value("RenewVault Settings", "expiring_soon_days", 5)
		item = frappe.get_doc(
			doctype="Tracked Item",
			title="Contract B",
			expiry_date=add_days(today(), 7),
		).insert()
		self.assertEqual(item.status, ACTIVE)

	def test_item_links_document_type_and_vendor(self):
		doc_type = frappe.get_doc(doctype="Document Type", title="Insurance Policy").insert()
		vendor = frappe.get_doc(
			doctype="Vendor", title="Acme Corp", contact_email="ops@acme.test"
		).insert()
		item = frappe.get_doc(
			doctype="Tracked Item",
			title="Fleet Insurance",
			expiry_date=add_days(today(), 60),
			document_type=doc_type.name,
			vendor=vendor.name,
		).insert()
		self.assertEqual(item.status, ACTIVE)
		saved = frappe.get_doc("Tracked Item", item.name)
		self.assertEqual(saved.document_type, "Insurance Policy")
		self.assertEqual(saved.vendor, "Acme Corp")

	def test_item_people_and_notes_round_trip(self):
		item = frappe.get_doc(
			doctype="Tracked Item",
			title="Lease Agreement",
			expiry_date=add_days(today(), 60),
			assignee="Administrator",
			issue_date=add_days(today(), -400),
			notes="Renew via portal",
		).insert()
		self.assertEqual(item.owner_person, frappe.session.user)
		saved = frappe.get_doc("Tracked Item", item.name)
		self.assertEqual(saved.assignee, "Administrator")
		self.assertEqual(saved.notes, "Renew via portal")

	def test_insert_without_expiry_date_raises_friendly_error(self):
		item = frappe.get_doc(doctype="Tracked Item", title="No Expiry")
		self.assertRaises(frappe.ValidationError, item.insert)

	def test_item_reminder_rules_round_trip(self):
		item = frappe.get_doc(
			doctype="Tracked Item",
			title="Domain Registration",
			expiry_date=add_days(today(), 60),
			reminder_rules=[
				{"days_before": 30, "label": "First notice"},
				{"days_before": 7},
			],
		).insert()
		saved = frappe.get_doc("Tracked Item", item.name)
		self.assertEqual(len(saved.reminder_rules), 2)
		self.assertEqual(saved.reminder_rules[0].days_before, 30)
		self.assertEqual(saved.reminder_rules[0].label, "First notice")
		self.assertEqual(saved.reminder_rules[1].days_before, 7)

	def test_cancel_sets_sticky_status(self):
		item = frappe.get_doc(
			doctype="Tracked Item",
			title="Cancel Me",
			expiry_date=add_days(today(), 60),
		).insert()
		item.cancel()
		self.assertEqual(item.status, CANCELLED)
		saved = frappe.get_doc("Tracked Item", item.name)
		self.assertEqual(saved.status, CANCELLED)

	def test_cancelled_status_survives_resave(self):
		item = frappe.get_doc(
			doctype="Tracked Item",
			title="Cancel Then Resave",
			expiry_date=add_days(today(), -30),
		).insert()
		item.cancel()
		saved = frappe.get_doc("Tracked Item", item.name)
		saved.notes = "touched"
		saved.save()
		self.assertEqual(saved.status, CANCELLED)

	def test_renew_records_history_and_recomputes_status(self):
		old_expiry = add_days(today(), -10)
		new_expiry = add_days(today(), 60)
		item = frappe.get_doc(
			doctype="Tracked Item",
			title="Expired Contract",
			expiry_date=old_expiry,
		).insert()
		self.assertEqual(item.status, EXPIRED)

		item.renew(new_expiry)

		self.assertEqual(item.expiry_date, new_expiry)
		self.assertEqual(item.status, ACTIVE)
		history = frappe.get_all(
			"Renewal History",
			filters={"tracked_item": item.name},
			fields=["old_expiry", "new_expiry", "renewed_by"],
		)
		self.assertEqual(len(history), 1)
		self.assertEqual(history[0].old_expiry, getdate(old_expiry))
		self.assertEqual(history[0].new_expiry, getdate(new_expiry))
		self.assertEqual(history[0].renewed_by, frappe.session.user)

	def test_renewal_history_is_immutable(self):
		item = frappe.get_doc(
			doctype="Tracked Item",
			title="Immutable History Item",
			expiry_date=add_days(today(), -10),
		).insert()
		item.renew(add_days(today(), 60))
		record = frappe.get_doc(
			"Renewal History", frappe.get_all("Renewal History", filters={"tracked_item": item.name})[0].name
		)
		record.new_expiry = add_days(today(), 90)
		self.assertRaises(frappe.ValidationError, record.save)
		self.assertRaises(frappe.ValidationError, record.delete)

	def test_renew_raises_on_cancelled_item(self):
		item = frappe.get_doc(
			doctype="Tracked Item",
			title="Cancelled Contract",
			expiry_date=add_days(today(), -5),
		).insert()
		item.cancel()

		self.assertRaises(frappe.ValidationError, item.renew, add_days(today(), 90))

		saved = frappe.get_doc("Tracked Item", item.name)
		self.assertEqual(saved.status, CANCELLED)
		self.assertEqual(saved.expiry_date, getdate(add_days(today(), -5)))
		history = frappe.get_all("Renewal History", filters={"tracked_item": item.name})
		self.assertEqual(len(history), 0)
