<script setup>
import { Button, FileUploader, createListResource } from "frappe-ui";

const props = defineProps({ docname: { type: String, required: true } });

const files = createListResource({
	doctype: "File",
	fields: ["name", "file_name", "file_url"],
	filters: { attached_to_doctype: "Tracked Item", attached_to_name: props.docname },
	orderBy: "creation desc",
	auto: true,
});

function removeFile(name) {
	files.delete.submit(name);
}
</script>

<template>
	<div class="flex flex-col gap-2">
		<ul v-if="files.data?.length" class="flex flex-col gap-1">
			<li
				v-for="file in files.data"
				:key="file.name"
				class="flex items-center justify-between gap-2 text-sm text-ink-gray-8"
			>
				<a :href="file.file_url" target="_blank" class="hover:underline">{{
					file.file_name
				}}</a>
				<Button
					variant="ghost"
					icon="x"
					label="Remove attachment"
					@click="removeFile(file.name)"
				/>
			</li>
		</ul>
		<p v-else class="text-sm text-ink-gray-5">No attachments yet.</p>
		<FileUploader
			:upload-args="{ doctype: 'Tracked Item', docname, private: true }"
			@success="files.reload"
		>
			<template #default="{ openFileSelector, uploading, progress }">
				<Button
					label="Attach File"
					class="w-fit"
					:loading="uploading"
					@click="openFileSelector"
				>
					{{ uploading ? `Uploading ${progress}%` : "Attach File" }}
				</Button>
			</template>
		</FileUploader>
	</div>
</template>
