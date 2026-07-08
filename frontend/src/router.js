import { createRouter, createWebHistory } from "vue-router";

const routes = [
	{
		path: "/",
		name: "TrackedItems",
		component: () => import("@/pages/TrackedItems.vue"),
	},
];

export default createRouter({
	history: createWebHistory("/renew_vault"),
	routes,
});
