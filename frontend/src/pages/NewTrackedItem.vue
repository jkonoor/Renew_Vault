<script setup>
import { computed, reactive } from "vue";
import { useRouter } from "vue-router";
import { Button, ErrorMessage, FormControl, createResource } from "frappe-ui";
import { useLinkOptions } from "@/composables/useLinkOptions";
import ReminderRulesEditor from "@/components/ReminderRulesEditor.vue";

const router = useRouter();

const form = reactive({
	title: "",
	document_type: "",
	vendor: "",
	issue_date: "",
	expiry_date: "",
	owner_person: "",
	assignee: "",
	notes: "",
	reminder_rules: [],
});

const isValid = computed(() => form.title !== "" && form.expiry_date !== "");

const documentTypes = useLinkOptions("Document Type");
const vendors = useLinkOptions("Vendor");
const users = useLinkOptions("User");

const createItem = createResource({
	url: "frappe.client.insert",
	makeParams: () => {
		const values = Object.fromEntries(
			Object.entries(form).filter(([, value]) => value !== ""),
		);
		return { doc: { doctype: "Tracked Item", ...values } };
	},
	onSuccess: (doc) => router.push(`/items/${doc.name}`),
});
</script>

<template>
	<div class="p-6">
		<RouterLink to="/" class="text-sm text-ink-gray-6 hover:underline"
			>← Tracked Items</RouterLink
		>
		<h1 class="mb-6 mt-2 text-xl font-semibold text-ink-gray-9">New Tracked Item</h1>
		<div class="flex max-w-2xl flex-col gap-4">
			<FormControl v-model="form.title" label="Title" required />
			<div class="grid grid-cols-2 gap-4">
				<FormControl
					type="autocomplete"
					label="Document Type"
					:options="documentTypes.data || []"
					:model-value="form.document_type"
					@update:model-value="(option) => (form.document_type = option?.value ?? '')"
				/>
				<FormControl
					type="autocomplete"
					label="Vendor"
					:options="vendors.data || []"
					:model-value="form.vendor"
					@update:model-value="(option) => (form.vendor = option?.value ?? '')"
				/>
			</div>
			<div class="grid grid-cols-2 gap-4">
				<FormControl v-model="form.issue_date" type="date" label="Issue Date" />
				<FormControl v-model="form.expiry_date" type="date" label="Expiry Date" required />
			</div>
			<div class="grid grid-cols-2 gap-4">
				<FormControl
					type="autocomplete"
					label="Owner"
					:options="users.data || []"
					:model-value="form.owner_person"
					@update:model-value="(option) => (form.owner_person = option?.value ?? '')"
				/>
				<FormControl
					type="autocomplete"
					label="Assignee"
					:options="users.data || []"
					:model-value="form.assignee"
					@update:model-value="(option) => (form.assignee = option?.value ?? '')"
				/>
			</div>
			<FormControl v-model="form.notes" type="textarea" label="Notes" />
			<div>
				<span class="mb-2 block text-sm text-ink-gray-6">Reminder Rules</span>
				<ReminderRulesEditor v-model="form.reminder_rules" />
			</div>
			<ErrorMessage :message="createItem.error" />
			<Button
				variant="solid"
				label="Create"
				:loading="createItem.loading"
				:disabled="!isValid"
				class="w-fit"
				@click="createItem.submit()"
			/>
		</div>
	</div>
</template>
