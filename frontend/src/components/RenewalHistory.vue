<script setup>
import { createListResource } from "frappe-ui";

const props = defineProps({ docname: { type: String, required: true } });

const renewals = createListResource({
	doctype: "Renewal History",
	fields: ["name", "old_expiry", "new_expiry", "renewed_by", "renewed_on", "attachment"],
	filters: { tracked_item: props.docname },
	orderBy: "renewed_on desc",
	auto: true,
});
</script>

<template>
	<div class="flex flex-col gap-2">
		<ul v-if="renewals.data?.length" class="flex flex-col gap-1">
			<li v-for="renewal in renewals.data" :key="renewal.name" class="text-sm text-ink-gray-8">
				{{ renewal.old_expiry || "—" }} → {{ renewal.new_expiry }} — renewed by
				{{ renewal.renewed_by }} on {{ renewal.renewed_on }}
				<a
					v-if="renewal.attachment"
					:href="renewal.attachment"
					target="_blank"
					class="hover:underline"
					>(attachment)</a
				>
			</li>
		</ul>
		<p v-else class="text-sm text-ink-gray-5">No renewals yet.</p>
	</div>
</template>
