import { expect, test } from '@playwright/test';
import { createDoc, deleteDoc } from '../helpers/frappe';
import { loginViaAPI } from '../helpers/auth';
import { createTestUser, deleteTestUser, TestUser } from '../helpers/users';

const DOCTYPE = 'Tracked Item';

/** ISO date `days` from today (server recomputes status on save). */
function isoDaysFromNow(days: number): string {
	const d = new Date();
	d.setDate(d.getDate() + days);
	return d.toISOString().slice(0, 10);
}

/**
 * End-to-end coverage for Tracked Item visibility scoping (Phase 5 slice 1):
 * a RenewVault User sees only their own item through the real SPA/session,
 * while Administrator (System Manager) sees both.
 */
test.describe('Tracked Item RBAC', () => {
	const stamp = Date.now();
	const ownedTitle = `E2E RBAC Owned ${stamp}`;
	const othersTitle = `E2E RBAC Other ${stamp}`;
	let rvUser: TestUser;
	const created: string[] = [];

	test.beforeAll(async ({ request }) => {
		rvUser = await createTestUser(request, 'RenewVault User');

		created.push(
			(
				await createDoc<{ name: string }>(request, DOCTYPE, {
					title: ownedTitle,
					expiry_date: isoDaysFromNow(60),
					owner_person: rvUser.name,
				})
			).name,
		);
		created.push(
			(
				await createDoc<{ name: string }>(request, DOCTYPE, {
					title: othersTitle,
					expiry_date: isoDaysFromNow(60),
					owner_person: 'Administrator',
				})
			).name,
		);
	});

	test.afterAll(async ({ request }) => {
		for (const name of created) {
			await deleteDoc(request, DOCTYPE, name).catch(() => {});
		}
		await deleteTestUser(request, rvUser);
	});

	test('a RenewVault User only sees their own item in the list', async ({ browser }) => {
		const userContext = await browser.newContext();
		await loginViaAPI(userContext.request, rvUser.email, rvUser.password);
		const page = await userContext.newPage();

		await page.goto('/renew_vault');
		await page.waitForLoadState('networkidle');

		await expect(page.locator('button', { hasText: ownedTitle })).toBeVisible();
		await expect(page.locator('button', { hasText: othersTitle })).toHaveCount(0);

		await userContext.close();
	});

	test('a RenewVault Manager sees items owned by anyone', async ({ page }) => {
		await page.goto('/renew_vault');
		await page.waitForLoadState('networkidle');

		const search = page.getByPlaceholder('Search title or vendor...');
		await search.fill(`E2E RBAC`);
		await expect(page.locator('button', { hasText: ownedTitle })).toBeVisible();
		await expect(page.locator('button', { hasText: othersTitle })).toBeVisible();
	});
});
