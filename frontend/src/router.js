import { createRouter, createWebHistory } from "vue-router";

const routes = [
	{
		path: "/",
		name: "TrackedItems",
		component: () => import("@/pages/TrackedItems.vue"),
	},
	{
		path: "/items/:id",
		name: "TrackedItem",
		component: () => import("@/pages/TrackedItem.vue"),
		props: true,
	},
];

export default createRouter({
	history: createWebHistory("/renew_vault"),
	routes,
});
