<script setup>
import { Badge, createResource } from "frappe-ui";

const STATUS_THEME = {
	Active: "green",
	"Expiring Soon": "orange",
	Expired: "red",
	Cancelled: "gray",
};

const CARDS = [
	{ label: "Active", key: "Active" },
	{ label: "Expiring Soon", key: "Expiring Soon" },
	{ label: "Expired", key: "Expired" },
	{ label: "Cancelled", key: "Cancelled" },
];

const isManager = window.is_manager;

const summary = createResource({
	url: "renew_vault.api.dashboard.get_summary",
	auto: isManager,
});
</script>

<template>
	<div class="p-6">
		<RouterLink to="/" class="text-sm text-ink-gray-6 hover:underline"
			>← Tracked Items</RouterLink
		>
		<p v-if="!isManager" class="mt-2 text-ink-gray-6">
			Only RenewVault Managers can view the dashboard.
		</p>
		<template v-else-if="summary.data">
			<h1 class="mb-6 mt-2 text-xl font-semibold text-ink-gray-9">Dashboard</h1>

			<div class="grid grid-cols-5 gap-4">
				<div class="rounded-lg border p-4">
					<div class="text-sm text-ink-gray-6">Total</div>
					<div class="text-2xl font-semibold text-ink-gray-9">{{ summary.data.total }}</div>
				</div>
				<div v-for="card in CARDS" :key="card.key" class="rounded-lg border p-4">
					<div class="text-sm text-ink-gray-6">{{ card.label }}</div>
					<div class="text-2xl font-semibold text-ink-gray-9">
						{{ summary.data.counts[card.key] }}
					</div>
				</div>
			</div>

			<div class="mt-8 max-w-2xl">
				<h2 class="mb-2 text-base font-semibold text-ink-gray-9">Needs Attention</h2>
				<ul v-if="summary.data.needs_attention.length" class="flex flex-col gap-2">
					<li
						v-for="row in summary.data.needs_attention"
						:key="row.name"
						class="flex items-center justify-between text-sm"
					>
						<RouterLink :to="`/items/${row.name}`" class="font-medium text-ink-gray-9 hover:underline">
							{{ row.title }}
						</RouterLink>
						<div class="flex items-center gap-3">
							<span class="text-ink-gray-6">{{ row.expiry_date }}</span>
							<Badge :theme="STATUS_THEME[row.status] || 'gray'">{{ row.status }}</Badge>
						</div>
					</li>
				</ul>
				<p v-else class="text-sm text-ink-gray-5">Nothing needs attention.</p>
			</div>
		</template>
	</div>
</template>
