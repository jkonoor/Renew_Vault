import { createResource } from "frappe-ui";

/** Autocomplete options for a Link field, fetched once from the target doctype. */
export function useLinkOptions(doctype) {
	return createResource({
		url: "frappe.client.get_list",
		makeParams: () => ({
			doctype,
			fields: ["name"],
			limit_page_length: 0,
			order_by: "name asc",
		}),
		transform: (rows) => rows.map((row) => ({ label: row.name, value: row.name })),
		auto: true,
	});
}
