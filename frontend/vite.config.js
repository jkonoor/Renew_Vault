import path from "node:path";
import vue from "@vitejs/plugin-vue";
import frappeui from "frappe-ui/vite";
import { defineConfig } from "vite";

export default defineConfig({
	plugins: [
		frappeui({
			frappeProxy: {
				port: 8004,
				source: "^/(app|login|api|assets|files|private)",
			},
			jinjaBootData: true,
			lucideIcons: true,
			buildConfig: {
				indexHtmlPath: "../renew_vault/www/renew_vault.html",
				emptyOutDir: true,
				sourcemap: true,
			},
		}),
		vue(),
	],
	resolve: {
		alias: {
			"@": path.resolve(__dirname, "src"),
			"tailwind.config.js": path.resolve(__dirname, "tailwind.config.js"),
		},
	},
	build: {
		outDir: "../renew_vault/public/frontend",
		emptyOutDir: true,
		target: "es2015",
	},
	optimizeDeps: {
		// frappe-ui ships as source with ~icons virtual imports esbuild can't
		// pre-bundle; excluding it routes it through the Vite plugin pipeline.
		// Its CJS deps still need pre-bundling to ESM, so include them explicitly.
		exclude: ["frappe-ui"],
		include: [
			"feather-icons",
			"highlight.js/lib/core",
			"interactjs",
			"debug",
			"socket.io-client",
		],
	},
	server: {
		allowedHosts: true,
	},
});
