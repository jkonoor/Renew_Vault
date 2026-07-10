<script setup>
import { reactive, ref } from "vue";
import {
	Badge,
	Button,
	Dialog,
	ErrorMessage,
	FileUploader,
	FormControl,
	createDocumentResource,
} from "frappe-ui";
import ItemAttachments from "@/components/ItemAttachments.vue";
import ItemAuditLog from "@/components/ItemAuditLog.vue";
import RenewalHistory from "@/components/RenewalHistory.vue";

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
	whitelistedMethods: { cancel: "cancel", renew: "renew" },
});

function confirmCancel() {
	if (confirm("Cancel this item? This cannot be undone from here.")) {
		item.cancel.submit();
	}
}

const showRenewDialog = ref(false);
const renewForm = reactive({ new_expiry: "", attachment: "" });
const renewalsKey = ref(0);

function openRenewDialog() {
	renewForm.new_expiry = "";
	renewForm.attachment = "";
	showRenewDialog.value = true;
}

function submitRenew(close) {
	item.renew.submit(
		{ new_expiry: renewForm.new_expiry, attachment: renewForm.attachment || undefined },
		{
			onSuccess: () => {
				renewalsKey.value++;
				close();
			},
		},
	);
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
				label="Renew"
				theme="green"
				@click="openRenewDialog"
			/>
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
			<h2 class="mb-2 text-base font-semibold text-ink-gray-9">Renewals</h2>
			<RenewalHistory :key="renewalsKey" :docname="id" />
		</div>

		<div class="mt-8 max-w-2xl">
			<h2 class="mb-2 text-base font-semibold text-ink-gray-9">Audit</h2>
			<ItemAuditLog :docname="id" />
		</div>

		<Dialog v-model="showRenewDialog" :options="{ title: 'Renew Item', size: 'sm' }">
			<template #body-content>
				<div class="flex flex-col gap-4">
					<FormControl
						v-model="renewForm.new_expiry"
						type="date"
						label="New Expiry Date"
						required
					/>
					<FileUploader
						:upload-args="{ doctype: 'Tracked Item', docname: id, private: true }"
						@success="(file) => (renewForm.attachment = file.file_url)"
					>
						<template #default="{ openFileSelector, uploading, progress }">
							<Button :loading="uploading" @click="openFileSelector">
								{{
									uploading
										? `Uploading ${progress}%`
										: renewForm.attachment
											? "Replace Attachment"
											: "Attach Proof (optional)"
								}}
							</Button>
						</template>
					</FileUploader>
					<ErrorMessage :message="item.renew.error" />
				</div>
			</template>
			<template #actions="{ close }">
				<Button
					variant="solid"
					label="Renew"
					class="w-full"
					:loading="item.renew.loading"
					:disabled="!renewForm.new_expiry"
					@click="submitRenew(close)"
				/>
			</template>
		</Dialog>
	</div>
</template>
