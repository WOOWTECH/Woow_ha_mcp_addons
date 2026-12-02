// This is the only product/form and policy wire-format compatibility boundary.
export const products = {
  odoo: { name: 'Odoo', fields: [['url', '後端 URL', 'url'], ['database', '資料庫', 'name'], ['username', '使用者名稱', 'name'], ['password', '密碼或 API Key', 'secret']] },
  'odoo-manage': { name: 'Odoo Manage', fields: [['url', '後端 URL', 'url'], ['database', '資料庫', 'name'], ['username', '使用者名稱', 'name'], ['api_key', 'API 金鑰', 'secret'], ['mode', '存取模式', 'mode']] },
  n8n: { name: 'n8n', fields: [['url', 'n8n 伺服器 URL', 'url'], ['key', 'API 金鑰', 'secret'], ['mcp_access_token', 'MCP Access Token（選填；n8n 設定 → Instance-level MCP）', 'optional-secret']] },
  hermes: { name: 'Hermes', fields: [['gateway_url', 'Gateway URL', 'url'], ['gateway_api_key', 'Gateway API 金鑰', 'secret'], ['dashboard_url', 'Dashboard URL（選填）', 'optional-url'], ['dashboard_username', 'Dashboard 使用者（選填）', 'optional-name'], ['dashboard_password', 'Dashboard 密碼（選填）', 'optional-secret']] },
  opendesign: { name: 'OpenDesign', fields: [['url', 'OpenDesign URL', 'url']] },
  emqx: { name: 'EMQX', fields: [['url', 'Broker 基底 URL', 'url'], ['api_key', 'API 金鑰', 'secret'], ['api_secret', 'API Secret', 'secret']] },
  litellm: { name: 'LiteLLM', fields: [['url', 'Proxy 基底 URL', 'url'], ['master_key', 'LiteLLM 金鑰', 'secret']] },
  nextcloud: { name: 'Nextcloud', fields: [['url', 'Nextcloud 根網址', 'url'], ['username', '使用者名稱', 'name'], ['app_password', 'App 密碼（非登入密碼）', 'secret']] },
  headscale: { name: 'Headscale', fields: [['url', 'Headscale API 網址', 'url'], ['api_key', 'Headscale API 金鑰', 'secret']] },
};

// Help under the backend form, per product: what to paste in the credential fields (the PaaS admin UI says the same in its connection page).
export const connectionHelp = {
  odoo: 'Odoo API Key（Settings → Account Security → New API Key）可直接填在「密碼或 API Key」欄。後端用 XML-RPC 連線，開了兩步驟驗證（2FA）的帳號必須用 API Key；未開 2FA 的帳號也可改填登入密碼。',
  emqx: '填 EMQX Dashboard API 的根網址（例：https://broker.example.com）；貼上帶 /api/v5 的網址也可以，存檔時會自動去掉。請使用最終網址，連線不會跟隨轉址。API 金鑰與 Secret 用專用的 EMQX API key，工具會以它的權限執行。',
  litellm: 'MCP 預設全開（含寫入與刪除工具），AI 實際能做什麼由這把金鑰的權限決定：要讓 AI 發 key、改模型就用有寫入權限的 key；只想讓它查資料，就用 proxy_admin_viewer（唯讀管理員）使用者的 key，或到「工具權限」頁關掉寫入工具。不建議直接貼 master key。',
  nextcloud: '建議為 AI 助理建一個專用帳號（例如 assistant），只把需要的資料夾與行事曆分享給它：app password 能存取該帳號看得到的一切，無法只限定某些資料夾。App 密碼的取得方式：以該帳號登入 Nextcloud → 右上角頭像 →「個人設定」→「安全性」→「裝置與工作階段」，輸入名稱（例如 MCP）後按「建立新應用程式密碼」，複製只顯示一次的密碼貼到這裡。不要填登入密碼；啟用兩步驟驗證的帳號也可用 app password，日後可在同一處撤銷。',
  headscale: '填 Headscale 控制伺服器的管理 API 網址（根網址或 /api/v1），並使用專門建立的 API 金鑰。這個 Add-on 只管理同一個 Headscale 執行個體；工具預設開啟，請在工具權限頁限制不需要的寫入操作。它不會替使用者安裝或登入 Tailscale 客戶端。',
};
// HM-26 (plan 9 Headscale row; DQ-26, the plan's recommendation): once the panel serves profiles (the product switched on),
// each profile manages its own Headscale server, or the same one with a policy of its own, and an API key administers the
// whole server. Profiles on one server are kept apart by their tool policies alone, whatever keys they use, and only a
// policy without headscale_api_keys create, expire and delete keeps a profile restricted (HM-26 security review M-1).
// Without profiles the help is connectionHelp's, word for word.
const scopedConnectionHelp = {
  headscale: '填這個帳號要管理的 Headscale 控制伺服器的管理 API 網址（根網址或 /api/v1），並使用專門建立的 API 金鑰。API 金鑰是整台 Headscale 的管理權限，Headscale 沒有金鑰層級的權限：同一台 Headscale 上的帳號，不論是否共用金鑰，彼此只靠工具權限分權。要讓某個帳號真的受限，請在它的工具權限頁停用 headscale_api_keys 的建立、作廢與刪除：建立會把一把新的整台管理金鑰交給持有權杖的人，在 Add-on 外也能用，「全部撤銷」撤不到；作廢與刪除能停掉其他帳號的金鑰。仍建議每個帳號在 Headscale 各建一把金鑰，不要共用：某個帳號不用了，可以只撤銷它那一把，不會停掉其他帳號。工具預設開啟，請在工具權限頁限制不需要的寫入操作。它不會替使用者安裝或登入 Tailscale 客戶端。',
};
export const connectionHelpFor = (product, scoped = false) =>
  scoped === true && Object.hasOwn(scopedConnectionHelp, product) ? scopedConnectionHelp[product] : connectionHelp[product];

// These children restart after policy changes so public MCP sessions see one consistent tool list.
// Headscale also reads the current saved policy on every child call, including direct child calls.
const policyRestartProducts = ['emqx', 'litellm', 'nextcloud', 'headscale'];
export const policyRestartsChild = product => policyRestartProducts.includes(product);
// HM-11: with profiles (scoped), only the selected profile's child restarts (plan 6; FM-64).
export const policyRestartNotice = (product, scoped = false) => !policyRestartsChild(product) ? ''
  : scoped ? ' 儲存後只會重新啟動這個帳號的 MCP 子行程，這個帳號的現有連線可能中斷；其他帳號不受影響。'
  : ' 儲存後會重新啟動 MCP 子行程，現有連線可能中斷。';

export class UiError extends Error {}
const tokenMaskPattern = /^[A-Za-z0-9_-]{4}\*{20}[A-Za-z0-9_-]{4}$/;
export function maskedCurrentToken(bootstrap) {
  const value = bootstrap?.token_masked;
  if (value === undefined) return null; // Earlier HA servers did not expose a mask.
  return typeof value === 'string' && (value === '' || tokenMaskPattern.test(value)) ? value : null;
}
export function tokenHistory(bootstrap) {
  const entries = bootstrap?.token_history;
  if (entries === undefined) return []; // Earlier HA servers did not expose a history.
  if (!Array.isArray(entries) || entries.length > 5) return null;
  const keys = ['action', 'previous_token_masked', 'rotated_at'];
  if (!entries.every(item => item && typeof item === 'object' && !Array.isArray(item) &&
      Object.keys(item).sort().join() === keys.join() && ['rotate', 'revoke'].includes(item.action) &&
      typeof item.rotated_at === 'string' && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{6})?\+00:00$/.test(item.rotated_at) &&
      typeof item.previous_token_masked === 'string' &&
      (item.previous_token_masked === '' || tokenMaskPattern.test(item.previous_token_masked)))) return null;
  return entries;
}
export const odooSwitchKeys = ['enable_writes', 'allow_direct_writes', 'allow_unknown_methods', 'chatter_direct'];
export function odooSwitches(bootstrap) {
  if (bootstrap?.product !== 'odoo' || !['saved', 'legacy_all_on'].includes(bootstrap.odoo_write_switches_source)) return null;
  const value = bootstrap.odoo_write_switches;
  if (!value || typeof value !== 'object' || Array.isArray(value) ||
      Object.keys(value).sort().join() !== [...odooSwitchKeys].sort().join() ||
      !odooSwitchKeys.every(key => typeof value[key] === 'boolean')) return null;
  return value;
}
export function odooSwitchPayload(bootstrap, values) {
  if (!odooSwitches(bootstrap) || !values || typeof values !== 'object' ||
      Object.keys(values).sort().join() !== [...odooSwitchKeys].sort().join() ||
      !odooSwitchKeys.every(key => typeof values[key] === 'boolean')) throw new UiError('Odoo 子操作開關格式不相容；未送出變更。');
  return { odoo_write_switches: Object.fromEntries(odooSwitchKeys.map(key => [key, values[key]])) };
}
const exactOdooMethod = /^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*\.[A-Za-z][A-Za-z0-9_]*$/;
function validMethods(value) {
  return Array.isArray(value) && value.length <= 128 && new Set(value).size === value.length &&
    value.every(item => typeof item === 'string' && item.length <= 256 && exactOdooMethod.test(item)) &&
    JSON.stringify(value).length <= 16384;
}
export function odooMethods(bootstrap) {
  if (bootstrap?.product !== 'odoo' || !['saved','legacy_empty'].includes(bootstrap.odoo_allowed_methods_source) ||
      !validMethods(bootstrap.odoo_allowed_methods)) return null;
  return bootstrap.odoo_allowed_methods;
}
export function odooMethodsPayload(bootstrap, text) {
  if (!odooMethods(bootstrap) || typeof text !== 'string') throw new UiError('此伺服器尚未提供精確方法允許清單。');
  const methods = text.trim() === '' ? [] : text.split(/\r?\n/).map(line => line.trim()).filter(Boolean);
  if (!validMethods(methods)) throw new UiError('請每行填寫一個不重複的 model.method；最多 128 項，不接受萬用字元或私有方法。');
  return {odoo_allowed_methods:methods};
}
export function mountPath(value) {
  if (typeof value !== 'string' || value.length > 512 || (value !== '' && !/^(\/[A-Za-z0-9_-]+)+$/.test(value))) {
    throw new UiError('管理介面掛載路徑無效。請從原服務入口重新開啟。');
  }
  return value;
}
export function explicitUrl(value, endpoint = false) {
  if (typeof value !== 'string' || value.length > 2048 || /[\s\\\x00-\x20\x7f]/.test(value)) throw new UiError('請填寫不含憑證、空白或查詢參數的 HTTP(S) URL。');
  let u;
  try { u = new URL(value); } catch { throw new UiError('請填寫完整 HTTP(S) URL。'); }
  if (!['http:', 'https:'].includes(u.protocol) || !u.hostname || u.username || u.password || u.search || u.hash || value.includes('?') || value.includes('#')) throw new UiError('URL 不可包含憑證、查詢參數或片段。');
  const clean = value.replace(/\/+$/, '');
  if (endpoint && !clean.endsWith('/mcp')) throw new UiError('MCP 端點必須以 /mcp 結尾。');
  return clean;
}
// The EMQX child appends /api/v5 itself: a pasted ".../api/v5" root is saved without it (the PaaS server accepts both too). `url` came out of explicitUrl().
export function emqxBaseUrl(url) {
  const base = new URL(url).pathname.endsWith('/api/v5') ? url.slice(0, url.length - '/api/v5'.length) : url;
  if (new URL(base).pathname.includes('/api/v5')) throw new UiError('Broker URL 的路徑含有 /api/v5 以外的部分，請只填 Broker 的基底 URL。');
  return base;
}
export function headscaleBaseUrl(url) {
  const path = new URL(url).pathname;
  if (path === '/' || path === '') return url;
  if (path === '/api/v1') return url.slice(0, -'/api/v1'.length);
  throw new UiError('Headscale URL 請填控制伺服器根網址或 /api/v1。');
}
function productBaseUrl(product, value) {
  const url = explicitUrl(value);
  return product === 'emqx' ? emqxBaseUrl(url) : product === 'headscale' ? headscaleBaseUrl(url) : url;
}
export function backendPayload(product, action, values) {
  if (action === 'preserve') return null; // No API request: old API cannot preserve individual secrets.
  if (action === 'clear') return product === 'n8n' ? { url: null, key: null } : { connection: null };
  if (action !== 'replace' || !Object.hasOwn(products, product)) throw new UiError('不支援的連線設定。');
  const connection = {};
  for (const [key, label, type] of products[product].fields) {
    const value = values[key] ?? '';
    if (type === 'mode') {
      if (!['read', 'module'].includes(value)) throw new UiError('存取模式需為 read 或 module。');
      connection[key] = value; continue;
    }
    if (type.startsWith('optional') && value === '') { connection[key] = null; continue; }
    if (!value) throw new UiError(`請填寫${label}。`);
    if (type.includes('url')) connection[key] = productBaseUrl(product, value);
    else if (type.includes('secret')) {
      if (!/^[\x20-\x7e]{1,8192}$/.test(value)) throw new UiError(`${label}需為 1–8192 個可列印 ASCII 字元。`);
      if (product === 'headscale' && key === 'api_key' && /\s/.test(value)) throw new UiError('Headscale API 金鑰不可包含空白。');
      connection[key] = value; // Never trim credential bytes.
    } else {
      if (!/^[A-Za-z0-9_@. -]{1,256}$/.test(value)) throw new UiError(`${label}格式不符（限英數及 _ @ . 空白 -）。`);
      connection[key] = value;
    }
  }
  if (product === 'hermes') {
    const dashboard = ['dashboard_url', 'dashboard_username', 'dashboard_password'].map(k => connection[k]);
    if (dashboard.some(v => v !== null) && dashboard.some(v => v === null)) throw new UiError('Dashboard URL、使用者與密碼需整組提供，或全部留空。');
  }
  // The Nextcloud child strips both and refuses an empty result: never save blank or padded values.
  if (product === 'nextcloud') {
    // An internationalized host is sent by the browser/httpx as xn--; the backend policy compares hosts exactly, so
    // only the ASCII form can work: show it instead of a generic refusal from the server.
    const authority = connection.url.split('://')[1].split('/')[0];
    const parsed = new URL(connection.url);
    // Compare the host as typed with the browser's (xn--) hostname; only a non-ASCII host differs this way.
    if (/[^\x00-\x7f]/.test(authority) && parsed.hostname !== authority.replace(/:\d+$/, '').toLowerCase()) {
      throw new UiError(`主機名稱含非 ASCII 字元，請改填 xn-- 形式：${connection.url.replace(authority, parsed.host)}`);
    }
  }
  if (product === 'nextcloud' && ['username', 'app_password'].some(k => connection[k].trim() === '' || connection[k] !== connection[k].trim())) throw new UiError('使用者名稱與 App 密碼不可空白，前後也不可有空白。');
  return product === 'n8n' ? connection : { connection };
}

export function backendEdit(bootstrap) {
  const value = bootstrap?.backend_edit;
  if (!Object.hasOwn(products, bootstrap?.product ?? '') || value?.contract !== 'woow-connection-patch-v1' ||
      !value.values || !value.secret_set || typeof value.values !== 'object' || typeof value.secret_set !== 'object' ||
      Array.isArray(value.values) || Array.isArray(value.secret_set)) return null;
  const fields = products[bootstrap.product].fields;
  const publicNames = fields.filter(([, , type]) => !type.includes('secret')).map(([name]) => name).sort();
  const secretNames = fields.filter(([, , type]) => type.includes('secret')).map(([name]) => name).sort();
  if (Object.keys(value.values).sort().join() !== publicNames.join() || Object.keys(value.secret_set).sort().join() !== secretNames.join() ||
      !Object.values(value.values).every(v => v === null || typeof v === 'string') ||
      !Object.values(value.secret_set).every(v => typeof v === 'boolean')) return null;
  if (value.withheld_fields !== undefined && (!Array.isArray(value.withheld_fields) ||
      new Set(value.withheld_fields).size !== value.withheld_fields.length ||
      !value.withheld_fields.every(name => publicNames.includes(name) && value.values[name] === null))) return null;
  return value;
}

// HM-12 (DQ-40 ⑨ (a); contract 4.1 CREDENTIAL_REPLACEMENT_REQUIRED_FOR_NEW_ORIGIN, section 9 #115 and HM-12's panel rows): the secrets
// each backend URL takes to its server, in this form's (the admin API's) names: the add-on's identity_fields.URL_SECRETS
// as backend_edit.url_secrets names them. Hermes' gateway and dashboard are two servers with a secret each; n8n's API
// key and MCP access token both go to its one server; OpenDesign sends none. tests/test_identity_fields.py fails when
// this table and the add-on's differ.
export const urlSecrets = {
  odoo: { url: ['password'] },
  'odoo-manage': { url: ['api_key'] },
  n8n: { url: ['key', 'mcp_access_token'] },
  hermes: { gateway_url: ['gateway_api_key'], dashboard_url: ['dashboard_password'] },
  opendesign: { url: [] },
  emqx: { url: ['api_key', 'api_secret'] },
  litellm: { url: ['master_key'] },
  nextcloud: { url: ['app_password'] },
  headscale: { url: ['api_key'] },
};
// HM-12 (DQ-05; contract 3.1, section 9 #113 and HM-12's panel rows): the products whose MCP token is bound to the backend identity once
// switched on (the add-on's products.IDENTITY_BOUND; tests/test_identity_fields.py fails when they differ). HM-22: Nextcloud too.
// Hermes is not in it: it keeps its token on a backend identity change, matching PaaS (HM-24, 2026-11-20).
export const identityBound = ['odoo', 'nextcloud'];
// HM-22 review MF-1 (HM-24's shape): the fields whose change is a new backend identity (the add-on's identity_fields.rotating_fields),
// as the panel names them for each product of identityBound (api.js: a backend save held for its profile's restore review says
// why; Odoo's words are HM-13c's). tests/profiles.test.mjs fails when a product of identityBound has none.
export const identityChange = {
  odoo: 'Odoo 的網址、資料庫或使用者',
  nextcloud: 'Nextcloud 的網址或使用者',
};
// Where a backend URL's requests go, as the add-on compares it (backend_edit.origin, which reads a URL as Python's
// urlsplit does): [scheme, host, port], the scheme and the host in lower case (an IPv6 literal without its brackets, a
// zone as written) and the port, the scheme's own (80, 443) when none is written. Nothing else is normalized: spellings
// of one host a browser would make equal (a trailing dot, an IPv4 address in another notation, a non-ASCII host and its
// xn-- form) stay different, as on the add-on (the safe direction). null: not such a URL, or a port the add-on refuses.
// tests/test_identity_fields.py compares it with the add-on's for each case it lists.
export function urlOrigin(value) {
  const found = typeof value === 'string' ? /^([A-Za-z][A-Za-z0-9+.-]*):\/\/([^/?#]*)/.exec(value) : null;
  if (!found || found[2].includes('[') !== found[2].includes(']')) return null;
  const scheme = found[1].toLowerCase(), info = found[2].slice(found[2].lastIndexOf('@') + 1);
  let host = info, port = '';
  if (info.includes('[')) {
    const bracketed = info.slice(info.indexOf('[') + 1), close = bracketed.indexOf(']');
    host = close < 0 ? bracketed : bracketed.slice(0, close);
    const rest = close < 0 ? '' : bracketed.slice(close + 1);
    port = rest.includes(':') ? rest.slice(rest.indexOf(':') + 1) : '';
  } else if (info.includes(':')) [host, port] = [info.slice(0, info.indexOf(':')), info.slice(info.indexOf(':') + 1)];
  if (!host) return null;
  const zone = host.indexOf('%');
  host = zone < 0 ? host.toLowerCase() : host.slice(0, zone).toLowerCase() + host.slice(zone);
  if (port === '') return [scheme, host, { http: 80, https: 443 }[scheme] ?? null];
  return /^[0-9]+$/.test(port) && Number(port) <= 65535 ? [scheme, host, Number(port)] : null;
}
const sameOrigin = (a, b) => a !== null && b !== null && a.every((part, index) => part === b[index]);
// HM-12 (DQ-40 ⑨ (a)): the stored secrets a partial edit of a switched-on product must bring again: for each URL set to
// a value on another origin than the stored one, the secrets that URL takes to its server and that are stored now. A
// URL the add-on withholds (its stored value unknown here) counts as moved (the safe direction); a URL kept, cleared,
// set for the first time or not yet a valid URL needs nothing, and so does another path on the same origin (DQ-40 ⑨'s
// scope: a known limit, threat model section 3).
export function newOriginSecrets(bootstrap, selections, values) {
  const current = backendEdit(bootstrap);
  if (!current) return [];
  const needed = [];
  for (const [url, carried] of Object.entries(urlSecrets[bootstrap.product] ?? {})) {
    const withheld = current.withheld_fields?.includes(url) === true;
    if (selections[url] !== 'set' || current.values[url] === null && !withheld) continue;
    let next;
    try { next = urlOrigin(explicitUrl(values[url])); } catch { continue; }
    if (next === null || !withheld && sameOrigin(urlOrigin(current.values[url]), next)) continue;
    needed.push(...carried.filter(secret => current.secret_set[secret] === true));
  }
  return needed;
}

// switchedOn (HM-12): the product is switched on, so a URL moved to another origin takes none of its stored secrets
// (newOriginSecrets; the add-on refuses it with 422). Switched off, as before: the administrator may reuse them.
export function backendPatchPayload(bootstrap, selections, values, switchedOn = false) {
  if (!bootstrap.connection_configured || !backendEdit(bootstrap)) throw new UiError('此伺服器尚未提供個別欄位修改。');
  const changes = {};
  for (const [key, label, type] of products[bootstrap.product].fields) {
    const action = selections[key];
    if (action === 'keep') continue;
    if (action === 'clear' && type.startsWith('optional')) { changes[key] = null; continue; }
    if (action !== 'set' || typeof values[key] !== 'string' || values[key] === '') throw new UiError(`請提供${label}的新值。`);
    const value = values[key];
    if (type.includes('url')) changes[key] = productBaseUrl(bootstrap.product, value);
    else if (type.includes('secret')) {
      if (!/^[\x20-\x7e]{1,8192}$/.test(value)) throw new UiError(`${label}格式不符。`);
      if (bootstrap.product === 'headscale' && key === 'api_key' && /\s/.test(value)) throw new UiError('Headscale API 金鑰不可包含空白。');
      changes[key] = value;
    } else if (type === 'mode') {
      if (!['read', 'module'].includes(value)) throw new UiError('存取模式格式不符。');
      changes[key] = value;
    } else {
      if (!/^[A-Za-z0-9_@. -]{1,256}$/.test(value)) throw new UiError(`${label}格式不符。`);
      changes[key] = value;
    }
  }
  if (switchedOn) {
    for (const secret of newOriginSecrets(bootstrap, selections, values)) {
      if (selections[secret] !== 'keep') continue;
      const [, label, type] = products[bootstrap.product].fields.find(([key]) => key === secret);
      throw new UiError(`網址改到另一台伺服器時不會沿用已儲存的憑證：請重新輸入${label}${type.startsWith('optional') ? '或明確清除' : ''}。`);
    }
  }
  return Object.keys(changes).length ? {changes} : null;
}

export function n8nSession(bootstrap) {
  const value = bootstrap?.n8n_session;
  if (bootstrap?.product !== 'n8n' || !['legacy_default', 'saved'].includes(bootstrap.n8n_session_source) ||
      !value || Object.keys(value).sort().join() !== 'max_sessions,timeout_seconds' ||
      !Number.isInteger(value.timeout_seconds) || value.timeout_seconds < 60 || value.timeout_seconds > 86400 ||
      !Number.isInteger(value.max_sessions) || value.max_sessions < 1 || value.max_sessions > 100) return null;
  return value;
}

export function n8nSessionPayload(bootstrap, values) {
  if (!n8nSession(bootstrap)) throw new UiError('此伺服器尚未提供 n8n 連線設定。');
  const parsed = {};
  for (const key of ['timeout_seconds', 'max_sessions']) {
    if (typeof values[key] !== 'string' || !/^[0-9]+$/.test(values[key])) throw new UiError('請填寫有效的整數設定。');
    parsed[key] = Number(values[key]);
  }
  if (!n8nSession({...bootstrap, n8n_session: parsed})) throw new UiError('逾時需為 60–86400 秒，連線上限需為 1–100。');
  return {n8n_session: parsed};
}

// Exact production v3 contract. Unknown/legacy contracts cannot save policy:
// global false alone would leave hidden exact grants active on a v3 server.
export function granularPolicy(b) {
  if (b.policy_contract !== 'woow-v3-exact-grants' || !Array.isArray(b.enabled_write_tools) || !Array.isArray(b.disabled) || typeof b.writes_enabled !== 'boolean' || !b.tools || typeof b.tools !== 'object') return false;
  const available = [];
  for (const [name, t] of Object.entries(b.tools)) {
    if (!t || typeof t.write !== 'boolean' || typeof t.legacy_write !== 'boolean' || !Array.isArray(t.write_grants) || !t.inputSchema || typeof t.inputSchema !== 'object' || !(t.operation_parameter === null || typeof t.operation_parameter === 'string')) return false;
    if (t.write_grants.some(g => typeof g !== 'string' || !(t.write && g === name || t.operation_parameter && g.startsWith(`${name}:`) && g.length > name.length + 1))) return false;
    if (new Set(t.write_grants).size !== t.write_grants.length || (t.write && !t.write_grants.includes(name))) return false;
    available.push(...t.write_grants);
  }
  return b.enabled_write_tools.every(g => typeof g === 'string' && available.includes(g)) && new Set(b.enabled_write_tools).size === b.enabled_write_tools.length;
}
export function toolRows(bootstrap) {
  return Object.entries(bootstrap.tools ?? {}).map(([name, tool]) => ({
    name, write: tool.write === true, legacy: tool.legacy_write === true, classified: typeof tool.write === 'boolean',
    operations: Array.isArray(tool.write_grants) ? tool.write_grants.filter(g => typeof g === 'string' && g.startsWith(`${name}:`)).map(g => g.slice(name.length + 1)) : [],
    auditedOperations: Array.isArray(tool.operations) ? tool.operations : [],
  }));
}
export function operationPolicy(b) {
  if (!granularPolicy(b) || !b.denied_operations || typeof b.denied_operations !== 'object' || Array.isArray(b.denied_operations)) return false;
  if (!Object.entries(b.denied_operations).every(([name, ops]) => /^[A-Za-z0-9_]{1,128}$/.test(name) && Array.isArray(ops) && ops.length > 0 &&
    ops.every(op => typeof op === 'string' && /^[A-Za-z0-9_.-]{1,128}$/.test(op)) && new Set(ops).size === ops.length)) return false;
  return Object.values(b.tools).every(t => Array.isArray(t.operations) &&
    t.operations.every(op => op && typeof op.name === 'string' && typeof op.write === 'boolean') &&
    new Set(t.operations.map(op => op.name)).size === t.operations.length &&
    (!t.operations.length || typeof t.operation_parameter === 'string') &&
    (t.default_operation === null || t.operations.some(op => op.name === t.default_operation)));
}
export function staleOperationDenies(b) {
  return Object.entries(b.denied_operations ?? {}).flatMap(([tool, operations]) =>
    operations.filter(op => !(Object.hasOwn(b.tools, tool) && b.tools[tool].operations?.some(item => item.name === op)))
      .map(operation => ({ tool, operation })));
}
// HM-11 (FM-64): the profile the policy was read for is part of it (a single-profile server has none).
export function policyFingerprint(b) {
  return JSON.stringify([b.product, b.policy_contract, b.tools, b.disabled, b.writes_enabled, b.enabled_write_tools, b.denied_operations, b.profile?.id ?? null]);
}
export function savedGrant(b, row, operation) {
  return b.enabled_write_tools.includes(operation === null ? row.name : `${row.name}:${operation}`) || operation === null && row.legacy && b.writes_enabled;
}
export function effectiveGrant(b, row, operation) {
  return !b.disabled.includes(row.name) && !b.denied_operations?.[row.name]?.includes(operation) && savedGrant(b, row, operation);
}
export function policySummary(b) {
  const rows = toolRows(b);
  const grants = rows.flatMap(row => (row.write ? [null] : []).concat(row.operations)
    .map(operation => effectiveGrant(b, row, operation)));
  const denies = Object.values(b.denied_operations ?? {}).reduce((sum, ops) => sum + ops.length, 0);
  return `目前已儲存政策：停用 ${b.disabled?.length ?? 0} 個工具，允許 ${grants.filter(Boolean).length} / ${grants.length} 項寫入授權。${Object.hasOwn(b, 'denied_operations') ? `已禁止 ${denies} 項操作。` : ''}`;
}
export function catalogSummary(catalog) {
  if (!catalog) return '尚未取得工具能力快照。';
  const tools = `目錄 ${catalog.catalog_count} · 政策允許 ${catalog.policy_enabled_count} · 子行程有效 ${catalog.effective_count ?? '未知'}`;
  if (!Object.hasOwn(catalog, 'operation_count')) return tools;
  return `${tools}；操作目錄 ${catalog.operation_count ?? '未知'} · 已儲存政策允許 ${catalog.policy_enabled_operation_count ?? '未知'} · 子行程有效 ${catalog.effective_operation_count ?? '未知'}`;
}
export function operationSummary(operation) {
  const policy = operation.policy_enabled === true ? '已儲存政策允許' : operation.policy_enabled === false ? '已儲存政策禁止' : '已儲存政策未知';
  const effective = operation.effective === true ? '子行程有效' : operation.effective === false ? '子行程未生效' : '子行程有效狀態未知';
  return `${operation.name} · ${operation.write ? '寫入' : '讀取'} · ${policy} · ${effective}`;
}
export function conditionalWriteSummary(rule) {
  const policy = rule.policy_enabled === true ? '允許' : rule.policy_enabled === false ? '禁止' : '未知';
  return `${rule.parameter} 正規化後為 true 時，表示要將工作流程開放給 MCP 存取；需要 ${rule.requires_tool}；相依權限：已儲存政策${policy}。`;
}
export function environmentLabels(snapshot) {
  return {
    deployment: ({ 'ha-addon': 'HA 管理介面', builtin: '內建 MCP 管理', paas: 'PaaS 管理介面' })[snapshot?.deployment?.kind] ?? 'MCP 管理介面',
    authority: ({ 'ha-admin': 'HA 管理員授權', 'ha-ingress': 'Ingress 存取授權', 'paas-password': 'PaaS 管理授權' })[snapshot?.admin?.authority] ?? '伺服器端管理授權',
  };
}
export function policyPayload(bootstrap, disabled, grants, denies) {
  if (!granularPolicy(bootstrap)) throw new UiError('工具授權版本不相容。請重新整理，未送出變更。');
  const rows = toolRows(bootstrap);
  if (disabled.some(name => !rows.some(row => row.name === name))) throw new UiError('工具清單已變更，請重新整理。');
  const enabled = new Set();
  for (const { tool, operation } of grants) {
    const row = rows.find(r => r.name === tool);
    const grant = operation === null ? tool : `${tool}:${operation}`;
    if (!row?.classified || disabled.includes(tool) || !bootstrap.tools[tool].write_grants.includes(grant)) throw new UiError('寫入授權與工具定義不符。');
    enabled.add(grant);
  }
  const result = { writes_enabled: false, disabled, enabled_write_tools: [...enabled] };
  if (Object.hasOwn(bootstrap, 'denied_operations')) {
    if (!operationPolicy(bootstrap)) throw new UiError('操作限制版本不相容。請重新整理，未送出變更。');
    // No new controls supplied: preserve all saved restrictions. An explicit
    // selection replaces only audited entries; stale entries survive UI edits.
    if (denies === undefined) result.denied_operations = structuredClone(bootstrap.denied_operations);
    else {
      const entries = new Map();
      for (const {tool, operation} of denies) {
        if (!Object.hasOwn(bootstrap.tools, tool) || !bootstrap.tools[tool].operations.some(op => op.name === operation)) throw new UiError('操作限制與工具定義不符。');
      }
      for (const {tool, operation} of [...staleOperationDenies(bootstrap), ...denies]) {
        if (!entries.has(tool)) entries.set(tool, new Set());
        entries.get(tool).add(operation);
      }
      result.denied_operations = Object.fromEntries([...entries].map(([tool, ops]) => [tool, [...ops]]));
    }
  } else if (denies?.length) throw new UiError('伺服器不支援操作限制。');
  return result;
}
// HM-11 (DQ-31): name is the server name to add; an additional profile's carries its id (profiles.clientName).
export function clientExample(endpoint, token = null, name = 'woow') {
  if (!/^woow(?:-[a-z0-9-]{1,32}-[0-9a-f]{8})?$/.test(name)) throw new UiError('用戶端名稱格式不符。');
  return JSON.stringify({ mcpServers: { [name]: { type: 'http', url: endpoint ? explicitUrl(endpoint, true) : 'https://YOUR-MCP-HOST:PORT/mcp', headers: { Authorization: `Bearer ${token ?? '<YOUR_ADDON_TOKEN>'}` } } } }, null, 2);
}
// 0.1.12: Claude.ai custom connectors cannot send an Authorization header. The gateway also accepts the add-on token
// as a path segment: <the saved /mcp endpoint without its final /mcp>/private_<token>/mcp. Built only from the
// explicitly saved endpoint (never this page's origin) and only from a freshly revealed token.
export function claudeConnectorUrl(endpoint, token) {
  if (typeof token !== 'string' || !/^[A-Za-z0-9_-]{43}$/.test(token)) throw new UiError('權杖格式不符，未產生連線網址。');
  if (!endpoint) throw new UiError('尚未設定 MCP 用戶端端點，無法產生 Claude.ai 連線網址。');
  const clean = explicitUrl(endpoint, true);
  return `${clean.slice(0, -'/mcp'.length)}/private_${token}/mcp`;
}

// Owner decision 2026-10-27: the one-time all-on migration of a legacy installation reports itself here
// (bootstrap.owner_defaults). Names and times only; a malformed notice is refused rather than half shown.
const NOTICE_TIME = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{6})?\+00:00$/;
const noticeNames = value => Array.isArray(value) && value.length <= 512
  && value.every(item => typeof item === 'string' && item.length > 0 && item.length <= 300);
const noticeSwitch = value => Array.isArray(value) && value.length === 2 && value.every(item => typeof item === 'boolean');
export function ownerDefaultsView(value) {
  if (value === undefined || value === null) return null;
  const invalid = () => { throw new UiError('升級通知格式不相容。請重新整理；未送出任何變更。'); };
  const time = (item, required = false) => (item === null && !required) || (typeof item === 'string' && NOTICE_TIME.test(item));
  if (typeof value !== 'object' || Array.isArray(value) || value.applied !== 'migrated' || !time(value.at, true)
      || ![1, 2, 3].includes(value.from_schema) || !time(value.restored_at) || !time(value.acknowledged_at)
      || typeof value.notice !== 'boolean' || !['available', 'missing', 'invalid'].includes(value.recovery)) invalid();
  if (value.upgrade !== null && (typeof value.upgrade !== 'object' || typeof value.upgrade.changed !== 'boolean'
      || !noticeSwitch(value.upgrade.writes_enabled)
      || ['enabled_tools', 'granted_writes', 'cleared_operation_denies', 'new_tools', 'new_write_operations']
        .some(key => !noticeNames(value.upgrade[key])))) invalid();
  if (value.restore !== null && (typeof value.restore !== 'object' || typeof value.restore.available !== 'boolean'
      || typeof value.restore.policy_changed !== 'boolean' || !noticeSwitch(value.restore.writes_enabled)
      || ['disabled_added', 'write_grants_removed', 'operation_denies_added', 'kept_new_tools']
        .some(key => !noticeNames(value.restore[key])))) invalid();
  if (value.recovery === 'available' && (value.upgrade === null || value.restore === null)) invalid();
  return value;
}
// The server's UTC timestamp as written, without depending on the browser's time zone.
export function noticeTime(value) {
  return typeof value === 'string' && NOTICE_TIME.test(value) ? `${value.slice(0, 10)} ${value.slice(11, 16)}（UTC）` : '時間不明';
}
