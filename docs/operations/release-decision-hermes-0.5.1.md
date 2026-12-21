# Hermes 0.5.1（Dashboard v0.23.6 HTTPS 修正）發佈紀錄（草稿：映像尚未建置）

狀態：**2026-12-22 草稿。沒有建置、沒有推 GHCR、沒有 HAOS 驗收、沒有負責人批准；下面每個「待補」都要等實際執行後填。**
這是 `woow_mcp_hermes` 一個產品的修補版：版號 0.5.0 → 0.5.1，其他產品的版號不動（Odoo 0.5.3、n8n／Headscale 0.5.0、EMQX／LiteLLM／Nextcloud 0.5.1；
共用預設版號 `VERSION` 0.4.15 只剩 OpenDesign 的來源在用）。

## 為什麼發這一版

Hermes Agent v0.23.6 的 Dashboard 經 HTTPS 時，只認依請求命名的 session cookie（網站根目錄 `__Host-hermes_session_at`，代理子路徑後面
`__Secure-hermes_session_at`）；0.5.0 的 MCP 子程式從登入回應抓出值、再送回裸的 `hermes_session_at`，所以登入成功（200）之後每個 Dashboard
工具都回 401（「credentials rejected」）。PaaS 正式站的會員服務 2026-12-21 實際出現這個 401，上游 woow-mcp-server PR #165（合併 `f8ef747a`）
修好、正式站服務換映像後 401 歸零；HA 的移植是 PR #146（`fix/hermes-dashboard-cookie-scope`）。

商店只出貨正式 Release（`ref_policy: release`）：#146 沒升版號，合併到 `claude-delivery` 不會發 Release，商店與 GHCR 都還是 0.5.0
（GHCR `amd64-mcp-hermes:0.5.0` 的來源 `22705ce`，`server.py` 是舊的 `e21dbca5`）。所以要另發 0.5.1，商店的新裝與更新才拿得到修補。

負責人核准：**待補**（核准的訊息、時間；這是新的公開發佈，推 GHCR 與上架商店要負責人本人同意）。

## 範圍

- **只有 Hermes**（`woow_mcp_hermes`）：`addons/hermes/`、`apps/hermes/Dockerfile` 的版號 0.5.1；版號資料 7 處見下表。
- 一起出去的共用變更（每個產品的映像都整包複製 `packages/mcp-admin-core`、面板、`apps/runtime`、`docs/provenance`）：v0.5.0 之後合併的
  #143（Odoo 0.5.3：`d727aad` 20 帳號的共用上限與停止時關閉執行中新增的帳號、`378b1ad` PAM／zlib 安全釘版、`575e328`、`6b9f546` 只動
  packaging 與測試）與 #144（`fd7f421` 權杖歷史接受六位小數秒）。逐檔核對見「內容」。
- 不在範圍：其他產品的版號；`upgrade-notes.yaml`（沒有破壞性變更，`Upgrade comparison / compare` 要求時照它的報告補）；HA Core 2026.12 的
  管理員驗證審查（見「已知限制」）。
- 路線：只用 GitHub（`.github/workflows/release.yaml`：gate → candidate → publish，publish 在 `public-release` environment 核准，只收 `release/*` 分支）。

## 來源

- 分支 `release/hermes-0.5.1-20261222`。起點是 PR #146 的 head `a9bc915`（#146 合併前準備）；#146 以 merge commit 合併之後，把
  `claude-delivery` 合併進這個分支（[release](release.md)「發版步驟」前提），再凍結 head。分支上的 commit：
  - PR #146 的三個 commit（`54c5991`、`6ddccae`、`a9bc915`）。
  - 版號 commit（本紀錄、版號資料、CHANGELOG、DOCS、README、未發佈清單、帳本）：**待補（推送後的 SHA）**。
  - `claude-delivery` 的 merge commit：**待補**。
- 映像來源 `source_sha`：**待補**（凍結後的分支 head 完整 SHA）。**推完之前，不准再往分支推任何 commit（紀錄檔也不行）**：`workflow_dispatch`
  永遠跑在分支 head，`source_sha` 又必須等於它（[release](release.md)「部分失敗怎麼辦」）。都推完之後的證據 commit 只加紀錄檔。
- 發版鎖：同一時間只有一個凍結中的升版 PR（`docs/multi-profile/unreleased-changes.md` 第 5 節第 7 點）。2026-12-21 查得開著的升版 PR 只有草稿
  #145（Odoo 0.5.4，`release/odoo-0.5.4-precision-20261205`，12-05 之後沒動、沒有映像，readiness 紅）。它改的是同一行 `VERSION_OVERRIDES`
  與同一筆帳本，後合併的那個要 rebase、重產運算式；觸發前再查一次有沒有別的開著的升版 PR。

## 版號資料（[release](release.md)「升版時要改的版號資料」）

| # | 檔 | 改成 |
|---|---|---|
| 1 | `packaging/validate.py` 的 `VERSION_OVERRIDES` | `{'odoo': '0.5.3', 'emqx': '0.5.1', 'litellm': '0.5.1', 'nextcloud': '0.5.1', 'headscale': '0.5.0', 'hermes': '0.5.1', 'n8n': '0.5.0'}`（`VERSION` 維持 0.4.15） |
| 2 | `packaging/inputs.json` 的 `version_overrides` | 同上 |
| 3 | `packages/mcp-admin-core/mcp_admin_core/__init__.py` 的 `PRODUCT_VERSIONS` | 同上；帳本 `runtime-patches.json` 這個檔的摘要改成 `024a6537…`、`change` 加一句（`scripts/ledger_precheck.py` 0 漂移） |
| 4 | `addons/hermes/config.yaml` 的 `version` | `0.5.1` |
| 5 | `apps/hermes/Dockerfile` 的 `ARG BUILD_VERSION` | `0.5.1` |
| 6 | `.github/workflows/ci.yaml` 2 處、`release.yaml` 4 處 | `validate.py` 產生的七路運算式：`<app> == 'odoo' && '0.5.3' || <app> == 'n8n' && '0.5.0' || <app> == 'hermes' && '0.5.1' || <app> == 'emqx' && '0.5.1' || <app> == 'litellm' && '0.5.1' || <app> == 'nextcloud' && '0.5.1' || <app> == 'headscale' && '0.5.0' || '0.4.15'` |
| 7 | `docs/operations/release-decision-hermes-0.5.1.md` | 本檔（推 GHCR、HAOS 驗收之後補證據） |

七路形式和火車 B（GitHub 已算對）、Odoo 0.5.3 相同，只換 Hermes 那一段的值。

## 內容（寫進 CHANGELOG 的項目）

`addons/hermes/CHANGELOG.md` 的 0.5.1 段：

1. 主因：Dashboard v0.23.6 經 HTTPS 的 401（PR #146，woow-mcp-server #165 `f8ef747a`）。子程式保留登入回應的 cookie jar（名稱、domain、path）
   原樣送回；登入要回 `{"ok": true}` 且有 session cookie 才算成功；`hermes_session` 讀取沒有 `sessions` 清單時回後端回應異常，不再當成空專案。
   HA 的 DNS 釘選目的地政策、重試上限、錯誤碼與寫入保護不變；11 個工具與 schema 不變（`docs/tool-surface.json` 只換 `server.py` 摘要
   `9d2670fc…`；`runtime-sources.json` 的上游摘要 `ff8d022e…` 等於 woow-mcp-server `f8ef747a` 的 `apps/hermes/hermes_mcp_server/server.py`）。
2. Dashboard v0.22.5 照舊可用；`dashboard_url` 要用 Hermes 看到的 scheme（https 時 Secure cookie 不會在 http 送回）。httpx 0.28.1 本機實測：
   Secure cookie 對 `https://` 請求會送、對 `http://` 不送。DOCS 同步加一段。
3. A13：執行期映像的 PAM（CVE-2025-6020）與 zlib（CVE-2026-85091）安全釘版（`378b1ad`，Odoo 0.5.3 先發）。
4. A14、A15：停止時關閉執行中新增的帳號（`d727aad`）；權杖歷史接受六位小數秒（#144）。其餘 `d727aad` 的共用上限（帳號索引 19、還原紀錄
   2 MiB、拒絕訊息節流快取 512、面板清單 20 列）是給 Odoo 的，Hermes 的 `EXTRA_PROFILE_LIMITS` 仍是 3，看不到變化。

v0.5.0..`a9bc915` 會進 Hermes 映像的路徑（`apps/hermes`、`packages/mcp-admin-core`、`packages/mcp-admin-ui`、`apps/runtime`、`docs/provenance`、
`packaging/entrypoint.py`、`management_launcher.py`、`pyproject.toml`、`uv.lock`）共 22 個檔，來自 `54c5991`（#146）、`fd7f421`（#144）、
`378b1ad`、`575e328`、`6b9f546`、`d727aad`（#143）；`uv.lock`、`pyproject.toml`、`entrypoint.py`、`management_launcher.py` 沒有動。未發佈清單的
第 1 節 A13～A15 與第 3.3 節 H6 同一個 commit 更新。

## 驗收與批准

| # | 步驟 | 誰做 | 結果 |
|---|---|---|---|
| 1 | PR #146 checks／readiness／compare 全綠後合併（merge commit） | 主責（已有 GitHub 合併授權） | **待補** |
| 2 | 本分支合併 `claude-delivery`、推送、開升版 PR（目標 `claude-delivery`） | 主責 | **待補**（PR 號、head） |
| 3 | PR 檢查：`checks`、`Release train` 綠（readiness 與 Upgrade comparison 在映像推上去之前一定紅：0.5.1 映像還不存在） | CI | **待補** |
| 4 | `release.yaml` dispatch：`app=hermes`、`source_sha`＝凍結的 head | 主責 | **待補**（run 連結、attempt 必須是 1） |
| 5 | gate、candidate（冷建置、容器驗收含多帳號階段、子程式 bearer 401、HM-13a 還原樹；Gitleaks、SBOM、Grype、授權；J1900 QEMU `-cpu Nehalem`） | GitHub 託管機器 | **待補** |
| 6 | `public-release` 批准（Review deployments → `public-release` → Approve and deploy） | **負責人本人，網頁上按** | **待補**（`approval.json`：User 165237880、時間） |
| 7 | publish：推 `ghcr.io/woowtech/amd64-mcp-hermes:0.5.1`，匿名以不可變 digest 拉回核對 | GitHub 託管機器 | **待補**（manifest digest、image ID） |
| 8 | 映像推上去後在 PR 重跑 `readiness` 與 `Upgrade comparison`（compare、runtime：0.5.0 → 0.5.1 同一個 `/data` 啟動、8099 回應、漏洞比對） | 主責 | **待補** |
| 9 | HAOS 實機驗收（[ha-p9-kit](ha-p9-kit.md)；下面「HAOS 驗收計畫」） | 主責代理執行，會改狀態的步驟逐步等負責人同意 | **待補** |
| 10 | 補本紀錄的證據（只加紀錄檔的 commit） | 主責 | **待補** |
| 11 | 必要檢查（`checks`、`readiness`、`Upgrade comparison / compare`）全綠後合併（merge commit）＝上架商店 | **負責人本人**（或負責人在當則訊息明講「合併＝發布」的授權） | **待補** |
| 12 | 發佈後讀回：Release `woow_mcp_hermes-v0.5.1`、GHCR label、商店 `woow_mcp_hermes/config.yaml` 0.5.1 | 主責 | **待補** |

### HAOS 驗收計畫

- 主機：**待負責人指定**。0.5.0 與 Odoo 0.5.3 用的展示機（2026-11-26：Core 2026.7.2、Supervisor 2026.11.0、HAOS 18.1）；ws97、ws5 的測試 HAOS
  已在 2026-12-16 刪除。
- 後端：要有 **Hermes Agent v0.23.6 的 Dashboard 經 HTTPS**（根目錄與代理子路徑各一種最好），以及一個 v0.22.5（或 http）對照；只用測試帳號、不接會員的服務。
- 項目：0.5.0 → 0.5.1 從商店分支（或候選）更新前先備份；更新後 token、兩條網址、政策不變；`hermes_session`（列出）、`hermes_cron`（列出）在 v0.23.6
  HTTPS 回資料、不是 401；v0.22.5 對照照舊；故意填 `http://`（Hermes 看到的是 https）時的錯誤訊息照實記錄；Dashboard 登入次數不超過限流
  （每來源每分鐘 10 次）；add-on log 沒有 cookie 或密碼；用更新前的備份還原回 0.5.0 一次再升回 0.5.1。
- 結果：**待補**（Core／Supervisor 版本、image ID、每項 PASS／FAIL、清理）。

## 已發佈映像與證據

- source SHA：**待補**。
- manifest digest：**待補**。
- image ID / config digest：**待補**。
- 候選 `image.tar` SHA-256：**待補**。
- J1900：**待補**（qemu-user-static 版本、各 venv 模組數）。
- Docker／Buildx 版本：**待補**。
- 證據 artifact（published-evidence，留 90 天，到期前另存）：**待補**。

## 起草時的關卡

1. **#146 先合併**：這個分支建在 #146 的 head 上。#146 合併前若再改，這個分支要重做（版號 commit cherry-pick 到新的 head）。
2. **CVE 政策**：candidate 用建置當下的 Grype 資料庫。12-02 以後 Debian 或 Python 基底若有新的、已有修補的 High 漏洞，candidate 會停在
   `cve-policy / cve-blocked`（Odoo 0.5.3 第一次就是這樣）：照 `docs/provenance/ha-os-security-20261202.md` 的做法加 `os_security_upgrades`
   釘版，換新 head 重來；推送前失敗不燒版號，也不准放寬政策。
3. **公開範圍**：repo 是 public。分支推上去就公開（修補內容本來就在 #146）；candidate 的 `image.tar` artifact 在負責人批准**之前**就能被任何登入
   GitHub 的人下載（留 3 天）。推 GHCR 只在批准之後。
4. **HA Core**：管理員驗證只審到 2026.11.3（加已審查月份的後續修補版）。驗收主機的 Core 若是 2026.12.x，面板會拒絕每個請求，要先另開 PR 補審
   （`ha_role.py`、`docs/ha-role-core-contract.md`）；MCP 端點不受影響。
5. **Release train**：清冊 `woow-versions.yaml` 的 `mcp-hermes` 目標仍是 `6b8abf82…`（10-24），#146 的 wvt 檢查已警告
   `ff8d022e5cea 不是清冊目標或任何已知版本`；現在沒有 hard rule，只是警告。清冊改目標（`ff8d022e…`＝woow-mcp-server `f8ef747a`）是
   Gitea woow-release-train 的 PR，人工合併。

## 本機檢查（一般使用者；以 GitHub CI 為準）

2026-12-21／22，worktree `release/hermes-0.5.1-20261222`（起點 `a9bc915`），共用 PR #146 clone 的 venv：

- `python3 packaging/validate.py`：PASS（exit 0）；版號改了前 5 處時它印出的運算式就是上表第 6 列，照著換掉 6 處。
- `python3 scripts/ledger_precheck.py --base a9bc915 --json`：`ok: true`、三本帳本 0 漂移（改帳本前是 `__init__.py` 漂移、exit 1）。
- `.venv/bin/python scripts/tool_inventory.py`：exit 0，hermes 11／11，沒有改任何檔。
- packaging 單元測試（系統 Python 3.11.2，CI 是 3.13）：`test_validate` 29、`test_release` 8、`test_release_gate` 12、`test_environment_gate` 9 全過；
  全部 301 案 6 個錯誤都是環境（4 個模組缺 httpx，改用 venv 跑 `test_container_probe` 44、`test_container_odoo_twenty` 10、`test_denial_probe` 5 全過，
  `test_container_profiles` 61 案 1 敗＝n8n 目錄權限要 root；`test_entrypoint` 2 案要 root）。
- pytest（venv，Python 3.13）：版號／契約一組 941 案 939 過、2 敗（`test_profile_runtime` 兩案，面板 `dist` 沒建置、`GET /` 回 503；在 `a9bc915`
  原 clone 上同樣 2 敗）；Hermes 與相關一組 459 案 457 過、2 敗（`test_backend_loopback` 的 n8n 兩案，worktree 用符號連結的 `node_modules`
  讓路徑不同；原 clone 上 16 案全過）。
