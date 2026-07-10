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
 * End-to-end coverage for the RenewVault Dashboard page (/renew_vault/dashboard).
 * Seeds one item per status via the REST API, then asserts the needs-attention
 * list surfaces the expiring/expired ones (and not the active one).
 */
test.describe('Dashboard', () => {
	const created: string[] = [];
	const stamp = Date.now();
	const activeTitle = `E2E Dashboard Active ${stamp}`;
	const expiringTitle = `E2E Dashboard Expiring ${stamp}`;
	const expiredTitle = `E2E Dashboard Expired ${stamp}`;

	test.beforeAll(async ({ request }) => {
		created.push(
			(await createDoc<{ name: string }>(request, DOCTYPE, { title: activeTitle, expiry_date: isoDaysFromNow(365) }))
				.name,
		);
		created.push(
			(await createDoc<{ name: string }>(request, DOCTYPE, { title: expiringTitle, expiry_date: isoDaysFromNow(10) }))
				.name,
		);
		created.push(
			(await createDoc<{ name: string }>(request, DOCTYPE, { title: expiredTitle, expiry_date: isoDaysFromNow(-5) }))
				.name,
		);
	});

	test.afterAll(async ({ request }) => {
		for (const name of created) {
			await deleteDoc(request, DOCTYPE, name).catch(() => {});
		}
	});

	test('shows status counts and lists items needing attention', async ({ page }) => {
		await page.goto('/renew_vault');
		await page.getByRole('button', { name: 'Dashboard', exact: true }).click();
		await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible();

		await expect(page.getByText('Total')).toBeVisible();

		const attention = page.getByText('Needs Attention').locator('..');
		await expect(attention.getByText(expiringTitle)).toBeVisible();
		await expect(attention.getByText(expiredTitle)).toBeVisible();
		await expect(page.getByText(activeTitle)).toHaveCount(0);
	});
});
