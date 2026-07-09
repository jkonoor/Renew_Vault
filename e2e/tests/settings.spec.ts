import { expect, test } from '@playwright/test';
import { updateDoc } from '../helpers/frappe';

const DOCTYPE = 'RenewVault Settings';

async function getSettings(request: import('@playwright/test').APIRequestContext) {
	const response = await request.get(`/api/resource/${DOCTYPE}/${DOCTYPE}`);
	if (!response.ok()) {
		throw new Error(`Failed to get ${DOCTYPE}: ${await response.text()}`);
	}
	return (await response.json()).data as {
		expiring_soon_days: number;
		escalation_interval: number;
	};
}

/**
 * End-to-end coverage for the RenewVault Settings SPA page (/renew_vault/settings).
 * Restores the original values in afterAll so other suites relying on the
 * defaults (30 / 7) aren't affected by this run.
 */
test.describe('RenewVault Settings', () => {
	let original: { expiring_soon_days: number; escalation_interval: number };

	test.beforeAll(async ({ request }) => {
		original = await getSettings(request);
	});

	test.afterAll(async ({ request }) => {
		await updateDoc(request, DOCTYPE, DOCTYPE, {
			expiring_soon_days: original.expiring_soon_days,
			escalation_interval: original.escalation_interval,
		});
	});

	test('edits and persists expiring soon days and escalation interval', async ({ page }) => {
		await page.goto('/renew_vault');
		await page.getByRole('button', { name: 'Settings' }).click();
		await expect(
			page.getByRole('heading', { name: 'RenewVault Settings' }),
		).toBeVisible();

		await page.getByLabel('Expiring Soon Days').fill('45');
		await page.getByLabel('Escalation Interval').fill('3');
		await page.getByRole('button', { name: 'Save' }).click();
		await page.waitForLoadState('networkidle');

		await page.reload();
		await expect(page.getByLabel('Expiring Soon Days')).toHaveValue('45');
		await expect(page.getByLabel('Escalation Interval')).toHaveValue('3');
	});
});
