import { createRouter, createWebHistory } from "vue-router";

const routes = [
	{
		path: "/",
		name: "TrackedItems",
		component: () => import("@/pages/TrackedItems.vue"),
	},
	{
		path: "/items/new",
		name: "NewTrackedItem",
		component: () => import("@/pages/NewTrackedItem.vue"),
	},
	{
		path: "/items/:id",
		name: "TrackedItem",
		component: () => import("@/pages/TrackedItem.vue"),
		props: true,
	},
	{
		path: "/items/:id/edit",
		name: "EditTrackedItem",
		component: () => import("@/pages/EditTrackedItem.vue"),
		props: true,
	},
	{
		path: "/settings",
		name: "Settings",
		component: () => import("@/pages/Settings.vue"),
	},
	{
		path: "/dashboard",
		name: "Dashboard",
		component: () => import("@/pages/Dashboard.vue"),
	},
];

export default createRouter({
	history: createWebHistory("/renew_vault"),
	routes,
});
