<script setup>
import { computed } from "vue";
import { Button, ErrorMessage, FormControl, createDocumentResource } from "frappe-ui";

const isManager = window.is_manager;

const settings = createDocumentResource({
	doctype: "RenewVault Settings",
	name: "RenewVault Settings",
	auto: isManager,
});

const isValid = computed(
	() =>
		settings.doc &&
		settings.doc.expiring_soon_days > 0 &&
		settings.doc.escalation_interval > 0,
);
</script>

<template>
	<div class="p-6">
		<RouterLink to="/" class="text-sm text-ink-gray-6 hover:underline"
			>← Tracked Items</RouterLink
		>
		<h1 class="mb-6 mt-2 text-xl font-semibold text-ink-gray-9">RenewVault Settings</h1>
		<p v-if="!isManager" class="text-ink-gray-6">
			Only RenewVault Managers can view or edit these settings.
		</p>
		<div v-else-if="settings.doc" class="flex max-w-md flex-col gap-4">
			<FormControl
				v-model="settings.doc.expiring_soon_days"
				type="number"
				label="Expiring Soon Days"
				description="Days before expiry an item is marked &quot;Expiring Soon&quot;"
			/>
			<FormControl
				v-model="settings.doc.escalation_interval"
				type="number"
				label="Escalation Interval"
				description="Days between escalation reminders once an item has expired"
			/>
			<ErrorMessage :message="settings.save.error" />
			<Button
				variant="solid"
				label="Save"
				:loading="settings.save.loading"
				:disabled="!isValid"
				class="w-fit"
				@click="settings.save.submit()"
			/>
		</div>
	</div>
</template>
