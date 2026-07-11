<script setup>
import { computed, ref, watch } from "vue";
import { Button, createListResource, FormControl, ListView } from "frappe-ui";
import { useLinkOptions } from "@/composables/useLinkOptions";

const STATUS_THEME = {
	Active: "green",
	"Expiring Soon": "orange",
	Expired: "red",
};

const STATUS_OPTIONS = [
	{ label: "All Statuses", value: "" },
	{ label: "Active", value: "Active" },
	{ label: "Expiring Soon", value: "Expiring Soon" },
	{ label: "Expired", value: "Expired" },
	{ label: "Cancelled", value: "Cancelled" },
];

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

const search = ref("");
const filterType = ref("");
const filterVendor = ref("");
const filterStatus = ref("");
const filterOwner = ref("");
const filterAssignee = ref("");

const documentTypes = useLinkOptions("Document Type");
const vendors = useLinkOptions("Vendor");
const users = useLinkOptions("User");

const documentTypeOptions = computed(() => [
	{ label: "All Types", value: "" },
	...(documentTypes.data || []),
]);
const vendorOptions = computed(() => [
	{ label: "All Vendors", value: "" },
	...(vendors.data || []),
]);
const ownerOptions = computed(() => [{ label: "All Owners", value: "" }, ...(users.data || [])]);
const assigneeOptions = computed(() => [
	{ label: "All Assignees", value: "" },
	...(users.data || []),
]);

function applyFilters() {
	const filters = {};
	if (filterType.value) filters.document_type = filterType.value;
	if (filterVendor.value) filters.vendor = filterVendor.value;
	if (filterStatus.value) filters.status = filterStatus.value;
	if (filterOwner.value) filters.owner_person = filterOwner.value;
	if (filterAssignee.value) filters.assignee = filterAssignee.value;

	items.update({
		filters,
		orFilters: search.value
			? [
					["title", "like", `%${search.value}%`],
					["vendor", "like", `%${search.value}%`],
				]
			: [],
		start: 0,
	});
	items.reload();
}

let searchDebounceTimer = null;
watch(search, () => {
	clearTimeout(searchDebounceTimer);
	searchDebounceTimer = setTimeout(applyFilters, 300);
});
watch([filterType, filterVendor, filterStatus, filterOwner, filterAssignee], applyFilters);
</script>

<template>
	<div class="p-6">
		<div class="mb-4 flex items-center justify-between">
			<h1 class="text-xl font-semibold text-ink-gray-9">Tracked Items</h1>
			<div class="flex items-center gap-2">
				<Button v-if="isManager" label="Dashboard" :route="{ path: '/dashboard' }" />
				<Button v-if="isManager" label="Settings" :route="{ path: '/settings' }" />
				<Button variant="solid" label="New" :route="{ path: '/items/new' }" />
			</div>
		</div>
		<div class="mb-4 flex flex-wrap items-center gap-2">
			<FormControl
				class="w-64"
				type="text"
				v-model="search"
				placeholder="Search title or vendor..."
			/>
			<FormControl type="select" :options="documentTypeOptions" v-model="filterType" />
			<FormControl type="select" :options="vendorOptions" v-model="filterVendor" />
			<FormControl type="select" :options="STATUS_OPTIONS" v-model="filterStatus" />
			<FormControl type="select" :options="ownerOptions" v-model="filterOwner" />
			<FormControl type="select" :options="assigneeOptions" v-model="filterAssignee" />
		</div>
		<ListView
			class="h-[calc(100vh-10rem)]"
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
