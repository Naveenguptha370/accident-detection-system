import { expect, test } from '@playwright/test';

test('end-to-end operator login and incident dashboard check', async ({ page }) => {
  await page.goto('http://localhost:5173/login');
  await page.getByRole('button', { name: /sign in/i }).click();
  await expect(page).toHaveURL(/dashboard/);
  await expect(page.getByText(/Command Center Overview/i)).toBeVisible();
});
