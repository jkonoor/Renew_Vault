<script setup>
import { Button, createListResource, ListView } from "frappe-ui";

const STATUS_THEME = {
	Active: "green",
	"Expiring Soon": "orange",
	Expired: "red",
};

const columns = [
	{ label: "Title", key: "title", width: 2 },
	{ label: "Type", key: "document_type" },
	{ label: "Vendor", key: "vendor" },
	{ label: "Expiry Date", key: "expiry_date" },
	{ label: "Status", key: "status" },
];

const items = createListResource({
	doctype: "Tracked Item",
	fields: ["name", "title", "document_type", "vendor", "expiry_date", "status"],
	orderBy: "expiry_date asc",
	pageLength: 100,
	auto: true,
});

const isManager = window.is_manager;
</script>

<template>
	<div class="p-6">
		<div class="mb-4 flex items-center justify-between">
			<h1 class="text-xl font-semibold text-ink-gray-9">Tracked Items</h1>
			<div class="flex items-center gap-2">
				<Button label="Dashboard" :route="{ path: '/dashboard' }" />
				<Button v-if="isManager" label="Settings" :route="{ path: '/settings' }" />
				<Button variant="solid" label="New" :route="{ path: '/items/new' }" />
			</div>
		</div>
		<ListView
			class="h-[calc(100vh-8rem)]"
			:columns="columns"
			:rows="items.data || []"
			row-key="name"
		>
			<template #cell="{ item, row, column }">
				<Badge v-if="column.key === 'status'" :theme="STATUS_THEME[item] || 'gray'">{{
					item
				}}</Badge>
				<RouterLink
					v-else-if="column.key === 'title'"
					:to="`/items/${row.name}`"
					class="font-medium text-ink-gray-9 hover:underline"
					>{{ item }}</RouterLink
				>
				<span v-else class="text-ink-gray-7">{{ item }}</span>
			</template>
		</ListView>
	</div>
</template>
