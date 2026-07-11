import { APIRequestContext } from '@playwright/test';
import { createDoc, deleteDoc } from './frappe';

export interface TestUser {
	name: string;
	email: string;
	password: string;
}

/**
 * Create a disposable User with the given role, authenticated via the
 * Administrator session already on `request` (set up by auth.setup.ts).
 * Returns credentials for a fresh login as this user in a separate browser
 * context.
 */
export async function createTestUser(
	request: APIRequestContext,
	role: string,
): Promise<TestUser> {
	const suffix = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
	const email = `e2e-${role.toLowerCase().replace(/\s+/g, '-')}-${suffix}@example.com`;
	const password = `Rv-Test-${suffix}!`;

	const user = await createDoc<{ name: string }>(request, 'User', {
		email,
		first_name: 'E2E Test User',
		send_welcome_email: 0,
		new_password: password,
		roles: [{ role }],
	});

	return { name: user.name, email, password };
}

export async function deleteTestUser(
	request: APIRequestContext,
	user: TestUser,
): Promise<void> {
	await deleteDoc(request, 'User', user.name).catch(() => {});
}
