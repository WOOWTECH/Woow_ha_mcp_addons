# Hermes 0.5.1（Dashboard v0.23.6 HTTPS 修正）發佈紀錄（草稿：映像尚未建置）

狀態：**2026-12-21 草稿。沒有建置、沒有推 GHCR、沒有 HAOS 驗收、沒有負責人批准；下面每個「待補」都要等實際執行後填。**
這是 `woow_mcp_hermes` 一個產品的修補版：版號 0.5.0 → 0.5.1，其他產品的版號不動（Odoo 0.5.3、n8n／Headscale 0.5.0、EMQX／LiteLLM／Nextcloud 0.5.1；
共用預設版號 `VERSION` 0.4.15 只剩 OpenDesign 的來源在用）。

## 為什麼發這一版

Hermes Agent v0.23.6 的 Dashboard 經 HTTPS 時，只認依請求命名的 session cookie（網站根目錄 `__Host-hermes_session_at`，代理子路徑後面
`__Secure-hermes_session_at`）；0.5.0 的 MCP 子程式從登入回應抓出值、再送回裸的 `hermes_session_at`，所以登入成功（200）之後，用到 Dashboard 的工具
（11 個工具裡除了 `hermes_chat` 以外的 10 個，讀取與寫入都是）都回 401（「credentials rejected」）。直接用 `http://` 連 Hermes 的設定新舊版都正常；
401 出在 Hermes v0.23.6 用 `https://` 網址的情況。PaaS 正式站的會員服務 2026-12-21 實際出現這個 401，上游 woow-mcp-server PR #165（合併 `f8ef747a`）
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
  管理員驗證審查（見「已知限制（不擋這一版）」）。
- 路線：只用 GitHub（`.github/workflows/release.yaml`：gate → candidate → publish，publish 在 `public-release` environment 核准，只收 `release/*` 分支）。

## 來源

- 分支 `release/hermes-0.5.1-20261222`（分支名的日期沿用，準備日是 2026-12-21）。PR #146 已在 2026-12-21 以 merge commit 合併成
  `claude-delivery` 的 `bcc167b`（父提交 `f326283` 與 `a9bc915`，樹和 CI 測過的 `a9bc915` 相同）。這個分支從來沒推過，所以把唯一的版號 commit
  rebase 到 `bcc167b` 上（[release](release.md)「發版步驟」前提：分支含 `claude-delivery` 的最新內容），不另做 merge commit。分支上 `claude-delivery`
  之後有三個 commit：
  - 版號 commit（本紀錄、版號資料、CHANGELOG、DOCS、README、未發佈清單、帳本）：**待補（推送後的 SHA）**。
  - 文件修正 commit（非作者驗收提的發版鎖、核准期限、已知限制、受影響工具數、日期；只改文件與帳本的說明文字）：**待補（推送後的 SHA）**。
  - 驗收順序 commit（第二次非作者驗收提的：HAOS 驗收分成合併前的並存候選與合併後的商店更新、驗收主機的 Core 版本條件、
    代按合併偏離 release.md 的註記；只改本紀錄）：**待補（推送後的 SHA）**。
- 映像來源 `source_sha`：**待補**（凍結後的分支 head 完整 SHA）。**推完之前，不准再往分支推任何 commit（紀錄檔也不行）**：`workflow_dispatch`
  永遠跑在分支 head，`source_sha` 又必須等於它（[release](release.md)「部分失敗怎麼辦」）。都推完之後的證據 commit 只加紀錄檔。
- 發版鎖：同一時間只有一個凍結中的升版 PR（`docs/multi-profile/unreleased-changes.md` 第 5 節第 7 點）。**草稿 #145（Odoo 0.5.4，
  `release/odoo-0.5.4-precision-20261205`，head `3b6544c`）現在佔著這個鎖**：它的 release run 47484400207
  （https://github.com/WOOWTECH/Woow_ha_mcp_addons/actions/runs/47484400207）gate、candidate 成功，publish 從 2026-12-05 起停在 `public-release`
  等核准（2026-12-21 唯讀查：`status` 是 `waiting`，`pending_deployments` 列出 `public-release`）。它的候選 `image.tar` artifact 已經過期（只剩
  candidate-evidence），批准也會失敗；照 [release](release.md) 第 6 節第 6 點要 Reject。所以 Hermes 0.5.1 dispatch 之前：
  1. 負責人在上面的網址按 Review deployments → 勾 `public-release` → Reject，並同意 #145 排在 Hermes 0.5.1 後面（#145 的負責人也要知道）。
  2. 主責 dispatch 前唯讀確認 `gh api repos/WOOWTECH/Woow_ha_mcp_addons/actions/runs/47484400207 --jq .status` 已經不是 `waiting`，
     也沒有別的開著、已凍結的升版 PR。
- 跟 #145 的衝突：`git merge-tree --write-tree` 本分支 × `3b6544c` 有 6 個檔衝突：`.github/workflows/ci.yaml`、`.github/workflows/release.yaml`、
  `docs/provenance/runtime-patches.json`、`packages/mcp-admin-core/mcp_admin_core/__init__.py`、`packaging/inputs.json`、`packaging/validate.py`
  （同一行 `VERSION_OVERRIDES`、同一筆帳本與七路運算式）。後合併的 #145 要 rebase、重產運算式與帳本摘要。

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
3. A14：執行期映像的 PAM（CVE-2025-6020）與 zlib（CVE-2026-85091）安全釘版（`378b1ad`，Odoo 0.5.3 先發）。
4. A15、A16：停止時關閉執行中新增的帳號（`d727aad`）；權杖歷史接受六位小數秒（#144）。其餘 `d727aad` 的共用上限（帳號索引 19、還原紀錄
   2 MiB、拒絕訊息節流快取 512、面板清單 20 列）是給 Odoo 的，Hermes 的 `EXTRA_PROFILE_LIMITS` 仍是 3，看不到變化。

v0.5.0..`bcc167b`（樹與 `a9bc915` 相同）會進 Hermes 映像的路徑（`apps/hermes`、`packages/mcp-admin-core`、`packages/mcp-admin-ui`、`apps/runtime`、`docs/provenance`、
`packaging/entrypoint.py`、`management_launcher.py`、`pyproject.toml`、`uv.lock`）共 22 個檔，來自 `54c5991`（#146）、`fd7f421`（#144）、
`378b1ad`、`575e328`、`6b9f546`、`d727aad`（#143）；`uv.lock`、`pyproject.toml`、`entrypoint.py`、`management_launcher.py` 沒有動。未發佈清單的
第 1 節 A14～A16 與第 3.3 節 H6 同一個 commit 更新。

## 驗收與批准

| # | 步驟 | 誰做 | 結果 |
|---|---|---|---|
| 0 | Reject 舊的 Odoo 0.5.4 run 47484400207（`public-release` 等核准中、`image.tar` 已過期），並同意 #145 排在 0.5.1 之後 | **負責人本人** | **待補** |
| 1 | PR #146 checks／readiness／compare 全綠後合併（merge commit） | 主責（已有 GitHub 合併授權） | 2026-12-21 完成：`bcc167b` |
| 2 | 本分支 rebase 到 `claude-delivery`（`bcc167b`）、推送、開升版 PR（目標 `claude-delivery`） | 主責 | rebase 已做（本機）；推送與 PR **待補**（PR 號、head） |
| 3 | PR 檢查：`checks`、`Release train` 綠（readiness 與 Upgrade comparison 在映像推上去之前一定紅：0.5.1 映像還不存在） | CI | **待補** |
| 4 | dispatch 前：(a) 確認 run 47484400207 已不是 `waiting`；(b) 驗收主機已指定，並唯讀讀回它的 Core 版本是 2026.7.2～2026.11.x。不符合而負責人選甲時，先合併 Core 2026.12 審查 PR、本分支 rebase 並重新驗收，之後才 dispatch（dispatch 之後 `source_sha` 凍結、0.5.1 就用掉了）；(c) `release.yaml` dispatch：`app=hermes`、`source_sha`＝凍結的 head | 主責（負責人同意發版之後） | **待補**（run 連結、attempt 必須是 1） |
| 5 | gate、candidate（冷建置、容器驗收含多帳號階段、子程式 bearer 401、HM-13a 還原樹；Gitleaks、SBOM、Grype、授權；J1900 QEMU `-cpu Nehalem`） | GitHub 託管機器 | **待補** |
| 6 | `public-release` 批准（Review deployments → `public-release` → Approve and deploy）；**candidate 完成後 3 天內**，過期就 Reject、同一個 commit 重新觸發 | **負責人本人，網頁上按** | **待補**（`approval.json`：User 165237880、時間） |
| 7 | publish：推 `ghcr.io/woowtech/amd64-mcp-hermes:0.5.1`，匿名以不可變 digest 拉回核對 | GitHub 託管機器 | **待補**（manifest digest、image ID） |
| 8 | 映像推上去後在 PR 重跑 `readiness` 與 `Upgrade comparison`（compare、runtime：0.5.0 → 0.5.1 同一個 `/data` 啟動、8099 回應、漏洞比對） | 主責 | **待補** |
| 9 | 合併前的 HAOS 實機驗收：M1、M2'、M3（[ha-p9-kit](ha-p9-kit.md)；下面「HAOS 驗收計畫」A 段）。商店在合併前還是 0.5.0，所以 0.5.1 用分支倉庫的候選並存安裝，不是原 add-on 的更新 | 主責代理執行，會改狀態的步驟逐步等負責人同意 | **待補** |
| 10 | 補本紀錄的證據（只加紀錄檔的 commit） | 主責 | **待補** |
| 11 | 必要檢查（`checks`、`readiness`、`Upgrade comparison / compare`）全綠後合併（merge commit）＝上架商店 | **負責人本人**（[release](release.md)「發版步驟」第 7 點）。負責人若在當則訊息明講「授權合併 Hermes 0.5.1（合併＝發布）」，由主責代按；這是偏離 release.md 第 7 點的一次性做法，用了就在本紀錄寫明授權的訊息與時間 | **待補** |
| 12 | 發佈後讀回：Release `woow_mcp_hermes-v0.5.1`、GHCR label、商店 `woow_mcp_hermes/config.yaml` 0.5.1 | 主責 | **待補** |
| 13 | 合併後的 HAOS 實機驗收：M4（原本的 0.5.0 從商店更新到 0.5.1，更新前備份，再演練還原回 0.5.0；下面「HAOS 驗收計畫」B 段）。結果另開只改文件的 PR 補進本紀錄（像 #141） | 主責代理執行，會改狀態的步驟逐步等負責人同意 | **待補** |

### HAOS 驗收計畫

- 主機：**待負責人指定**。條件：HA Core 要是 `ha_role.py` 審過的版本（2026.7.2～2026.11.3）或已審月份的後續修補版，也就是
  **Core 2026.7.2～2026.11.x**。`addons/hermes/config.yaml` 是 `options: {}`，`dashboard_url` 只能在管理面板設定；Core 2026.12.x 的管理面板拒絕每個請求，
  設定不了 `dashboard_url`，驗收做不了（見「已知限制（不擋這一版）」）。0.5.0 與 Odoo 0.5.3 用的是展示機（2026-11-26：Core 2026.7.2、
  Supervisor 2026.11.0、HAOS 18.1），目前狀態不明；ws97、ws5 的測試 HAOS 已在 2026-12-16 刪除。主機在 dispatch（上表第 4 步）之前指定，並唯讀查 Core 版本，寫進結果。
  沒有符合條件的主機時由負責人二選一：
  1. 先開 Core 2026.12 補審 PR（`ha_role.py`、`docs/ha-role-core-contract.md`），合併後本分支 rebase 帶上、重做非作者驗收，再在 Core 2026.12
     的主機驗收（0.5.1 的範圍會多這項，版號資料不變）。
  2. 接受缺口：這版不做 HAOS 實機矩陣，只憑 CI 的容器驗收與 PaaS 正式站的結果合併；本紀錄寫明沒有實機驗收。
- 後端：要有一個拋棄式的 **Hermes Agent v0.23.6 Dashboard 經 HTTPS**（根目錄；有餘力再加代理子路徑），以及同一台 HA 上的 Hermes Agent add-on
  0.1.18（v0.23.6）用 `http://` 直連；只用測試帳號，不接會員的服務。同一台 HA 用 `http://` 直連時新舊版都正常，驗不出修補，所以一定要有 HTTPS 那組。
- 為什麼分兩段：商店的 `woow_mcp_hermes/config.yaml` 在升版 PR 合併之前一直是 0.5.0（合併＝上架，`AGENTS.md` 第 2 點），合併前任何已安裝的
  0.5.0 都更新不到 0.5.1。做法照 Odoo 0.5.3（[release-decision-odoo-0.5.3](release-decision-odoo-0.5.3.md)「真實 HAOS：獨立候選的13人驗收」）：
  合併前用分支倉庫裝一個並存的候選；照 EMQX 0.5.1（[release-decision-emqx-0.5.1](release-decision-emqx-0.5.1.md) 第 9 項）與
  [Odoo 0.5.1 上架後從 Store 升級再驗](ha-test-odoo-0.5.1-store.md)：原本的 add-on 從商店更新，合併後另做。
- 每格都跑 `hermes_session` 列出與 `hermes_cron` 列出。

  **A 段：合併前**（第 7 步 publish 已把 `ghcr.io/woowtech/amd64-mcp-hermes:0.5.1` 推上 GHCR 之後；第 9 步）

  候選的商店網址是分支倉庫 `https://github.com/WOOWTECH/Woow_ha_mcp_addons#release/hermes-0.5.1-20261222`（`ha store add`，
  [逐步指令](n8n-pilot-commands.md) H1 的同一套指令換網址）。Supervisor 用網址轉小寫後的 sha1 前 8 碼當 repository slug（[guide](guide.md)），
  這個網址是 `8116fcb4`，候選是 `8116fcb4_woow_mcp_hermes`，跟商店的那一份 slug 不同、`/data` 分開，不會碰到原本的安裝。候選是新裝，
  token 與兩條網址在它自己的面板重新設定。

  | # | 狀態 | 預期 |
  |---|---|---|
  | M1 | 既有的 0.5.0（商店安裝；主機上沒有就先從商店裝 0.5.0）＋ HTTPS v0.23.6 Dashboard | 401（重現問題） |
  | M2' | 並存的 0.5.1 候選（分支倉庫）＋ 同一個 HTTPS v0.23.6 Dashboard | sessions、cron 都 200 有資料；執行中的映像編號等於發佈值 |
  | M3 | 同一個候選改成 `http://` 直連 Agent add-on 0.1.18 | 200（回歸） |

  M3 之後停止並移除候選，再移除它的商店網址（`ha store delete 8116fcb4`），清理寫進結果。分支在合併前不能刪（候選從它安裝）。
  可選：照火車 B 做一次商店升級乾跑（[release-decision-hermes-0.5.0](release-decision-hermes-0.5.0.md) 第 6 項：這次是 0.5.0 → 候選映像，
  兩個 phase 都撐過 60 秒、不退出、不重啟）。

  **B 段：合併後**（第 12 步讀回商店已是 0.5.1 之後；第 13 步）

  | # | 狀態 | 預期 |
  |---|---|---|
  | M4 | M1 那個原本的 0.5.0：先做 add-on 備份，再從商店按「更新」到 0.5.1，同一組 HTTPS 設定；之後用剛才的備份還原回 0.5.0 一次，再更新回 0.5.1 | 備份存在；更新後 sessions、cron 都 200 有資料，token、兩條網址、政策不變；還原後回到 0.5.0 的行為（401），再更新後又是 200 |

  B 段在上架之後才做。失敗時商店不能退版，修正是發 0.5.2；已更新的使用者用更新前的備份回到 0.5.0。

- 另外記錄：故意填 `http://`、但 Hermes 看到 HTTPS 時的錯誤訊息；Dashboard 登入次數不超過限流（每來源每分鐘 10 次，候選與原本的 add-on
  接同一個 Dashboard 時共用）；add-on log 沒有 cookie 或密碼；驗收主機的 Core 版本。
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

1. **#146 先合併**：已完成（2026-12-21，`bcc167b`），版號 commit 已 rebase 到它上面。
2. **CVE 政策**：candidate 用建置當下的 Grype 資料庫。12-02 以後 Debian 或 Python 基底若有新的、已有修補的 High 漏洞，candidate 會停在
   `cve-policy / cve-blocked`（Odoo 0.5.3 第一次就是這樣）：照 `docs/provenance/ha-os-security-20261202.md` 的做法加 `os_security_upgrades`
   釘版，換新 head 重來；推送前失敗不燒版號，也不准放寬政策。
3. **公開範圍**：repo 是 public。分支推上去就公開（修補內容本來就在 #146）；candidate 的 `image.tar` artifact 在負責人批准**之前**就能被任何登入
   GitHub 的人下載（留 3 天）。推 GHCR 只在批准之後。
4. **HA Core**：管理員驗證只審到 2026.11.3（加已審查月份的後續修補版）。驗收主機的 Core 若是 2026.12.x，面板會拒絕每個請求、設定不了
   `dashboard_url`，驗收做不了；沒有 Core 2026.7.2～2026.11.x 的主機時，照「HAOS 驗收計畫」的主機一項由負責人選先補審（`ha_role.py`、
   `docs/ha-role-core-contract.md`）或接受缺口。MCP 端點不受影響。
5. **Release train**：清冊 `woow-versions.yaml` 的 `mcp-hermes` 目標仍是 `6b8abf82…`（10-24），#146 的 wvt 檢查已警告
   `ff8d022e5cea 不是清冊目標或任何已知版本`；現在沒有 hard rule，只是警告。清冊改目標（`ff8d022e…`＝woow-mcp-server `f8ef747a`）是
   Gitea woow-release-train 的 PR，人工合併。

## 已知限制（不擋這一版）

- **HA Core 2026.12**：管理員驗證只審到 2026.11.3（加已審查月份的後續修補版）。Core 2026.12.x 上 0.5.0、0.5.1 的管理面板都會拒絕每個請求，
  也就沒辦法在面板改 `dashboard_url`；MCP 端點不受影響。補審另開 PR（`ha_role.py`、`docs/ha-role-core-contract.md`）。
- **`http://` 網址配上代理的 `X-Forwarded-Proto: https`（已知的行為改變）**：`dashboard_url` 是 `http://`、但 Hermes 透過代理的
  `X-Forwarded-Proto: https` 認為是 HTTPS 時，Hermes 發 Secure cookie，`http://` 上不會送回，讀取回 401。請把 `dashboard_url` 改成 `https://`
  網址。這種設定在 Hermes v0.22.5 配 0.5.0 時可以用。直接用 `http://` 連 Hermes Agent add-on（同一台的常見設定）新舊版都可以用；401 出在
  Hermes v0.23.6 用 `https://` 網址的情況。Hermes v0.23.6 收到 `X-Forwarded-Proto: https` 會發 Secure cookie 這點來自讀上游原始碼與離線模擬，
  沒有接過真實 TLS 代理。
- **已安裝的不會自動更新**：使用者要自己在 HA 按「更新」。已安裝的人有沒有升、外部商店使用者有幾台，都查不到（沒有遙測）。
- **Dashboard 登入限流共用**：同一個 Dashboard 的所有帳號共用 Hermes 的限流（每位址每分鐘 10 次）；設定錯誤時每次讀取都會重新登入。

## 本機檢查（一般使用者；以 GitHub CI 為準）

2026-12-21，版號 commit rebase 到 `claude-delivery` `bcc167b` 之後，在拋棄式 worktree 用 PR #146 clone 的既有 venv（符號連結，沒有新環境）重跑：

- `python3 packaging/validate.py`：PASS（exit 0）。第一次準備時，版號改了前 5 處它印出的運算式就是上表第 6 列，照著換掉 6 處。
- `python3 scripts/ledger_precheck.py --base origin/claude-delivery --json`：exit 0，`ok: true`，三本帳本 0 漂移（第一次準備改帳本前是 `__init__.py` 漂移、exit 1）。
- `.venv/bin/python scripts/tool_inventory.py`：exit 0，hermes 11／11，沒有改任何檔。
- `pytest tests/test_ledger_precheck.py tests/test_output_schemas.py`：exit 0，197 過。
- packaging 發版接線（系統 Python 3.11.2，CI 是 3.13）：`test_validate` 29、`test_release` 8、`test_release_gate` 12、`test_environment_gate` 9，各 exit 0。
- Hermes 與契約一組（`test_hermes_*`、`test_token_history*`、`test_output_schemas`、`test_tool_inventory*`、兩個 contract freeze、`test_product_boundary`、
  `test_six_egress`、`test_resolver_regressions`、`test_raw_backend_errors`、`test_stream_error_redaction`）：exit 0，506 過。
- 跟版號綁定的升級一組（`test_upgrade_zero_rewrite`、`test_upgrade_hooks`、`test_unconfigured_connect`、`test_real_products`、`test_single_profile_golden`）：exit 0，163 過。
- 驗收順序 commit（只改本紀錄）之後在 clone 重跑：`validate.py` PASS（exit 0）；`ledger_precheck.py` exit 0、`ok: true`；packaging 的
  `test_validate`、`test_release`、`test_release_gate`、`test_environment_gate`、`test_context_closure`、`test_delivery_receipt` 各 exit 0；
  `test_ledger_precheck`、`test_output_schemas`、`test_upgrade_zero_rewrite`、`test_admin_operations` exit 0，276 過；讀文件的一組
  （`test_child_port_param` 等 9 檔）539 過、1 個失敗（`test_profile_store` 的 add-on 使用者 uid 那項要 root，exit 1，跟本次改動無關）。
- 沒有在本機跑：完整 `packaging/unit.sh`（面板建置、瀏覽器、要 root 的測試）、Grype、HAOS 實機。
