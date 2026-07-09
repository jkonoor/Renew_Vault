<script setup>
import { Button, FormControl } from "frappe-ui";

const props = defineProps({ modelValue: { type: Array, default: () => [] } });
const emit = defineEmits(["update:modelValue"]);

function addRule() {
	emit("update:modelValue", [...props.modelValue, { days_before: "", label: "" }]);
}

function removeRule(index) {
	emit(
		"update:modelValue",
		props.modelValue.filter((_, i) => i !== index),
	);
}

function updateRule(index, key, value) {
	emit(
		"update:modelValue",
		props.modelValue.map((row, i) => (i === index ? { ...row, [key]: value } : row)),
	);
}
</script>

<template>
	<div class="flex flex-col gap-2">
		<div
			v-for="(rule, index) in modelValue"
			:key="rule.name || index"
			class="flex items-start gap-2"
		>
			<FormControl
				type="number"
				placeholder="Days before"
				:model-value="rule.days_before"
				@update:model-value="(value) => updateRule(index, 'days_before', value)"
			/>
			<FormControl
				placeholder="Label"
				:model-value="rule.label"
				@update:model-value="(value) => updateRule(index, 'label', value)"
			/>
			<Button
				variant="ghost"
				icon="x"
				label="Remove reminder rule"
				@click="removeRule(index)"
			/>
		</div>
		<Button label="Add Reminder Rule" class="w-fit" @click="addRule" />
	</div>
</template>
