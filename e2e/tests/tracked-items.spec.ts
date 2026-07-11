import * as fs from 'fs';
import * as path from 'path';
import { expect, Page, test } from '@playwright/test';
import { createDoc, deleteDoc, getList } from '../helpers/frappe';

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

	test('filters the list by search text and by status', async ({ page }) => {
		await page.goto('/renew_vault');
		await page.waitForLoadState('networkidle');

		const search = page.getByPlaceholder('Search title or vendor...');
		await search.fill(activeTitle);
		await expect(page.locator('button', { hasText: activeTitle })).toBeVisible();
		await expect(
			page.locator('button', { hasText: expiringTitle }),
		).toHaveCount(0);
		await search.fill('');

		await page
			.locator('[data-slot="trigger"]', { hasText: 'All Statuses' })
			.click();
		await page.getByRole('option', { name: 'Expiring Soon' }).click();
		await expect(
			page.locator('button', { hasText: expiringTitle }),
		).toBeVisible();
		await expect(page.locator('button', { hasText: activeTitle })).toHaveCount(0);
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

test.describe('Create Tracked Item', () => {
	const created: string[] = [];
	const stamp = Date.now();
	const documentTypeTitle = `E2E Doc Type ${stamp}`;
	const vendorTitle = `E2E Vendor ${stamp}`;

	test.beforeAll(async ({ request }) => {
		created.push(
			(
				await createDoc<{ name: string }>(request, 'Document Type', {
					title: documentTypeTitle,
				})
			).name,
		);
		created.push(
			(
				await createDoc<{ name: string }>(request, 'Vendor', {
					title: vendorTitle,
				})
			).name,
		);
	});

	test.afterAll(async ({ request }) => {
		for (const name of created) {
			await deleteDoc(request, 'Document Type', name).catch(() => {});
			await deleteDoc(request, 'Vendor', name).catch(() => {});
			await deleteDoc(request, DOCTYPE, name).catch(() => {});
		}
	});

	async function pickAutocomplete(page: Page, fieldLabel: string, query: string) {
		const field = page
			.locator('div.space-y-1\\.5', { hasText: fieldLabel })
			.first();
		await field.getByRole('button').click();
		await page.locator('input[type="text"]:visible').last().fill(query);
		await page.getByRole('option').filter({ hasText: query }).first().click();
	}

	test('creates an item from the SPA and lands on its detail page', async ({
		page,
	}) => {
		const title = `E2E Created ${stamp}`;

		await page.goto('/renew_vault');
		await page.waitForLoadState('networkidle');
		await page.getByRole('button', { name: 'New' }).click();
		await expect(page).toHaveURL(/\/items\/new/);

		await page.getByLabel('Title').fill(title);
		await pickAutocomplete(page, 'Document Type', documentTypeTitle);
		await pickAutocomplete(page, 'Vendor', vendorTitle);
		await page.locator('input[type="date"]').nth(1).fill('2027-01-01');
		await page.getByLabel('Notes').fill('Created by Playwright');
		await page.getByRole('button', { name: 'Add Reminder Rule' }).click();
		await page.getByPlaceholder('Days before').fill('14');
		await page.getByPlaceholder('Label').fill('Two week notice');

		await page.getByRole('button', { name: 'Create', exact: true }).click();
		await expect(page).toHaveURL(/\/items\/[a-zA-Z0-9]+$/);
		await expect(page.getByRole('heading', { name: title })).toBeVisible();
		await expect(page.getByText(documentTypeTitle)).toBeVisible();
		await expect(page.getByText(vendorTitle)).toBeVisible();
		await expect(page.getByText('Created by Playwright')).toBeVisible();
		await expect(page.getByText('14 days before — Two week notice')).toBeVisible();

		const newName = page.url().split('/').pop();
		if (newName) created.push(newName);
	});

	test('disables Create until title and expiry date are filled', async ({
		page,
	}) => {
		await page.goto('/renew_vault/items/new');
		await page.waitForLoadState('networkidle');

		const createButton = page.getByRole('button', { name: 'Create', exact: true });
		await expect(createButton).toBeDisabled();

		await page.getByLabel('Title').fill(`E2E Incomplete ${stamp}`);
		await expect(createButton).toBeDisabled();

		await page.locator('input[type="date"]').nth(1).fill('2027-01-01');
		await expect(createButton).toBeEnabled();
	});
});

test.describe('Edit Tracked Item', () => {
	const created: string[] = [];
	const stamp = Date.now();
	const originalTitle = `E2E Editable ${stamp}`;
	const updatedTitle = `E2E Edited ${stamp}`;

	test.beforeAll(async ({ request }) => {
		created.push(
			(
				await createDoc<{ name: string }>(request, DOCTYPE, {
					title: originalTitle,
					expiry_date: isoDaysFromNow(200),
					reminder_rules: [{ days_before: 60, label: 'Stale notice' }],
				})
			).name,
		);
	});

	test.afterAll(async ({ request }) => {
		for (const name of created) {
			await deleteDoc(request, DOCTYPE, name).catch(() => {});
		}
	});

	test('edits an item from its detail page and persists the change', async ({
		page,
	}) => {
		await page.goto(`/renew_vault/items/${created[0]}`);
		await page.waitForLoadState('networkidle');

		await page.getByRole('button', { name: 'Edit' }).click();
		await expect(page).toHaveURL(/\/items\/.+\/edit$/);

		await page.getByLabel('Title').fill(updatedTitle);
		await page.getByLabel('Notes').fill('Updated by Playwright');
		await page.getByPlaceholder('Days before').fill('45');
		await page.getByPlaceholder('Label').fill('Renewed notice');
		await page.getByRole('button', { name: 'Save', exact: true }).click();

		await expect(page).toHaveURL(new RegExp(`/items/${created[0]}$`));
		await expect(page.getByRole('heading', { name: updatedTitle })).toBeVisible();
		await expect(page.getByText('Updated by Playwright')).toBeVisible();
		await expect(page.getByText('45 days before — Renewed notice')).toBeVisible();
	});

	test('removes a reminder rule from the edit form', async ({ page }) => {
		await page.goto(`/renew_vault/items/${created[0]}/edit`);
		await page.waitForLoadState('networkidle');

		await expect(page.getByPlaceholder('Label')).toHaveValue('Renewed notice');
		await page.getByRole('button', { name: 'Remove reminder rule' }).click();
		await expect(page.getByPlaceholder('Label')).toHaveCount(0);
		await page.getByRole('button', { name: 'Save', exact: true }).click();

		await expect(page).toHaveURL(new RegExp(`/items/${created[0]}$`));
		await expect(page.getByText('No reminder rules yet.')).toBeVisible();
	});
});

test.describe('Cancel Tracked Item', () => {
	const created: string[] = [];
	const stamp = Date.now();
	const itemTitle = `E2E Cancel ${stamp}`;

	test.beforeAll(async ({ request }) => {
		created.push(
			(
				await createDoc<{ name: string }>(request, DOCTYPE, {
					title: itemTitle,
					expiry_date: isoDaysFromNow(90),
				})
			).name,
		);
	});

	test.afterAll(async ({ request }) => {
		for (const name of created) {
			await deleteDoc(request, DOCTYPE, name).catch(() => {});
		}
	});

	test('dismissing the confirm dialog leaves the item untouched', async ({
		page,
	}) => {
		await page.goto(`/renew_vault/items/${created[0]}`);
		await page.waitForLoadState('networkidle');

		page.once('dialog', (dialog) => dialog.dismiss());
		await expect(page.getByText('Active', { exact: true })).toBeVisible();
		await page.getByRole('button', { name: 'Cancel' }).click();

		await expect(page.getByText('Active', { exact: true })).toBeVisible();
		await expect(page.getByRole('button', { name: 'Cancel' })).toBeVisible();
	});

	test('cancels an item from the detail page and hides the Cancel button', async ({
		page,
	}) => {
		await page.goto(`/renew_vault/items/${created[0]}`);
		await page.waitForLoadState('networkidle');

		page.once('dialog', (dialog) => dialog.accept());
		await expect(page.getByText('Active', { exact: true })).toBeVisible();
		await page.getByRole('button', { name: 'Cancel' }).click();

		await expect(page.getByText('Cancelled', { exact: true })).toBeVisible();
		await expect(
			page.getByRole('button', { name: 'Cancel' }),
		).toHaveCount(0);
	});
});

test.describe('Renew Tracked Item', () => {
	const created: string[] = [];
	const stamp = Date.now();
	// Avoid "new"/"renew" substrings in the title: a renewed item can never be
	// deleted (Renewal History is immutable), so this title lives on forever
	// and would collide with the unrelated "New" button locator elsewhere.
	const itemTitle = `E2E Extend Expiry ${stamp}`;

	test.beforeAll(async ({ request }) => {
		created.push(
			(
				await createDoc<{ name: string }>(request, DOCTYPE, {
					title: itemTitle,
					expiry_date: isoDaysFromNow(-10),
				})
			).name,
		);
	});

	test.afterAll(async ({ request }) => {
		for (const name of created) {
			await deleteDoc(request, DOCTYPE, name).catch(() => {});
		}
	});

	test('renews an expired item and records renewal history', async ({
		page,
	}) => {
		await page.goto(`/renew_vault/items/${created[0]}`);
		await page.waitForLoadState('networkidle');

		await expect(page.getByText('Expired', { exact: true })).toBeVisible();
		await page.getByRole('button', { name: 'Renew' }).click();

		const dialog = page.getByRole('dialog');
		await expect(dialog.getByText('Renew Item')).toBeVisible();
		await dialog.locator('input[type="date"]').fill(isoDaysFromNow(90));
		await dialog.getByRole('button', { name: 'Renew' }).click();

		await expect(dialog).toBeHidden();
		await expect(page.getByText('Active', { exact: true })).toBeVisible();
		await expect(
			page.getByText(/renewed by Administrator/),
		).toBeVisible();
	});
});

test.describe('Attachments', () => {
	const created: string[] = [];
	const stamp = Date.now();
	const itemTitle = `E2E Attach ${stamp}`;
	const fileName = `e2e-attachment-${stamp}.txt`;
	const filePath = path.join(__dirname, fileName);

	test.beforeAll(async ({ request }) => {
		created.push(
			(
				await createDoc<{ name: string }>(request, DOCTYPE, {
					title: itemTitle,
					expiry_date: isoDaysFromNow(100),
				})
			).name,
		);
		fs.writeFileSync(filePath, 'e2e attachment contents');
	});

	test.afterAll(async ({ request }) => {
		fs.rmSync(filePath, { force: true });
		for (const name of created) {
			await deleteDoc(request, DOCTYPE, name).catch(() => {});
		}
	});

	test('uploads and removes a file attachment from the detail page', async ({
		page,
		request,
	}) => {
		await page.goto(`/renew_vault/items/${created[0]}`);
		await page.waitForLoadState('networkidle');

		await expect(page.getByText('No attachments yet.')).toBeVisible();

		await page.locator('input[type="file"]').setInputFiles(filePath);
		await expect(page.getByText(fileName)).toBeVisible();

		const uploaded = await getList<{ name: string; is_private: number }>(
			request,
			'File',
			{
				fields: ['name', 'is_private'],
				filters: { attached_to_doctype: DOCTYPE, attached_to_name: created[0] },
			},
		);
		expect(uploaded).toHaveLength(1);
		expect(uploaded[0].is_private).toBe(1);

		await page.getByRole('button', { name: 'Remove attachment' }).click();
		await expect(page.getByText('No attachments yet.')).toBeVisible();
	});
});

test.describe('Reminder Audit Log', () => {
	const created: { doctype: string; name: string }[] = [];
	const stamp = Date.now();
	const itemTitle = `E2E Audit ${stamp}`;

	test.beforeAll(async ({ request }) => {
		const item = await createDoc<{ name: string }>(request, DOCTYPE, {
			title: itemTitle,
			expiry_date: isoDaysFromNow(7),
			reminder_rules: [{ days_before: 7 }],
		});
		created.push({ doctype: DOCTYPE, name: item.name });
		const log = await createDoc<{ name: string }>(request, 'Reminder Log', {
			tracked_item: item.name,
			rule_days_before: 7,
			sent_on: new Date().toISOString().slice(0, 19).replace('T', ' '),
			recipient: 'Administrator',
			channel: 'Email',
			status: 'Success',
		});
		created.push({ doctype: 'Reminder Log', name: log.name });

		const escalationLog = await createDoc<{ name: string }>(request, 'Reminder Log', {
			tracked_item: item.name,
			sent_on: new Date(Date.now() - 60000).toISOString().slice(0, 19).replace('T', ' '),
			recipient: 'Administrator',
			channel: 'Email',
			status: 'Failed',
			error: 'Please setup default outgoing Email Account',
		});
		created.push({ doctype: 'Reminder Log', name: escalationLog.name });
	});

	test.afterAll(async ({ request }) => {
		for (const { doctype, name } of [...created].reverse()) {
			await deleteDoc(request, doctype, name).catch(() => {});
		}
	});

	test('shows reminder log entries on the item detail page', async ({ page }) => {
		const item = created.find((c) => c.doctype === DOCTYPE)!;
		await page.goto(`/renew_vault/items/${item.name}`);
		await page.waitForLoadState('networkidle');

		await expect(
			page.getByRole('heading', { name: 'Audit', exact: true }),
		).toBeVisible();
		await expect(page.getByText('Email to Administrator').first()).toBeVisible();
		await expect(page.getByText('Success', { exact: true })).toBeVisible();
		await expect(page.getByText('Escalation')).toBeVisible();
		await expect(page.getByText('Failed', { exact: true })).toBeVisible();
	});
});
