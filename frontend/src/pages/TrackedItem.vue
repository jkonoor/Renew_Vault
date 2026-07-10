<script setup>
import { Badge, Button, createDocumentResource } from "frappe-ui";
import ItemAttachments from "@/components/ItemAttachments.vue";
import ItemAuditLog from "@/components/ItemAuditLog.vue";

const props = defineProps({ id: { type: String, required: true } });

const STATUS_THEME = {
	Active: "green",
	"Expiring Soon": "orange",
	Expired: "red",
	Cancelled: "gray",
};

const item = createDocumentResource({
	doctype: "Tracked Item",
	name: props.id,
	auto: true,
	whitelistedMethods: { cancel: "cancel" },
});

function confirmCancel() {
	if (confirm("Cancel this item? This cannot be undone from here.")) {
		item.cancel.submit();
	}
}

const fields = [
	{ label: "Document Type", key: "document_type" },
	{ label: "Vendor", key: "vendor" },
	{ label: "Issue Date", key: "issue_date" },
	{ label: "Expiry Date", key: "expiry_date" },
	{ label: "Owner", key: "owner_person" },
	{ label: "Assignee", key: "assignee" },
	{ label: "Notes", key: "notes" },
];
</script>

<template>
	<div class="p-6" v-if="item.doc">
		<RouterLink to="/" class="text-sm text-ink-gray-6 hover:underline"
			>← Tracked Items</RouterLink
		>
		<div class="mb-6 mt-2 flex items-center gap-3">
			<h1 class="text-xl font-semibold text-ink-gray-9">{{ item.doc.title }}</h1>
			<Badge :theme="STATUS_THEME[item.doc.status] || 'gray'">{{ item.doc.status }}</Badge>
			<Button label="Edit" :route="{ path: `/items/${id}/edit` }" />
			<Button
				v-if="item.doc.status !== 'Cancelled'"
				label="Cancel"
				theme="red"
				:loading="item.cancel.loading"
				@click="confirmCancel"
			/>
		</div>
		<dl class="grid max-w-2xl grid-cols-[10rem_1fr] gap-y-3">
			<template v-for="field in fields" :key="field.key">
				<dt class="text-sm text-ink-gray-6">{{ field.label }}</dt>
				<dd class="text-sm text-ink-gray-8">{{ item.doc[field.key] || "—" }}</dd>
			</template>
		</dl>

		<div class="mt-8 max-w-2xl">
			<h2 class="mb-2 text-base font-semibold text-ink-gray-9">Reminder Rules</h2>
			<ul v-if="item.doc.reminder_rules?.length" class="flex flex-col gap-1">
				<li
					v-for="rule in item.doc.reminder_rules"
					:key="rule.name"
					class="text-sm text-ink-gray-8"
				>
					{{ rule.days_before }} days before{{ rule.label ? ` — ${rule.label}` : "" }}
				</li>
			</ul>
			<p v-else class="text-sm text-ink-gray-5">No reminder rules yet.</p>
		</div>

		<div class="mt-8 max-w-2xl">
			<h2 class="mb-2 text-base font-semibold text-ink-gray-9">Attachments</h2>
			<ItemAttachments :docname="id" />
		</div>

		<div class="mt-8 max-w-2xl">
			<h2 class="mb-2 text-base font-semibold text-ink-gray-9">Audit</h2>
			<ItemAuditLog :docname="id" />
		</div>
	</div>
</template>
