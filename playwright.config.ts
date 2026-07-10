import { defineConfig, devices } from '@playwright/test';

// Auth state file path (added to .gitignore)
const authFile = 'e2e/.auth/user.json';

/**
 * Playwright configuration for RenewVault E2E tests.
 *
 * Uses the recommended "setup project" pattern for authentication:
 * 1. Setup project runs first and saves an auth state file
 * 2. Other projects depend on setup and reuse the stored auth state
 *
 * @see https://playwright.dev/docs/auth
 */
export default defineConfig({
	testDir: './e2e/tests',
	fullyParallel: false, // Sequential for Frappe state consistency
	forbidOnly: !!process.env.CI,
	retries: process.env.CI ? 2 : 0,
	workers: 1, // Single worker for Frappe session management
	// CI shards run across machines: blob reports per shard are merged into
	// one HTML report by the merge-reports job; the github reporter still
	// annotates failures inline per shard.
	reporter: process.env.CI ? [['github'], ['blob']] : 'html',
	timeout: 60000,
	expect: {
		timeout: 10000,
	},
	use: {
		baseURL: process.env.BASE_URL || 'http://renew.local:8000',
		trace: 'on-first-retry',
		video: 'retain-on-failure',
		screenshot: 'only-on-failure',
		actionTimeout: 15000,
		navigationTimeout: 30000,
		launchOptions: {
			args: ['--host-resolver-rules=MAP renew.local 127.0.0.1'],
		},
	},
	projects: [
		{
			name: 'setup',
			testMatch: /auth\.setup\.ts/,
		},
		{
			name: 'chromium',
			use: {
				...devices['Desktop Chrome'],
				storageState: authFile,
			},
			dependencies: ['setup'],
		},
	],
});
