<script setup>
import { createListResource } from "frappe-ui";

const props = defineProps({ docname: { type: String, required: true } });

const logs = createListResource({
	doctype: "Reminder Log",
	fields: ["name", "rule_days_before", "sent_on", "recipient", "channel", "status", "error"],
	filters: { tracked_item: props.docname },
	orderBy: "sent_on desc",
	auto: true,
});
</script>

<template>
	<div class="flex flex-col gap-2">
		<ul v-if="logs.data?.length" class="flex flex-col gap-1">
			<li v-for="log in logs.data" :key="log.name" class="text-sm text-ink-gray-8">
				{{ log.sent_on }} —
				{{ log.rule_days_before ? `${log.rule_days_before} days before` : "Escalation" }} —
				{{ log.channel }} to {{ log.recipient }} —
				<span :class="log.status === 'Failed' ? 'text-ink-red-4' : 'text-ink-green-3'">{{
					log.status
				}}</span>
				<span v-if="log.error"> ({{ log.error }})</span>
			</li>
		</ul>
		<p v-else class="text-sm text-ink-gray-5">No reminders sent yet.</p>
	</div>
</template>
