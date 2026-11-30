import { expect, test } from '@playwright/test';

test('home page of the environment opens and shows the version', async ({ page, baseURL }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Welcome' })).toBeVisible();
  await expect(page.locator('#app-version')).toContainText(/\d+\.\d+\.\d+/);

  // stage has the yellow STAGE banner, prod the red PROD banner
  if (baseURL?.includes('stage.')) {
    await expect(page.locator('#env-banner')).toHaveText(/^STAGE/);
  }
});

test('veterinarians page lists vets', async ({ page }) => {
  await page.goto('/vets.html');
  await expect(page.getByRole('heading', { name: 'Veterinarians' })).toBeVisible();
  await expect(page.locator('#vets tbody tr')).not.toHaveCount(0);
});
