// Real UI in Chromium with the owned LOCAL MOCK transport. Persistence and actual
// revoke/reissue routes are covered by tests/test_token_history_profiles.py.
import {test, expect} from '../owned-fixture.mjs';

const prefix = '/api/hassio_ingress/DUMMY';
const masked = 'Ab12' + '*'.repeat(20) + 'xy_9';
const history = number => [
  {action: 'rotate', rotated_at: `2026-12-01T12:34:${String(number).padStart(2, '0')}.123456+00:00`, previous_token_masked: masked},
  {action: 'revoke', rotated_at: `2026-12-01T12:33:${String(number).padStart(2, '0')}.000000+00:00`, previous_token_masked: ''},
];

test('thirteen Odoo profiles retain exact audit text across selection and revoke/reissue UI', async ({page, request}) => {
  const extra = Array.from({length: 12}, (_, number) => ({
    id: (number + 1).toString(16).padStart(24, '0'), label: `Audit account ${number + 1}`,
    configured: true, tokenMask: masked, tokenHistory: history(number + 1),
  }));
  await request.post('/__fixture/reset', {data: {
    product: 'odoo', parity: true, tokenMask: masked, tokenHistory: history(0), profiles: {extra},
  }});
  await page.goto(`${prefix}/access`);
  const menu = page.getByLabel('帳號', {exact: true});
  await expect(menu.locator('option')).toHaveCount(13);
  const rows = [{id: 'default', label: '預設帳號'}, ...extra];
  for (const [number, row] of rows.entries()) {
    await menu.selectOption(row.id);
    await expect(page.locator('.profile-current')).toContainText(`目前帳號：${row.label}`);
    await expect(page.locator('#app')).not.toHaveAttribute('aria-busy', 'true');
    await expect(page.locator('#token-history li')).toHaveCount(2);
    for (const [position, event] of history(number).entries()) {
      await expect(page.locator('#token-history li').nth(position)).toContainText(event.rotated_at);
    }
    await page.getByRole('button', {name: '撤銷權杖', exact: true}).click();
    await page.getByRole('dialog').getByRole('button', {name: '確認撤銷', exact: true}).click();
    await expect(page.getByText('已撤銷 / 未啟用', {exact: true})).toBeVisible();
    await expect(page.getByRole('button', {name: '顯示權杖', exact: true})).toBeDisabled();
    await page.getByRole('button', {name: '重新產生', exact: true}).click();
    await page.getByRole('dialog').getByRole('button', {name: '確認繼續', exact: true}).click();
    await expect(page.locator('#token-secret')).toBeVisible();
    await page.getByRole('button', {name: '立即隱藏', exact: true}).click();
    for (const [position, event] of history(number).entries()) {
      await expect(page.locator('#token-history li').nth(position)).toContainText(event.rotated_at);
    }
    await expect(page.getByText('權杖歷史格式不相容；請重新整理或更新附加元件。')).toHaveCount(0);
  }
  const calls = (await (await request.get('/__fixture/calls')).json())
    .filter(call => ['token/revoke', 'token/rotate'].includes(call.operation));
  expect(calls.map(call => [call.operation, call.profileHeader])).toEqual(
    rows.flatMap(row => [['token/revoke', row.id], ['token/rotate', row.id]]));
  expect(calls.every(call => call.validCsrf && call.ifMatch && call.operationId)).toBe(true);
  expect(await page.evaluate(() => localStorage.length + sessionStorage.length)).toBe(0);
});
