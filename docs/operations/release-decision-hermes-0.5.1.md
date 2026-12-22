# Hermes 0.5.1（Dashboard v0.23.6 HTTPS 修正）發佈紀錄（映像已推上 GHCR；等合併上架）

狀態：**2026-12-22 映像已發佈，等合併＝上架。** 負責人已核准發版（見下），舊的 Odoo 0.5.4 run 已 Reject，HA Core 2026.12 審查（#148）已合併並併進本分支。第一次 dispatch（run 50914414177，`source_sha` `64e6ae4`）停在 candidate 的 CVE 政策（`cve-policy / cve-blocked`），改來源加 Debian 安全釘版（`d853e8b`、`eacea6a`）之後，第二次 dispatch（[run 50933647415](https://github.com/WOOWTECH/Woow_ha_mcp_addons/actions/runs/50933647415)，`source_sha` `eacea6a`，attempt 1）gate、candidate、publish 都成功：`ghcr.io/woowtech/amd64-mcp-hermes:0.5.1`＝`sha256:a7e944620c125534b154f5bed1a3996002cf4fadb43b291e615c79250e2a4cf2`。`public-release` 的批准是主責代理在負責人當則指示下用 API 按的（偏離 release.md 第 411–412 行的一次性做法，見第 6 步）。PR #147（head `eacea6a`）必要檢查全綠；HAOS 合併前驗收 M1、M2'、M3 通過（執行中容器的 image ID 讀不到，見第 9 步）。**還沒做：第 11 步合併（負責人本人，或明講授權）、第 12 步發佈後讀回、第 13 步 M4（合併後另約時段）。**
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

負責人核准：2026-12-22 03:3x（台北），負責人回覆 0.5.1 核准包（PR #147 head `0dead00`）「全部照建議」：發 Hermes 0.5.1 到 HA 商店；Odoo 0.5.4（#145）排在 0.5.1 之後；HAOS 驗收借 sbx-haos32；沒有 Core 2026.7.2～2026.11.x 的主機時選甲（先合併 Core 2026.12 審查 PR）；Reject 舊的 run 47484400207。這則同意不包含 `public-release` 的批准（仍由負責人本人在 candidate 完成後 3 天內按）與合併＝上架（仍由負責人本人合併，或在當則訊息明講授權），見下表第 6、11 步。之後 `public-release` 的批准由負責人在另一則訊息（09:1x）指示主責代理代按，見第 6 步。

## 範圍

- **只有 Hermes**（`woow_mcp_hermes`）：`addons/hermes/`、`apps/hermes/Dockerfile` 的版號 0.5.1；版號資料 7 處見下表。
- 一起出去的共用變更（每個產品的映像都整包複製 `packages/mcp-admin-core`、面板、`apps/runtime`、`docs/provenance`）：v0.5.0 之後合併的
  #143（Odoo 0.5.3：`d727aad` 20 帳號的共用上限與停止時關閉執行中新增的帳號、`378b1ad` PAM／zlib 安全釘版、`575e328`、`6b9f546` 只動
  packaging 與測試）與 #144（`fd7f421` 權杖歷史接受六位小數秒）。逐檔核對見「內容」。
- HA Core 2026.12.0～2026.12.3 的管理員驗證審查（PR #148，2026-12-22 合併成 `claude-delivery` 的 `fab047f`，父提交 `bcc167b` 與 `59e0ceb`，
  樹和 CI 測過的 head 相同）：`ha_role.py` 的 `_HA_VERSIONS` 加四版、測試、契約表、`docs/provenance/ha-core-2026-12-0～3-blobs.json`、文件。
  負責人選甲之後才加進這一版（驗收主機是 Core 2026.12.2，見「HAOS 驗收計畫」）；版號資料不變。
- 不在範圍：其他產品的版號；`upgrade-notes.yaml`（沒有破壞性變更，`Upgrade comparison / compare` 要求時照它的報告補）。
- 路線：只用 GitHub（`.github/workflows/release.yaml`：gate → candidate → publish，publish 在 `public-release` environment 核准，只收 `release/*` 分支）。

## 來源

- 分支 `release/hermes-0.5.1-20261222`（分支名的日期沿用，準備日是 2026-12-21）。PR #146 已在 2026-12-21 以 merge commit 合併成
  `claude-delivery` 的 `bcc167b`（父提交 `f326283` 與 `a9bc915`，樹和 CI 測過的 `a9bc915` 相同）。推送之前把唯一的版號 commit
  rebase 到 `bcc167b` 上（[release](release.md)「發版步驟」前提：分支含 `claude-delivery` 的最新內容）。2026-12-21 推成草稿 PR #147
  （head `0dead00`，沒有 dispatch 過）。之後不再 rebase：2026-12-22 #148 合併後，用 merge commit 把 `claude-delivery`（`fab047f`）併進來
  （release.md 同一個前提的「把 `claude-delivery` 合併進去」），推送是快轉。分支上 `claude-delivery` 之後的 commit：
  - 版號 commit（本紀錄、版號資料、CHANGELOG、DOCS、README、未發佈清單、帳本）：`1fbe95b`。
  - 文件修正 commit（非作者驗收提的發版鎖、核准期限、已知限制、受影響工具數、日期；只改文件與帳本的說明文字）：`6ee7492`。
  - 驗收順序 commit（第二次非作者驗收提的：HAOS 驗收分成合併前的並存候選與合併後的商店更新、驗收主機的 Core 版本條件、
    代按合併偏離 release.md 的註記；只改本紀錄）：`393a7c3`。
  - 驗收主機 commit（主機在 dispatch 前指定並核對 Core 版本範圍；只改本紀錄）：`0dead00`。
  - 合併 commit（`git merge --no-ff` `fab047f`；只有 `docs/multi-profile/unreleased-changes.md` 衝突：#148 先用了 A13，本分支原本的
    A13～A15 改編為 A14～A16，本紀錄「內容」的編號跟著改）：`ffe2d85`。
  - 發版文字 commit（Hermes CHANGELOG、DOCS、README 與根 README、根 CHANGELOG、guide、契約加 Core 2026.12；未發佈清單的 A13「已發」；
    本紀錄的核准、第 0 步、主機與 HAOS 矩陣）：`64e6ae4`（已推送，PR #147 的 head；run 50914414177 的 `source_sha`）。
  - CVE 修補 commit（run 50914414177 停在 `cve-policy / cve-blocked` 之後；`packaging/inputs.json` 的 `os_security_upgrades` 改快照
    `20261215T201358Z`、加 util-linux／glibc／shadow 共 12 包，9 份 Dockerfile 用原 renderer 重產，n8n Dockerfile 的位元組釘、來源回歸測試、
    `docs/provenance/ha-os-security-20261222.md`、CHANGELOG、未發佈清單 A17 與本紀錄；版號、政策、scanner pins、gate 都沒改）：`d853e8b`。
  - 文件修正 commit（CVE 修補的非作者驗收提的三個小問題：Hermes CHANGELOG 的 PAM／zlib 行補快照 `20261215T201358Z`、未發佈清單寫明
    run 50914414177 被 CVE 閘門擋下沒推、來源紀錄「等於 grype 修補版本」改「不低於」；只改文件）：`eacea6a`。2026-12-22 08:3x（台北）
    快轉推送，PR #147 的 head。
- 映像來源 `source_sha`：`eacea6a064725229e4f271480acef7b3e5a86126`（凍結後的分支 head；`64e6ae4` 用過、candidate 失敗，沒有再用它觸發）。
  推完之前沒有再往分支推任何 commit：`workflow_dispatch` 永遠跑在分支 head，`source_sha` 又必須等於它（[release](release.md)「部分失敗怎麼辦」）。
  推完之後的證據 commit 只改本紀錄（第 10 步）。
- 發版鎖：同一時間只有一個凍結中的升版 PR（`docs/multi-profile/unreleased-changes.md` 第 5 節第 7 點）。**草稿 #145（Odoo 0.5.4，
  `release/odoo-0.5.4-precision-20261205`，head `3b6544c`）原本佔著這個鎖**（到 2026-12-22 03:32 為止）：它的 release run 47484400207
  （https://github.com/WOOWTECH/Woow_ha_mcp_addons/actions/runs/47484400207）gate、candidate 成功，publish 從 2026-12-05 起停在 `public-release`
  等核准（2026-12-21 唯讀查：`status` 是 `waiting`，`pending_deployments` 列出 `public-release`）。它的候選 `image.tar` artifact 已經過期（只剩
  candidate-evidence），批准也會失敗；照 [release](release.md) 第 6 節第 6 點要 Reject。所以 Hermes 0.5.1 dispatch 之前：
  1. 已做：負責人 2026-12-22 03:3x「全部照建議」同意 Reject 並同意 #145 排在 Hermes 0.5.1 後面；03:32（台北）主責代理在這個同意下
     用 API 對 `public-release` 送 Reject（`state: rejected`），run 變成 `completed`／`failure`，鎖已釋放。不是負責人本人在網頁上按的。
     #145 的負責人要知道這個順序：2026-12-22 03:35（台北）主責在跨線協調檔貼 `[HWT401-4E195A86-HA051-GO]` 通知（#145 之後要 rebase 到 0.5.1 合併後的 `claude-delivery`、重產七路運算式與帳本摘要再重新 dispatch）。
  2. 主責 dispatch 前唯讀確認 `gh api repos/WOOWTECH/Woow_ha_mcp_addons/actions/runs/47484400207 --jq .status` 已經不是 `waiting`，
     也沒有別的開著、已凍結的升版 PR。
- 跟 #145 的衝突：`git merge-tree --write-tree` 本分支 × `3b6544c` 有 6 個檔衝突：`.github/workflows/ci.yaml`、`.github/workflows/release.yaml`、
  `docs/provenance/runtime-patches.json`、`packages/mcp-admin-core/mcp_admin_core/__init__.py`、`packaging/inputs.json`、`packaging/validate.py`
  （同一行 `VERSION_OVERRIDES`、同一筆帳本與七路運算式）。後合併的 #145 要 rebase、重產運算式與帳本摘要。2026-12-22 併入 `fab047f` 之後（`ffe2d85` × `3b6544c`）重算，仍是這 6 個檔。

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
5. A13：管理面板接受 HA Core 2026.12.0～2026.12.3（PR #148，`fab047f`；新月份的完整審查，2026.12.4 起照已審查月份的規則放行，2026.12 預覽版
   與 2027.1.0 照舊拒絕；消費的契約沒變）。照 `docs/ha-role-core-contract.md`「Adding a release」第 4 步，Hermes 的 DOCS、README、根 README、
   `docs/operations/guide.md` 與契約的「Images that accept」在發版文字 commit 改成 Hermes 0.5.1 起；根 CHANGELOG 的 0.5.1 段也加一句。
   其他產品已發佈的映像在各自下一版之前仍拒絕 2026.12。
6. A17：執行期映像再加 Debian 安全釘版：util-linux 8 包 `2.38.1-5+deb12u4`（CVE-2026-53613、CVE-2026-53615）、`libc6`／`libc-bin`
   `2.36-9+deb12u15`（CVE-2026-136270）、`login`／`passwd` `1:4.13.1+dfsg1-0+deb12u1`（CVE-2026-150246），快照 `20261215T201358Z`
   （`docs/provenance/ha-os-security-20261222.md`）。起因是 run 50914414177 停在 `cve-policy / cve-blocked`；9 份 Dockerfile 共用這個區塊，
   其他產品下一版也會帶。根 CHANGELOG 的 0.5.1 段也加一句。

v0.5.0..`bcc167b`（樹與 `a9bc915` 相同）會進 Hermes 映像的路徑（`apps/hermes`、`packages/mcp-admin-core`、`packages/mcp-admin-ui`、`apps/runtime`、`docs/provenance`、
`packaging/entrypoint.py`、`management_launcher.py`、`pyproject.toml`、`uv.lock`）共 22 個檔，來自 `54c5991`（#146）、`fd7f421`（#144）、
`378b1ad`、`575e328`、`6b9f546`、`d727aad`（#143）；`uv.lock`、`pyproject.toml`、`entrypoint.py`、`management_launcher.py` 沒有動。併入 #148 之後，同樣的路徑從 `22705ce`（0.5.0 映像來源）到
`ffe2d85` 是 27 個檔：多 `packages/mcp-admin-core/mcp_admin_core/ha_role.py` 與 `docs/provenance/ha-core-2026-12-0～3-blobs.json` 4 個。
未發佈清單的第 1 節 A14～A16 與第 3.3 節 H6 在版號 commit 更新（當時編 A13～A15，合併 commit 改編）；A13 的「已發」在發版文字 commit 填 Hermes 0.5.1。

## 驗收與批准

| # | 步驟 | 誰做 | 結果 |
|---|---|---|---|
| 0 | Reject 舊的 Odoo 0.5.4 run 47484400207（`public-release` 等核准中、`image.tar` 已過期），並同意 #145 排在 0.5.1 之後 | 負責人同意；主責代理代為執行（API） | 2026-12-22 完成：03:3x 負責人「全部照建議」同意（含 #145 排在 0.5.1 之後）；03:32 主責代理在這個同意下用 API 送 Reject（`public-release`，`rejected`），run 變成 `completed`／`failure`，發版鎖釋放。不是負責人本人在網頁上按的 |
| 1 | PR #146 checks／readiness／compare 全綠後合併（merge commit） | 主責（已有 GitHub 合併授權） | 2026-12-21 完成：`bcc167b` |
| 2 | 本分支 rebase 到 `claude-delivery`（`bcc167b`）、推送、開升版 PR（目標 `claude-delivery`）；選甲之後以 merge commit 併入 #148 | 主責 | 2026-12-21：rebase 到 `bcc167b`、推送、開草稿 PR #147（head `0dead00`）。2026-12-22：本機做了合併 commit `ffe2d85`（併入 `fab047f`）與發版文字 commit；推送後的 head `64e6ae4`（run 50914414177 用它，candidate 失敗）；CVE 修補 `d853e8b` 與文件修正 `eacea6a` 08:3x 快轉推送，head `eacea6a` |
| 3 | PR 檢查：`checks`、`Release train` 綠（readiness 與 Upgrade comparison 在映像推上去之前一定紅：0.5.1 映像還不存在） | CI | head `64e6ae4`：`checks` 41m59s 綠、`Release train` 綠，readiness／compare／runtime 紅（映像還沒推，預期）。head `eacea6a`（CI run 50933656427 attempt 1）：`checks` 37m52s 綠、`Release train / wvt check` 綠，readiness／compare／runtime 紅（同上） |
| 4 | dispatch 前：(a) 確認 run 47484400207 已不是 `waiting`；(b) 驗收主機已指定，並唯讀讀回它的 Core 版本在本分支審過的範圍（併入 #148 之後是 2026.7.2～2026.12.x）。原條件（2026.7.2～2026.11.x）不符而負責人選甲時，先合併 Core 2026.12 審查 PR、把它併進本分支（merge commit）並重新驗收，之後才 dispatch（dispatch 之後 `source_sha` 凍結、0.5.1 就用掉了）；(c) `release.yaml` dispatch：`app=hermes`、`source_sha`＝凍結的 head | 主責（負責人同意發版之後） | (a) 2026-12-22 03:32 起是 `completed`／`failure`；第一次 dispatch 前（06:27 台北）再讀一次是 `completed`；第二次 dispatch 前沒有另留讀數，事後（第 10 步）唯讀讀回仍是 `completed`／`failure`（`updated_at` 2026-12-21T19:32:36Z，之後沒有變動）。(b) 主機 sbx-haos32（`dev-sandbox-ha-haos-disk-1219`），Core 2026.12.2（出處：2ea1e9c6 線 2026-12-19 的 Supervisor log；M 步驟前唯讀讀回：2026-12-22 05:51:20 與 09:40:51（台北）都是 Core 2026.12.2、Supervisor 2026.12.4、HAOS 18.1，見第 9 步）；原條件不符，負責人已選甲：#148 合併成 `fab047f`、合併 commit `ffe2d85` 併進本分支；重做非作者驗收：2026-12-22 06:0x，`ffe2d85`＋`64e6ae4` 非作者 approve_with_notes（只有 nit）；CVE 修補 `d853e8b` 另有兩名非作者 approve_with_notes，三個文件 nit 補成 `eacea6a`。(c) 第一次：2026-12-21T22:27:16Z [run 50914414177](https://github.com/WOOWTECH/Woow_ha_mcp_addons/actions/runs/50914414177)，`app=hermes`、`source_sha` `64e6ae4cd3170677582315985dfffbf1cc08cf2d`、attempt 1；candidate 失敗（第 5 步）。第二次（CVE 修補之後，新的 first attempt）：2026-12-22T00:18:19Z [run 50933647415](https://github.com/WOOWTECH/Woow_ha_mcp_addons/actions/runs/50933647415)，`app=hermes`、`source_sha` `eacea6a064725229e4f271480acef7b3e5a86126`、attempt 1，`workflow_dispatch`、分支 `release/hermes-0.5.1-20261222`。run 50914414177 沒有重跑（CVE 判定不是暫時性失敗） |
| 5 | gate、candidate（冷建置、容器驗收含多帳號階段、子程式 bearer 401、HM-13a 還原樹；Gitleaks、SBOM、Grype、授權；J1900 QEMU `-cpu Nehalem`） | GitHub 託管機器 | run 50914414177：gate（job 157167069618）成功；candidate（job 157189758402，2026-12-21 23:04:41Z～23:08:19Z）容器驗收通過後 supply-chain gate 關閉：`{"code":"cve-blocked","schema":1,"stage":"cve-policy","status":"closed"}`；publish skipped（沒到批准、沒推、沒燒版號）。那次沒有 artifact、log 不印 CVE；用同一套 scanner 重掃已發佈的 Odoo 0.5.3（同一個 OS 區塊與基底）重現 4 個 CVE、12 個 Debian 基底套件的 20 筆 High（[OS 安全修補紀錄](../provenance/ha-os-security-20261222.md)）。CVE 判定不是暫時性失敗，不准重跑到過：改來源（CVE 修補 commit），新的 head 重來。run 50933647415（`eacea6a`）：gate（job 157232035243，00:18:24Z～01:06:50Z）成功；candidate（job 157258442693，01:06:53Z～01:11:46Z）成功：scan summary 的 container、source／history／image secrets、licenses、vulnerabilities 都 `pass`，170 個套件、364 筆掃描 match 經原政策判定（不是零 CVE 的聲明），Grype DB schema 6.1.11、建於 2026-12-21T06:26:26Z；SBOM 有 12 包新釘版的版本；J1900 QEMU 通過（見「已發佈映像與證據」）。candidate `image.tar` artifact 到期 2026-12-25T01:11:36Z |
| 6 | `public-release` 批准（Review deployments → `public-release` → Approve and deploy）；**candidate 完成後 3 天內**，過期就 Reject、同一個 commit 重新觸發 | **負責人本人，網頁上按** | 2026-12-22 09:19（台北），**主責代理用 `pending_deployments` API 批准，不是負責人本人在網頁上按的**。09:12 主責請負責人到網頁按；負責人回覆（原文末句）「去幫我做處理」，明確指示代理代按。這是偏離 [release](release.md) 第 411–412 行（負責人 2026-11-17 的決定：代理的 GitHub 工具不准核准部署，核准一律由負責人在 GitHub 上按）的一次性做法，只限這一次批准（run 50933647415，`source_sha` `eacea6a`；批准時 gate、candidate 已成功，attempt 1，批准附註寫明這個 `source_sha`）。`approval.json`（publish 證據，checked_at 2026-12-22T01:20:02Z）：environment `public-release`（reviewer User 165237880 WOOWTECH、只收 `release/*`、`can_admins_bypass: false`），審查一筆 `approved`（User 165237880，附註說明是負責人指示代按）；`environment_gate.py` 只能證明這個帳號批准了，不能證明是誰按的。candidate 完成（01:11:46Z）後約 8 分鐘批准，在 3 天期限內。第 0 步 Reject 47484400207 同樣是主責代理在負責人同意下用 API 送的 |
| 7 | publish：推 `ghcr.io/woowtech/amd64-mcp-hermes:0.5.1`，匿名以不可變 digest 拉回核對 | GitHub 託管機器 | publish（job 157261067719，01:19:50Z～01:20:41Z）成功，attempt 1。manifest digest `sha256:a7e944620c125534b154f5bed1a3996002cf4fadb43b291e615c79250e2a4cf2`、image ID／config digest `sha256:73e66f3cc041fb58bfb13f39002574437e3c8200ba4188de66f923d57621f094`；published provenance 的 `anonymous_pull_verified: true`。第 10 步另外匿名讀回：manifest HTTP 200、`docker-content-digest` 同上、config 同上，label `org.opencontainers.image.revision` `eacea6a064725229e4f271480acef7b3e5a86126`、`io.hass.version` 0.5.1 |
| 8 | 映像推上去後在 PR 重跑 `readiness` 與 `Upgrade comparison`（compare、runtime：0.5.0 → 0.5.1 同一個 `/data` 啟動、8099 回應、漏洞比對） | 主責 | 2026-12-22 publish 之後重跑 CI run 50933656427 失敗的 job（attempt 2，01:26:01Z 完成，`success`）：`readiness` 25s、`Upgrade comparison / compare` 2m16s、`Upgrade comparison / runtime` 2m38s 都綠；`checks` 37m52s、`Release train / wvt check` 綠（`gh pr checks 147` 讀回）；`release` 照設計 skipped（只在推送 `claude-delivery` 時跑） |
| 9 | 合併前的 HAOS 實機驗收：M1、M2'、M3（[ha-p9-kit](ha-p9-kit.md)；下面「HAOS 驗收計畫」A 段）。商店在合併前還是 0.5.0，所以 0.5.1 用分支倉庫的候選並存安裝，不是原 add-on 的更新 | 主責代理執行，會改狀態的步驟逐步等負責人同意 | 2026-12-22 sbx-haos32（Core 2026.12.2／Supervisor 2026.12.4／HAOS 18.1，沒有升級）：M1 符合預期（05:54）、M2' **PASS**（09:43～09:56）、M3 **PASS**（09:57），非作者驗證 approve_with_notes。執行中容器的 image ID **讀不到**，所以不寫「image ID 等於發佈值」；改記安裝前後讀的 tag digest 與 label revision。plan 的負面測試沒做。細節與清理見下面「結果」 |
| 10 | 補本紀錄的證據（只加紀錄檔的 commit） | 主責 | 2026-12-22 本 commit：只改本檔，在 `eacea6a` 之上；`git diff eacea6a..HEAD --stat` 只有本檔 |
| 11 | 必要檢查（`checks`、`readiness`、`Upgrade comparison / compare`）全綠後合併（merge commit）＝上架商店 | **負責人本人**（[release](release.md)「發版步驟」第 7 點）。負責人若在當則訊息明講「授權合併 Hermes 0.5.1（合併＝發布）」，由主責代按；這是偏離 release.md 第 7 點的一次性做法，用了就在本紀錄寫明授權的訊息與時間 | **待補**（2026-12-22 第 10 步讀回：PR #147 open、仍是草稿、`MERGEABLE`，必要檢查全綠，見第 8 步） |
| 12 | 發佈後讀回：Release `woow_mcp_hermes-v0.5.1`、GHCR label、商店 `woow_mcp_hermes/config.yaml` 0.5.1 | 主責 | **待補** |
| 13 | 合併後的 HAOS 實機驗收：M4（原本的 0.5.0 從商店更新到 0.5.1，更新前備份，再演練還原回 0.5.0；下面「HAOS 驗收計畫」B 段）。結果另開只改文件的 PR 補進本紀錄（像 #141） | 主責代理執行，會改狀態的步驟逐步等負責人同意 | **待補**（合併後）。M4 的對象要從正式商店 Woow_HA_App_Store（slug `1b7b4ce7`）重新裝 `1b7b4ce7_woow_mcp_hermes` 0.5.0：09:45 裝過一份，但照借機線的條件在 09:58 已移除；另在協調檔約時段、借機線同意後才做 |

### HAOS 驗收計畫

- 主機：**sbx-haos32**（`dev-sandbox-ha-haos-disk-1219`；負責人 2026-12-22「全部照建議」同意借用）。Core **2026.12.2**：出處是 2ea1e9c6 線
  2026-12-19 的 Supervisor log，不是這次讀的；M 步驟之前唯讀讀回現況：2026-12-22 05:51:20 與 09:40:51（台北）都是 Core 2026.12.2
  （有 2026.12.3 可升，沒套用）、Supervisor 2026.12.4（healthy）、HAOS 18.1（有 18.3 可升，沒套用）。
  條件：HA Core 要是 `ha_role.py` 審過的版本或已審月份的後續修補版；併入 #148 之後本分支審到 2026.12.3，所以是 **Core 2026.7.2～2026.12.x**。
  原本的條件（2026.7.2～2026.11.x）這台不符，負責人選甲：先開 Core 2026.12 審查 PR（#148：`ha_role.py`、測試、契約表、出處、文件），
  合併成 `fab047f` 之後併進本分支（範圍多這項，版號資料不變），非作者驗收重做（2026-12-22 06:0x approve_with_notes，只有 nit）。選項乙（接受缺口、不做實機矩陣）沒有用。
  `addons/hermes/config.yaml` 是 `options: {}`，`dashboard_url` 只能在管理面板設定；Core 2026.12.x 上 0.5.0 的管理面板拒絕每個請求，
  所以 0.5.0 在這台設定不了 `dashboard_url`（M1 驗的就是這件）。0.5.0 與 Odoo 0.5.3 用的展示機（2026-11-26：Core 2026.7.2、
  Supervisor 2026.11.0、HAOS 18.1）目前狀態不明；ws97、ws5 的測試 HAOS 已在 2026-12-16 刪除。
- 後端：
  - HTTPS 組：拋棄式測試後端，namespace `dev-sandbox-hermes051-https-1222`（woow-k3s，dev-sandbox 契約，到期 2026-12-23 12:00 UTC），
    映像是範本 14 的 `hermes-agent:20261220.2105@sha256:49e96000…`（`hermes --version`：Hermes Agent v0.23.6），只跑 Dashboard（沒有 gateway
    程序），只有測試帳號，密碼只在 0600 檔，不接會員的服務。對外用 Cloudflare quick tunnel，經 HTTPS 的網站根目錄（沒有代理子路徑）；
    網址在 cloudflared 重啟時會換，不寫進本紀錄，用的時候讀當下的。2026-12-22 04:47（台北）讀回：登入回 `{"ok": true}` 並發
    `__Host-hermes_session_at`（Secure、Path=/）；帶登入回應的 cookie jar 讀 `/api/sessions`、`/api/cron/jobs` 都 200；只帶裸的
    `hermes_session_at`（0.5.0 子程式的送法）兩個都 401。非作者驗證通過。
  - 跟正式站拓撲的已知差異：HTTPS 終止在 Cloudflare，Hermes 用 `dashboard.trusted_proxies`（10.42.0.0/16）信任轉送來的
    `X-Forwarded-Proto`，不是 chart 用 pod 內的 nginx 設 `X-Forwarded-Proto`。被測的 v0.23.6 cookie 讀法相同，但拓撲不是逐位元相同。
  - 測試後端沒有 gateway 程序：M2' 的 Gateway 網址填同一台的 Hermes Agent add-on 0.1.18（`http://1b7b4ce7-woow-hermes:8642`），
    API key 是借機線同意後換上的新測試 `api_server_key`（候選的健康檢查會打 `hermes_inspect capabilities`，`:8642/v1/capabilities`
    不帶金鑰回 401，所以一定要填）。M3 的 Gateway 不變。
    到期前沒做完 B 段要延長或重建：**待補**（測試後端到期 2026-12-23 12:00 UTC；sbx-haos32 的 namespace 到期 2026-12-23T11:59:48Z，
    借機線同意借到 2026-12-22 18:00 台北，M4 要另約）。
  - http 組：同一台 HA 上的 Hermes Agent add-on 0.1.18（v0.23.6）用 `http://` 直連。同一台 HA 用 `http://` 直連時新舊版都正常，
    驗不出修補，所以一定要有 HTTPS 那組。
- 為什麼分兩段：商店的 `woow_mcp_hermes/config.yaml` 在升版 PR 合併之前一直是 0.5.0（合併＝上架，`AGENTS.md` 第 2 點），合併前任何已安裝的
  0.5.0 都更新不到 0.5.1。做法照 Odoo 0.5.3（[release-decision-odoo-0.5.3](release-decision-odoo-0.5.3.md)「真實 HAOS：獨立候選的13人驗收」）：
  合併前用分支倉庫裝一個並存的候選；照 EMQX 0.5.1（[release-decision-emqx-0.5.1](release-decision-emqx-0.5.1.md) 第 9 項）與
  [Odoo 0.5.1 上架後從 Store 升級再驗](ha-test-odoo-0.5.1-store.md)：原本的 add-on 從商店更新，合併後另做。
- M2'、M3、M4 都跑 `hermes_session` 列出與 `hermes_cron` 列出（測試後端是新建的，清單可以是空的；要的是正常結果，不是 401）。

  **A 段：合併前**（第 7 步 publish 已把 `ghcr.io/woowtech/amd64-mcp-hermes:0.5.1` 推上 GHCR 之後；第 9 步）

  候選的商店網址是分支倉庫 `https://github.com/WOOWTECH/Woow_ha_mcp_addons#release/hermes-0.5.1-20261222`（`ha store add`，
  [逐步指令](n8n-pilot-commands.md) H1 的同一套指令換網址）。Supervisor 用網址轉小寫後的 sha1 前 8 碼當 repository slug（[guide](guide.md)），
  這個網址是 `8116fcb4`，候選是 `8116fcb4_woow_mcp_hermes`，跟商店的那一份 slug 不同、`/data` 分開，不會碰到原本的安裝。候選是新裝，
  token 與兩條網址在它自己的面板重新設定。

  | # | 狀態 | 預期 |
  |---|---|---|
  | M1 | 既有的 0.5.0（商店安裝；主機上沒有就先從商店裝 0.5.0），Core 2026.12.2 | 管理面板拒絕每個請求（「這個 HA Core 版本尚未審核：2026.12.2」，add-on 紀錄一行），設定不了 `dashboard_url`；MCP 端點照常回應（2026.12 的問題） |
  | M2' | 並存的 0.5.1 候選（分支倉庫）＋ HTTPS v0.23.6 測試後端 | 管理面板接受、`dashboard_url` 設得進去；`hermes_session` 列出、`hermes_cron` 列出都回資料；執行中的映像編號等於發佈值（這一項沒驗到，原因見下面「結果」） |
  | M3 | 同一個候選改成 `http://` 直連同一台 HA 的 Hermes Agent add-on 0.1.18 | `hermes_session` 列出、`hermes_cron` 列出都回資料（回歸） |

  401 不在 HAOS 上重現（0.5.0 在 Core 2026.12.2 設定不了 Dashboard）：重現用測試後端的裸 cookie 對照（上面「後端」：只帶
  `hermes_session_at` → 401，帶登入回應的 cookie jar → 200），加上 PaaS 正式站 2026-12-21 會員服務的 401 與換映像後歸零（「為什麼發這一版」）。

  M3 之後停止並移除候選，再移除它的商店網址（`ha store delete 8116fcb4`），清理寫進結果。分支在合併前不能刪（候選從它安裝）。
  可選：照火車 B 做一次商店升級乾跑（[release-decision-hermes-0.5.0](release-decision-hermes-0.5.0.md) 第 6 項：這次是 0.5.0 → 候選映像，
  兩個 phase 都撐過 60 秒、不退出、不重啟）。

  **B 段：合併後**（第 12 步讀回商店已是 0.5.1 之後；第 13 步）

  | # | 狀態 | 預期 |
  |---|---|---|
  | M4 | M1 那個原本的 0.5.0（Core 2026.12.2，面板拒絕）：先做 add-on 備份，再從商店按「更新」到 0.5.1，在面板設定 HTTPS 測試後端；之後用剛才的備份還原回 0.5.0 一次，再更新回 0.5.1 | 備份存在；更新後面板接受，token、兩條網址、政策不變，設定後 `hermes_session`、`hermes_cron` 列出都回資料；還原後回到 0.5.0 的行為（面板拒絕、MCP 端點照常，資料回到備份當時）；再更新後面板又接受 |

  B 段在上架之後才做。失敗時商店不能退版，修正是發 0.5.2；已更新的使用者用更新前的備份回到 0.5.0。

- 另外記錄：故意填 `http://`、但 Hermes 看到 HTTPS 時的錯誤訊息；Dashboard 登入次數不超過限流（每來源每分鐘 10 次，候選與原本的 add-on
  接同一個 Dashboard 時共用）；add-on log 沒有 cookie 或密碼；驗收主機的 Core 版本。
- 結果（A 段，2026-12-22，sbx-haos32；原始證據在 repo 外，本檔只記無憑證摘要；兩輪都有非作者驗證，approve_with_notes）：
  - 主機：Core 2026.12.2、Supervisor 2026.12.4（healthy）、HAOS 18.1，05:51:20 與 09:40:51 讀，整段沒有升級。
  - M1（05:54，符合預期）：0.5.0 經 Ingress 由 HA 管理員開面板，`GET /` 403「這個 HA Core 版本尚未審核：2026.12.2」，`/api/bootstrap` 403
    `core_version_unreviewed`，add-on 紀錄一行（reviewed: 2026.7.2 to 2026.11.3）。這份 0.5.0 是從原始碼倉庫 `#claude-delivery`（slug
    `1ee8889c`）裝的，不是正式商店 `1b7b4ce7`；面板拒絕的行為不受影響，但 M4 要用正式商店那份（第 13 步）。
  - M2'（**PASS**）：候選 `8116fcb4_woow_mcp_hermes` 0.5.1 從分支倉庫裝，Supervisor 09:42:11 拉 `amd64-mcp-hermes:0.5.1`、09:42:19 裝好。
    面板 `GET /` 200，`/api/bootstrap` 帶 `X-MCP-Profile: default` 200（product hermes、11 個工具）；設定 Gateway（Agent 0.1.18 的 8642）與
    HTTPS v0.23.6 測試後端 `PUT api/backend` 200、`backend/test` 200 `reachable`。從 HA 內部用 Bearer 打 `/mcp`：initialize 200
    （woow-mcp-hermes 0.5.1）、`hermes_session` list 200 `isError=false`（`{total, sessions[]}`，0 筆）、`hermes_cron` list 200 `isError=false`
    （`{total, jobs[]}`，0 筆）；不帶 Bearer 401。測試後端是新建的，清單是空的。
  - M3（**PASS**）：同一個候選改 `http://1b7b4ce7-woow-hermes:9119`（Agent 0.1.18 直連），`PUT` 200、`backend/test` 200；`hermes_session` list
    200 `isError=false`、5 筆（借機線原本的 session，只記數量）；`hermes_cron` list 200 `isError=false`、0 筆；不帶 Bearer 401。
  - 映像：tag `0.5.1` 的 manifest digest 安裝前（09:3x）與安裝後（01:42:49Z）用 crane 讀都是 `sha256:a7e94462…`（evidence 只留安裝後那一次；
    非作者另外讀也一樣），label revision `eacea6a`、created 2026-12-22T01:07:24Z。**執行中容器的 image ID 讀不到**（Supervisor 的 add-on
    info `image` 是 null，`core_ssh` 裡沒有 docker CLI 或 socket，保護模式沒關），所以 M2' 預期的「執行中的映像編號等於發佈值」沒有驗到，
    證據只是 tag digest 前後一致加上 Supervisor 的拉取紀錄。
  - 沒做：故意填 `http://`、但 Hermes 看到 HTTPS 時的錯誤訊息（plan 的負面測試）；Dashboard 登入次數對限流的記錄。
  - add-on log（候選與 Agent）用腳本掃秘密值、session cookie、Bearer：0 命中。
  - 清理（09:57～09:59）：候選 `8116fcb4_woow_mcp_hermes` 解除安裝、倉庫 `8116fcb4` 刪除；暫裝的 `core_ssh` 解除安裝；上一輪的
    `1ee8889c_woow_mcp_hermes` 與倉庫 `1ee8889c` 刪除；正式商店裝的 `1b7b4ce7_woow_mcp_hermes` 0.5.0 也照借機線條件移除。HA refresh token
    撤銷、port-forward 停止。留在主機上的：Hermes Agent add-on 0.1.18，`dashboard_password` 與 `api_server_key` 換成本線的測試值（借機線同意，
    改了兩次各重啟一次）。
  - 測試主機上的變更（借機線 2ea1e9c6）：05:4x 那一輪主責的子代理沒先問就把借機線的 Hermes Agent add-on 原地從 0.1.16 更新到 0.1.18
    （更新前有 add-on 備份 `dfdb5b11`），也把那台 Agent 的 Dashboard 帳密與 API key 複製到本機；複製的檔已 shred，兩件都在協調檔揭露。
    借機線決定保留 0.1.18、`dfdb5b11` 不刪，並同意之後的 `core_ssh` 暫裝與換測試值。本檔不含任何秘密。

## 已發佈映像與證據（2026-12-22 核對）

- 執行：[run 50933647415](https://github.com/WOOWTECH/Woow_ha_mcp_addons/actions/runs/50933647415)，attempt 1，`completed`／`success`，
  publish job 2026-12-22T01:20:41Z 完成。
- source SHA：`eacea6a064725229e4f271480acef7b3e5a86126`。
- manifest digest：`sha256:a7e944620c125534b154f5bed1a3996002cf4fadb43b291e615c79250e2a4cf2`（`ghcr.io/woowtech/amd64-mcp-hermes:0.5.1`，匿名拉取 200）。
- image ID / config digest：`sha256:73e66f3cc041fb58bfb13f39002574437e3c8200ba4188de66f923d57621f094`（candidate subject、J1900、handoff、published
  provenance 都是這個值；16 層 diff_ids 在 candidate 與 handoff 相同）。
- 候選 `image.tar` SHA-256：`948cd8ca6139f6f0c707766a663793f0da75d124f3f27d143312b49b9571f0c8`（candidate subject）。publish 的 handoff
  archive（223,416,320 bytes）SHA-256：`c111e500b24280e4fa8a137d1cf06d8c4b71d93c3b6b98aa46c21a72fd88ab8b`，同一個 image ID，沒有重建。
- J1900：qemu-user-static `1:8.2.2+ds-0ubuntu1.20`（`qemu-x86_64 version 8.2.2`），`-cpu Nehalem`、`--network none`、唯讀；core venv
  80 個模組列出、79 個原生與 QEMU 都能匯入，child venv（`apps/hermes/.venv`）82 個列出、81 個通過，兩邊都只沿用既有的 `_tkinter`
  例外（沒有 libtk），smoke 通過，`passed: true`。這不是實體 J1900 驗收。
- Docker／Buildx 版本：GitHub 託管 Ubuntu 24.04.5（runner image `20261129.29.1`），Docker client／server 28.0.4（API 1.48）、containerd v2.4.2、
  runc 1.5.3，classic image store、overlay2；Buildx v0.39.1。candidate 與 publish 兩個 job 相同。
- Scanner：Gitleaks 8.28.0、Syft 1.54.0、Grype 0.120.0（同 `packaging/scanner-pins.json`）。
- 證據 artifact：published-evidence `17499676352`（`published-evidence-hermes-0.5.1-eacea6a…`，2,009,879 bytes，zip SHA-256
  `bedc5adf06b76e671df47a1b26f136ad411fc44c91ab4dba5099671205a44218`，下載後核對等於 API 的 digest），到期 2027-03-22T00:18:21Z，到期前另存。
  內含 candidate／published provenance、SBOM、scan summary、J1900、hosted-runner、handoff 與 approval 收據；是 **unsigned protected-workflow
  receipt，不是 signed attestation 或 SLSA 認證**。本機沒有跑 `supply_chain.verify_bundle`。candidate-evidence `17498476951`（2,005,443 bytes，
  SHA-256 `8d04eab7a0431a84d20af8e54294ea590fc0550ea32000d0bdafd2da7bd3d8cb`）同樣到期 2027-03-22。
- run 50914414177（`64e6ae4`）沒有任何 artifact，沒推、沒燒版號；沒有重跑。

## 起草時的關卡

1. **#146 先合併**：已完成（2026-12-21，`bcc167b`），版號 commit 已 rebase 到它上面。
2. **CVE 政策**：candidate 用建置當下的 Grype 資料庫。12-02 以後 Debian 或 Python 基底若有新的、已有修補的 High 漏洞，candidate 會停在
   `cve-policy / cve-blocked`（Odoo 0.5.3 第一次就是這樣）：照 `docs/provenance/ha-os-security-20261202.md` 的做法加 `os_security_upgrades`
   釘版，換新 head 重來；推送前失敗不燒版號，也不准放寬政策。**2026-12-21 真的發生了**（run 50914414177）：照這個做法加了 util-linux、glibc、
   shadow 的 12 包釘版（`docs/provenance/ha-os-security-20261222.md`）。
3. **公開範圍**：repo 是 public。分支推上去就公開（修補內容本來就在 #146）；candidate 的 `image.tar` artifact 在負責人批准**之前**就能被任何登入
   GitHub 的人下載（留 3 天）。推 GHCR 只在批准之後。
4. **HA Core**：管理員驗證原本只審到 2026.11.3（加已審查月份的後續修補版）；驗收主機 sbx-haos32 是 Core 2026.12.2，負責人選甲：
   #148 審過 2026.12.0～2026.12.3（`fab047f`），已用合併 commit `ffe2d85` 併進本分支。MCP 端點本來就不受影響。
5. **Release train**：清冊 `woow-versions.yaml` 的 `mcp-hermes` 目標仍是 `6b8abf82…`（10-24），#146 的 wvt 檢查已警告
   `ff8d022e5cea 不是清冊目標或任何已知版本`；現在沒有 hard rule，只是警告。清冊改目標（`ff8d022e…`＝woow-mcp-server `f8ef747a`）是
   Gitea woow-release-train 的 PR，人工合併。

## 已知限制（不擋這一版）

- **0.5.1 以外已發佈的映像仍拒絕 HA Core 2026.12**：Hermes 0.5.0 與更早，以及其他產品目前已發佈的映像，在 Core 2026.12.x 上管理面板
  拒絕每個請求，到各自的下一版才接受；MCP 端點不受影響。Core 2026.12 上的 Hermes 使用者要先更新到 0.5.1 才能用面板。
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
- 2026-12-22 合併 commit `ffe2d85`（併入 `fab047f`）加發版文字之後，同一個 worktree 與 venv 重跑；對照組是 `fab047f` 的拋棄式 worktree（同一個 venv）：
  `validate.py` PASS（exit 0）；`ledger_precheck.py --base origin/claude-delivery --json` exit 0、`ok: true`、0 漂移（merge base `fab047f`）；
  packaging 的 `test_validate` 29、`test_release` 8、`test_release_gate` 12、`test_environment_gate` 9 各 exit 0（對照組相同）；
  `test_product_ha_role` 122、`test_output_schemas` 189、`test_ledger_precheck` 8 過；`test_ha_role` 404 過、2 個失敗
  （`test_credentials_and_peer_listener_separation`、`test_real_n8n_executable_tcp_uses_production_factory`：本機沒裝釘住的 n8n 執行環境，已知）；
  `test_declared_schemas` 36 過、7 個失敗與 14 個錯誤（要 `apps/odoo/.venv`，這個 worktree 沒有各產品的 venv）。失敗與錯誤的清單和對照組逐項相同，
  都是環境造成的。沒有測試讀 add-on 的 CHANGELOG 或 DOCS 內文（`validate.py` 只查檔案存在且大於 150 位元組；`test_declared_schemas` 只在註解提到）。
- 沒有在本機跑：完整 `packaging/unit.sh`（面板建置、瀏覽器、要 root 的測試）、Grype、HAOS 實機。
- 2026-12-22 CVE 修補 commit（run 50914414177 之後），同一個 worktree 與 venv；對照組是 `64e6ae4` 的拋棄式 worktree（同一個 venv）：
  `validate.py` PASS（exit 0）；`ledger_precheck.py --base origin/claude-delivery --json` exit 0、`ok: true`、三本帳本 0 漂移、沒有未列管的 runtime 變更；
  packaging 的 `test_supply_chain`、`test_validate`、`test_release`、`test_release_gate`、`test_environment_gate`、`test_supply_chain_diagnostics`、
  `test_context_closure`（系統 Python 3.11.2 的 unittest）93 項 OK（對照組 92 項 OK；多的一項是新的來源回歸，它在 `64e6ae4` 的輸入上失敗）；
  `test_output_schemas` 189 過；讀 Dockerfile 的一組（`test_upgrade_zero_rewrite`、`test_real_products`、`test_backend_loopback`、`test_boundary`、
  `test_emqx_child_gate`、四個 `test_n8n_*`、`test_migration_preview`，加 `test_output_schemas`、`test_ledger_precheck`）544 過、179 失敗，
  失敗清單和對照組逐項相同（本機沒有各產品釘住的子程式環境與 n8n 執行環境、對應的逾時），都是環境造成的。沒有建映像（pi1 沒有 Docker）。
- 2026-12-22 證據 commit（第 10 步，只改本紀錄），同一個 worktree：`validate.py` PASS（exit 0）；`ledger_precheck.py --base origin/claude-delivery --json`
  exit 0、`ok: true`、三本帳本 0 漂移、沒有未列管的 runtime 變更（merge base `fab047f`，執行前 fetch 過 `origin/claude-delivery`）。
