import { expect, test } from '@playwright/test';
import { createDoc, deleteDoc } from '../helpers/frappe';

const DOCTYPE = 'Tracked Item';

/** ISO date `days` from today (server recomputes status on save). */
function isoDaysFromNow(days: number): string {
	const d = new Date();
	d.setDate(d.getDate() + days);
	return d.toISOString().slice(0, 10);
}

/**
 * End-to-end coverage for the RenewVault SPA (/renew_vault).
 * Seeds Tracked Items via the REST API, then asserts the Vue list view
 * renders them with the status computed by the backend.
 */
test.describe('Tracked Items list', () => {
	const created: string[] = [];
	const stamp = Date.now();
	const activeTitle = `E2E Active ${stamp}`;
	const expiringTitle = `E2E Expiring ${stamp}`;

	test.beforeAll(async ({ request }) => {
		created.push(
			(
				await createDoc<{ name: string }>(request, DOCTYPE, {
					title: activeTitle,
					expiry_date: isoDaysFromNow(365),
					reminder_rules: [{ days_before: 30, label: 'First notice' }],
				})
			).name,
		);
		created.push(
			(
				await createDoc<{ name: string }>(request, DOCTYPE, {
					title: expiringTitle,
					expiry_date: isoDaysFromNow(10),
				})
			).name,
		);
	});

	test.afterAll(async ({ request }) => {
		for (const name of created) {
			await deleteDoc(request, DOCTYPE, name).catch(() => {});
		}
	});

	test('renders seeded items with computed status badges', async ({ page }) => {
		await page.goto('/renew_vault');
		await page.waitForLoadState('networkidle');

		await expect(page).not.toHaveURL(/.*login.*/);
		await expect(
			page.getByRole('heading', { name: 'Tracked Items' }),
		).toBeVisible();

		const activeRow = page.locator('button', { hasText: activeTitle });
		await expect(activeRow).toBeVisible();
		await expect(activeRow.getByText('Active', { exact: true })).toBeVisible();

		const expiringRow = page.locator('button', {
			hasText: expiringTitle,
		});
		await expect(expiringRow).toBeVisible();
		await expect(
			expiringRow.getByText('Expiring Soon', { exact: true }),
		).toBeVisible();
	});

	test('opens the detail page from a list row', async ({ page }) => {
		await page.goto('/renew_vault');
		await page.waitForLoadState('networkidle');

		await page.getByRole('link', { name: activeTitle }).click();
		await expect(page).toHaveURL(/\/items\/.+/);
		await expect(
			page.getByRole('heading', { name: activeTitle }),
		).toBeVisible();
		await expect(page.getByText('Active', { exact: true })).toBeVisible();
		await expect(page.getByText('Owner')).toBeVisible();
		await expect(
			page.getByText('30 days before — First notice'),
		).toBeVisible();
	});
});
