<script setup>
import { computed } from "vue";
import { useRouter } from "vue-router";
import { Button, ErrorMessage, FormControl, createDocumentResource } from "frappe-ui";
import { useLinkOptions } from "@/composables/useLinkOptions";
import ReminderRulesEditor from "@/components/ReminderRulesEditor.vue";

const props = defineProps({ id: { type: String, required: true } });
const router = useRouter();

const item = createDocumentResource({
	doctype: "Tracked Item",
	name: props.id,
	auto: true,
});

const isValid = computed(
	() => item.doc && item.doc.title !== "" && item.doc.expiry_date !== "",
);

const documentTypes = useLinkOptions("Document Type");
const vendors = useLinkOptions("Vendor");
const users = useLinkOptions("User");

async function save() {
	await item.save.submit();
	if (!item.save.error) router.push(`/items/${props.id}`);
}
</script>

<template>
	<div class="p-6" v-if="item.doc">
		<RouterLink :to="`/items/${id}`" class="text-sm text-ink-gray-6 hover:underline"
			>← {{ item.doc.title }}</RouterLink
		>
		<h1 class="mb-6 mt-2 text-xl font-semibold text-ink-gray-9">Edit Tracked Item</h1>
		<div class="flex max-w-2xl flex-col gap-4">
			<FormControl v-model="item.doc.title" label="Title" required />
			<div class="grid grid-cols-2 gap-4">
				<FormControl
					type="autocomplete"
					label="Document Type"
					:options="documentTypes.data || []"
					:model-value="item.doc.document_type"
					@update:model-value="(option) => (item.doc.document_type = option?.value ?? '')"
				/>
				<FormControl
					type="autocomplete"
					label="Vendor"
					:options="vendors.data || []"
					:model-value="item.doc.vendor"
					@update:model-value="(option) => (item.doc.vendor = option?.value ?? '')"
				/>
			</div>
			<div class="grid grid-cols-2 gap-4">
				<FormControl v-model="item.doc.issue_date" type="date" label="Issue Date" />
				<FormControl v-model="item.doc.expiry_date" type="date" label="Expiry Date" required />
			</div>
			<div class="grid grid-cols-2 gap-4">
				<FormControl
					type="autocomplete"
					label="Owner"
					:options="users.data || []"
					:model-value="item.doc.owner_person"
					@update:model-value="(option) => (item.doc.owner_person = option?.value ?? '')"
				/>
				<FormControl
					type="autocomplete"
					label="Assignee"
					:options="users.data || []"
					:model-value="item.doc.assignee"
					@update:model-value="(option) => (item.doc.assignee = option?.value ?? '')"
				/>
			</div>
			<FormControl v-model="item.doc.notes" type="textarea" label="Notes" />
			<div>
				<span class="mb-2 block text-sm text-ink-gray-6">Reminder Rules</span>
				<ReminderRulesEditor
					:model-value="item.doc.reminder_rules || []"
					@update:model-value="(rows) => (item.doc.reminder_rules = rows)"
				/>
			</div>
			<ErrorMessage :message="item.save.error" />
			<Button
				variant="solid"
				label="Save"
				:loading="item.save.loading"
				:disabled="!isValid"
				class="w-fit"
				@click="save"
			/>
		</div>
	</div>
</template>
