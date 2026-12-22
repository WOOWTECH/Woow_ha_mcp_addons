# WOOW HA MCP Add-ons（已公開發佈）

七個啟用的商店產品：Odoo、n8n、Hermes、EMQX、LiteLLM、Nextcloud、Headscale。**歷史版本 0.3.3：六支 canonical 映像已完成驗收、掃描與公開發布**，包含 n8n 全部 28 個工具的有效 `output` 參數正規化、六個混合工具的 selector 保護，以及 versions/test 的 `exposeToMcp` 既有 updater 有效權限檢查。新增 `conditional_writes` capability metadata，保持 28 個工具、33 個寫入 grants、schema 4 與完整功能預設；不變更 dependency／child pins 或 UI 原始碼。正常 stable Release／Store 與正式 HAOS 升級分別驗證，不由映像發布推定完成。見 [0.3.3 發布證據與驗收邊界](docs/operations/release-decision-0.3.3.md)、[不可變映像紀錄](docs/provenance/release-0.3.3-images.json)。

**Odoo 0.5.3 候選版**：最多 20 個帳號（預設＋19）；其他產品配額不變。現行記憶體准入需要至少 4,591 MiB，請先在 5 GiB 以上驗證；尚待容器／HA 驗收及正式發佈，見 [Odoo DOCS](addons/odoo/DOCS.md#多帳號051-起)。

**Hermes 0.5.1 候選版**（2026-12-21 準備，映像尚未建置）：修正 Hermes Agent Dashboard v0.23.6 經 HTTPS 時，登入成功後 Dashboard 工具仍回 401；子程式改成照登入回應發的 session cookie（`__Host-`／`__Secure-hermes_session_at`）原樣送回（woow-mcp-server #165，PR #146）。v0.22.5 與 `http://` 直連不受影響；`dashboard_url` 要用 Hermes 看到的 scheme（填 `http://`、但 Hermes 經代理看到 HTTPS 時 0.5.1 會回 401，請改填 `https://`）。同一版的管理面板也開始接受 HA Core 2026.12.0–2026.12.3（2026-12-22 審查，PR #148；2026.12.4 起照已審查月份的規則放行），是第一個認得 2026.12 的映像。已安裝的要自己按「更新」。其他產品版號不變，見 [Hermes CHANGELOG](addons/hermes/CHANGELOG.md)。

**Odoo 0.5.1** 是多帳號首發（R1）：Odoo 開通多帳號（預設帳號＋最多 5 個額外帳號，每個帳號一組後端、一把權杖與兩條網址、一份工具政策、一個子程式；只看權杖決定是哪個帳號），其他產品維持沒開通。既有安裝升級後原本的網址、權杖、設定都不變，仍看得到的改變見 [Odoo CHANGELOG](addons/odoo/CHANGELOG.md) 與 [upgrade-notes.yaml](upgrade-notes.yaml)。0.5.0 推上 GHCR 但從未上架，0.5.1 是第一個上架的多帳號版（2026-11-24 上架）；映像由 GitHub 託管的發版流程建置並驗收，已發佈的 digest 與展示機驗收結果見 [0.5.1 發佈紀錄](docs/operations/release-decision-odoo-0.5.1.md)。

**LiteLLM、Nextcloud、EMQX 0.5.0**（多帳號第一批 train A）：這三個產品開通多帳號（預設帳號＋最多 3 個額外帳號，每個帳號一組後端、一把權杖與兩條網址、一份工具政策、一個子程式；只看權杖決定是哪個帳號），Hermes、Headscale、n8n 維持沒開通。既有安裝升級後原本的網址、權杖、設定都不變，仍看得到的改變見各產品的 [LiteLLM](addons/litellm/CHANGELOG.md)、[Nextcloud](addons/nextcloud/CHANGELOG.md)、[EMQX](addons/emqx/CHANGELOG.md) CHANGELOG 與 [upgrade-notes.yaml](upgrade-notes.yaml)。三個映像由 GitHub 託管的發版流程建置並驗收，已發佈的 digest 與展示機真後端驗收結果見 [LiteLLM](docs/operations/release-decision-litellm-0.5.0.md)、[Nextcloud](docs/operations/release-decision-nextcloud-0.5.0.md)、[EMQX](docs/operations/release-decision-emqx-0.5.0.md) 發佈紀錄。

**Hermes、n8n、Headscale 0.5.0**（多帳號第二批 train B，2026-11-25 準備，尚未發佈）：這三個產品開通多帳號（Hermes 與 Headscale 是預設帳號＋最多 3 個額外帳號，n8n 是預設帳號＋最多 2 個額外帳號，每個帳號一組後端、一把權杖與兩條網址、一份工具政策、一個子程式；只看權杖決定是哪個帳號），七個商店產品只剩 OpenDesign（商店停用）不開放。既有安裝升級後原本的網址、權杖、設定都不變，仍看得到的改變見各產品的 [Hermes](addons/hermes/CHANGELOG.md)、[n8n](addons/n8n/CHANGELOG.md)、[Headscale](addons/headscale/CHANGELOG.md) CHANGELOG 與 [upgrade-notes.yaml](upgrade-notes.yaml)；三個產品都另外帶出 PaaS #161 的重複 JSON-RPC id 防護（同一個 session 內進行中的請求重複用同一個 id 會被拒，不受多帳號開關管），Headscale 另外有：面板不再顯示現有權杖（要取得就重新產生）、新帳號預設不能用 `headscale_api_keys` 的建立、作廢與刪除、子程式只認自己帳號的 child token。這一版建在 2026-11-25 的維修版（下一段）之上，維修版要先合併。映像尚未建置；發佈紀錄（草稿）見 [Hermes](docs/operations/release-decision-hermes-0.5.0.md)、[n8n](docs/operations/release-decision-n8n-0.5.0.md)、[Headscale](docs/operations/release-decision-headscale-0.5.0.md)。

Headscale 0.4.19 已有 Stable Release 並進入商店（2026-11-18）：主因是管理面板接受 HA Core 2026.11.2（0.4.18 只認到 2026.11.1），並帶出 0.4.18 之後合併、不受多帳號開關管的共用變更（見 [CHANGELOG](CHANGELOG.md)）；發佈紀錄見 [Headscale 0.4.19 發佈紀錄](docs/operations/release-decision-headscale-0.4.19.md)，0.4.18 見 [Headscale 0.4.18 發佈紀錄](docs/operations/release-decision-headscale-0.4.18.md)。其他產品的版號各自獨立。

**2026-11-25 的維修版**（Odoo 0.5.2、EMQX／LiteLLM／Nextcloud 0.5.1、n8n／Hermes 0.4.15、Headscale 0.4.20；OpenDesign 只升來源版本到 0.4.15）：主因是管理面板接受 HA Core 2026.11.3，並自動放行已審查月份的後續修補版（這些產品的前一版只認到 2026.11.2，在 Core 2026.11.3 上管理面板拒絕每個請求，MCP 端點不受影響）；另外帶出：面板把代理（例如 Cloudflare）改成的弱 ETag 當成同一個版本（Odoo、EMQX、LiteLLM、Nextcloud：經 Cloudflare 開 HA 時，「瀏覽器來源檢查」卡片原本不能儲存）、EMQX `emqx_list_topics` 的說明對齊 PaaS #160、EMQX 與 Nextcloud 的 DOCS 補上實測的限制，以及 n8n、Hermes、Headscale 的還原後開機守門與面板還原提示（見 [CHANGELOG](CHANGELOG.md)）。映像由 GitHub 託管機器的發版流程建置並驗收；已發佈的 digest 與展示機驗收結果見各產品的發佈紀錄：[Odoo 0.5.2](docs/operations/release-decision-odoo-0.5.2.md)、[EMQX 0.5.1](docs/operations/release-decision-emqx-0.5.1.md)、[LiteLLM 0.5.1](docs/operations/release-decision-litellm-0.5.1.md)、[Nextcloud 0.5.1](docs/operations/release-decision-nextcloud-0.5.1.md)、[n8n 0.4.15](docs/operations/release-decision-n8n-0.4.15.md)、[Hermes 0.4.15](docs/operations/release-decision-hermes-0.4.15.md)、[Headscale 0.4.20](docs/operations/release-decision-headscale-0.4.20.md)。

**0.4.14**（Odoo、n8n、Hermes、EMQX、LiteLLM、Nextcloud，2026-11-18 合併）是維修版：主因是管理面板接受 HA Core 2026.11.0、2026.11.1、2026.11.2（這六支的 0.4.13 在 Core 2026.11.x 上管理面板拒絕每個請求，MCP 端點不受影響），並帶出 0.4.13 之後合併、不受多帳號開關管的變更（見 [CHANGELOG](CHANGELOG.md)）；OpenDesign 只升來源版本，Headscale 走自己的版號線（0.4.19 見上一段）。六個映像由 GitHub 託管機器的發版流程建置、驗收並推上 GHCR，匿名驗證每一層（2026-11-18），見 [0.4.14 發佈紀錄](docs/operations/release-decision-0.4.14.md)。0.4.13 的內容：整合 PR #73–#75 的網址路徑參數與存檔檢查、Nextcloud ETag 修正及管理畫面提示；六個啟用產品映像已發佈並驗證，見 [0.4.13 發佈決策](docs/operations/release-decision-0.4.13.md)。0.4.12 的內容：在 0.4.11 之上加入 PR #65–#70（Odoo 就緒探測分辨憑證被拒、工具呼叫等候 30 秒、未審查方法關閉時審過的讀取照常執行；n8n 改用釘住的原生 better-sqlite3，搜尋與 PaaS 一致；Hermes 拒絕雲端 metadata 網址的文字與 PaaS 相同；請求路徑可帶字面 `%`），各 add-on 的 DOCS 說明只發佈工具；六個映像已發佈並驗證，見 [0.4.12 發佈決策](docs/operations/release-decision-0.4.12.md)。0.4.11 的內容：在 0.4.10 之上加入 PR #58（Hermes 錯誤統一為 `CODE: text`）、PR #59（拿掉「實驗性」標籤，`stage: stable`）與 `apt`／`libapt-pkg6.0` 2.6.2 安全更新（CVE-2026-109518）；六個映像已發佈並驗證，見 [0.4.11 發佈決策](docs/operations/release-decision-0.4.11.md)。0.4.10 的內容：已合併的 PR #46 讓 Odoo 讀取錯誤不再偽裝成「成功、零筆」，並對 `search_records`／`read_record` 的成功結果加上預設 2 MiB 上限；PR #48、#49、#50 分別補 Odoo 41、n8n 2、Hermes 11 份對外輸出 schema。受保護基底 `fb3f94c`（#56，第一父提交為 #55 的 `4f034246`）包含 #54 的 EMQX 錯誤封裝與 39 份輸出 schema、Hermes dashboard 故障指引、#55 的 Nextcloud 安全錯誤類別與 redirect Location 隱藏，以及 #56 的 Odoo 唯讀 XML-RPC 有限斷線重試與保留的安全錯誤類別；寫入仍只嘗試一次。#57 讓 Hermes Dashboard 錯誤只回固定公開類別、拒絕格式錯誤／過深／非物件的回應，結果不明的 cron 建立只送一次 POST；n8n lockfile 的 `follow-redirects` 升到 1.16.2（GHSA-mrwp-f3q8-3g9p）。總計 136 份精確輸出 schema pin，工具名稱、輸入格式及授權不變。七份版本資訊同步，六個啟用產品（Odoo、n8n、Hermes、EMQX、LiteLLM、Nextcloud）的精確來源映像（來源 `78a4e69`）已發布，完成 P1–P5、匿名及遠端完整層驗證；Stable Release／Store 同步由正常合併後流程另驗，HAOS 實測另行驗收。OpenDesign 維持停用，僅同步來源版本。見 [0.4.10 發布決策](docs/operations/release-decision-0.4.10.md) 與 [不可變映像紀錄](docs/provenance/release-0.4.10-images.json)。[0.4.9 發布證據](docs/operations/release-decision-0.4.9.md) 保留為歷史紀錄。

**0.4.3（與 PaaS 一致）**：舊版安裝（state schema 1/2/3，0.1.x 寫的）升級後**第一次啟動就一次性全開**，MCP 不再停在 503 等管理員確認；同一次原子寫入加上標記 `owner_defaults_20261025`，舊設定的限制存成 `/data/mcp/owner-defaults-20261025-recovery.json`。管理面板改成事後通知（只在管理面板與 add-on log 的一行，升級後請打開管理面板查看）：顯示「已於 <時間> 自動套用預設全開」與升級前後差異，可選「還原升級前的限制」（忠實還原：舊設定停用的工具再停用；寫入只保留舊設定授權過的，其他寫入連同新版才有的寫入操作都取消，與 0.1.x 實際能做的相同；新版才有的工具不會被停用（讀取照常可用），不再出現「全部停用」）或「保持全開，不再提示」。已是 schema 4 的設定（新安裝、0.2.0 之後、或在 0.3.0–0.4.1 升級頁確認過的）一律不動；讀不到或壞掉的設定照舊 fail-safe（不遷移、不覆寫，add-on 停止並在 log 說明）。0.4.3 的映像與正式發版須通過精確映像及商店閘；細節見 [legacy migration](docs/operations/legacy-migration.md)、[CHANGELOG](CHANGELOG.md) 與 [upgrade-notes.yaml](upgrade-notes.yaml)。

**0.3.4** 六支 canonical 映像已完成驗收與公開發布，六個 stable Release 於 2026-10-24 發布（MCP Python SDK 1.30.0、FastMCP 3.4.11、n8n-mcp 2.96.2、Node 22.23.4、Hermes 拒絕 loopback MCP server 網址）；見 [0.3.4 發布證據](docs/operations/release-decision-0.3.4.md)與[不可變映像紀錄](docs/provenance/release-0.3.4-images.json)。

先前 **0.3.1** 六支 canonical 映像已完成驗收與公開發布；[0.3.1 發布證據](docs/operations/release-decision-0.3.1.md)與[不可變映像紀錄](docs/provenance/release-0.3.1-images.json)保留。各版 stable Release 與 Store 更新仍依正常受保護合併流程驗證，不由映像發布宣稱後續流程已完成。指定正式 Hermes 預計由 0.3.0 直接升級至 0.3.3，屆時建立新備份並驗證實際映像；不宣稱 0.3.1 正式 HAOS 升級。OpenDesign 原始碼保留、商店維持停用，本次不建置或發布它的映像。

**版本隔離：** 0.3.2 已由獨立的 dependency-update [PR17](https://github.com/WOOWTECH/Woow_ha_mcp_addons/pull/17) 保留；本次有限授權修正改用 0.3.3，避免不同 source 共用映像 tag。我們未發布的 0.3.2 候選已被取代，不合併 PR17 的 dependency 更新；0.3.1 歷史證據保持不變。

**Odoo Manage 已於 2026-10-06 下架封存**：0.1.4 是最後一版，0.1.5 起不在商店，也不再建置或發佈。已安裝的仍以 0.1.4 執行，但不會再有更新或安全修正；它的設定保有 Odoo API key，並有 `homeassistant_api` 權限，建議改用 Woow Odoo MCP Server 後移除。Woow Odoo MCP Server 是不同的 MCP server（工具與設定不同，要另設後端、endpoint 與 token）。已發佈的 0.1.0–0.1.4 映像保留，舊備份仍可還原。步驟見[更新、備份與回復](docs/operations/update-backup-rollback.md)；原始碼保留在 `apps/odoo-manage`。
僅以 **amd64 / Supervisor 2026.09.3** 為封裝目標；不是 Core 最低版本。

**管理面板支援的 Core 版本**：只在該版 add-on 審查過的 HA Core 版本運作（0.1.6–0.1.8：2026.7.2–2026.9.4 與 2026.10.0；0.1.9 起再加 2026.10.1；0.4.2 起再加 2026.10.2–2026.10.4；Headscale 0.4.14 再加 2026.11.0–2026.11.1、0.4.19 起再加 2026.11.2，Odoo、n8n、Hermes、EMQX、LiteLLM、Nextcloud 0.4.14 起加 2026.11.0–2026.11.2；2026-11-25 的維修版（Odoo 0.5.2、EMQX／LiteLLM／Nextcloud 0.5.1、n8n／Hermes 0.4.15、Headscale 0.4.20；OpenDesign 的來源版本 0.4.15）起再加 2026.11.3（Hermes、n8n、Headscale 的 0.5.0 建在維修版之上，同樣認得）；Hermes 0.5.1（候選，還沒發布）起再加 2026.12.0–2026.12.3（2026-12-22 審查，新月份；其他產品要等各自的下一版）；0.1.5 及更早只有 2026.7.2）。目前已發布的映像（0.5.1 以外）都還不認得 2026.12.x（新月份），在 Core 2026.12.x 上管理面板拒絕每個請求，MCP 端點不受影響。這六支的 0.4.13 映像只支援到 2026.10.4，Headscale 0.4.18 只支援到 2026.11.1，維修版之前最新的映像（Odoo 0.5.1、EMQX／LiteLLM／Nextcloud 0.5.0、n8n／Hermes 0.4.14、Headscale 0.4.19）只支援到 2026.11.2；
**從上面 2026-11-25 的維修版起，已審查月份的後續修補版自動放行**（負責人 2026-11-25 決定：審過 2026.11 就放行 2026.11.x，新月份仍要先審）：版本字串要剛好是 `年.月.修補`（月份與修補號不補零，不接受前後空白、`v` 開頭、beta／rc／dev 或第四段），該年該月已有審過的版本，而且修補號大於該月審過的最大修補號（例如審過 2026.11.3 之後，2026.11.4 起放行；審過 2026.12.3 的版本（Hermes 0.5.1 起）上，2026.12.4 起放行；2026.7.0 與 2026.7.1 比審過的最早版本 2026.7.2 更早，不放行）；放行的版本沒有逐版審查，add-on 紀錄每個版本記一行，之後的 add-on 版本再補審並列入清單；最壞情況、偵測與回復見 [審查紀錄](docs/ha-role-core-contract.md)。
其他版本（新的月份、預覽版、其他格式）整個管理面板都回 403；0.4.1 以前看起來和「不是管理員」完全一樣（add-on 紀錄也沒有訊息），0.4.2 起管理面板改顯示「這個 HA Core 版本尚未審核：<版本>」，add-on 紀錄也記一行同樣的說明（不含權杖）；
MCP 端點（Bearer token）不經這項檢查，不受影響。新月份的 Core 版本要等 add-on 發新版才支援（同月份的後續修補版不用等），升級 Core 前請先對照這份清單。
Kubernetes MCP 與 Vibe Kanban 不在範圍。

**目前狀態與限制：**

- 七個原始碼產品（其中六個 Store 啟用；見 `packaging/inputs.json`）各有 runtime（封存的 Odoo Manage 原始碼也還在）。**0.2.1 起完整版**（負責人 2026-10-15 決定）：七支開放子程序的全部工具，合計 183 個，與原始 MCP server 及 PaaS woow-mcp-server 一致；全部工具與寫入預設開啟；schema 1/2/3 的升級在 0.3.0–0.4.1 要先由 HA 管理員確認預選 `all_on`（或明確選 `preserve`），下一版起改成第一次啟動自動全開、事後可選還原（見上）；新安裝與 schema 4 的正常啟動不變，管理面板可逐一停用或取消寫入。**網址（權杖）＝完整後端權限**，後端帳號權限要設對，見 [寫入預設開啟](docs/operations/guide.md#寫入預設開啟)。0.2.2 起後端還沒設定或連不上時 client（含 Claude.ai 連接器）照樣能連線並列出全部工具，呼叫工具回錯誤說明原因（[client 文件](docs/operations/clients.md#token-事件與故障)）。逐名對照見 [工具表](docs/tool-surface.md)，轉送規則與保留的安全層見 [工具範圍](docs/tool-expansion.md)。
- 七支（odoo、n8n、hermes、opendesign、emqx、litellm、nextcloud）的顯示名稱是「Woow ○○ MCP Server」，圖示與所連接的軟體相同（來源見 [圖示來源](docs/provenance/icons.md)）。兩種安裝來源內容相同：本 repository 的 HA 商店，以及 2026-10-09 起的 [WOOW HA App Store](https://github.com/WOOWTECH/Woow_HA_App_Store)（含 ha-rebrand 的 Local Download）。兩個商店的同名 add-on 在 HA 裡是不同的 add-on（slug 前綴不同，設定與資料不互通），同一台 HA 只裝其中一個來源的。映像已公開、可匿名拉取。0.1.1–0.1.7 每版都在測試 HA 回歸（[0.1.7 紀錄](docs/operations/ha-test-0.1.7.md)，含 Nextcloud 第一次實機；之前各版見同目錄 `ha-test-0.1.*.md`）：映像身分、管理面板權限、token、五支真後端的讀取冒煙與拒寫、後端斷線、重啟、升版；LiteLLM 沒有後端，工具未測（只測了未設定後端時的拒絕與錯誤碼，見 [client 文件](docs/operations/clients.md)）。真實 MCP client（同 HA Pi／Omnigent／Hermes、LAN client、AI client）、授權寫入、n8n 以外六支的備份還原、版本回退與 aarch64 尚未驗收。
- **AI client 相容性**：0.1.5 經 OpenRouter 實測，Claude、GPT 拒收 n8n、Odoo、Hermes 的工具清單（7 個工具的 `inputSchema` 頂層有 `oneOf`／`allOf`，整個請求 HTTP 400）。0.1.6 已修正：這 7 個工具宣告的 schema 頂層改成單純的 object（驗證不變），2026-10-07 以同樣五個模型複驗六支全部接受（30/30；0.1.7 新增的 Nextcloud 沒有做這項測試）；直連 API 與實際 client 仍未測。詳見 [client 文件](docs/operations/clients.md)。
- **HA 管理權限**：七支都有 `homeassistant_api: true`（n8n 自 0.1.0、其他五支自 0.1.1 起，負責人核准；Nextcloud 於 2026-10-08 核准，0.1.7 起），用來確認管理面板的使用者是 HA owner 或系統管理員；測試 HA 上 owner 可用、一般使用者 403（0.1.1–0.1.6 每版實測；Nextcloud 尚未在 HA 實測）。`panel_admin` 不是授權。
- 此例外授予**廣泛 Core 管理能力**（含使用者管理及可能間接 Supervisor／host 影響），不是可強制的唯讀角色權限；不代表批准所有 HA 變更。`hassio_api/auth_api` 仍 false、Supervisor role 預設、protection mode 不變，無新增 host 權限。
- 核准 verifier 契約：固定 `ws://supervisor/core/websocket`／`config/auth/list`，只用各支管理程序的 runtime token（child 不繼承）；敏感操作前 fresh role query、無正向快取，缺失／降權／停權／timeout／錯誤一律 fail closed。provider 與 token 傳遞在 0.1.1 經獨立 SPEC＋安全審（[0.1.1 發佈紀錄](docs/operations/release-decision-0.1.1.md)）；登入後即時降權與瀏覽器 UI 只在本地以 owned fake WS／test-only Ingress 驗證，未在真 HA 測；不可注入 trust bypass。
- 0.1.0–0.4.13（Headscale 到 0.4.18）依負責人的公開決定發佈（[release-decision-2026-10-05](docs/operations/release-decision-2026-10-05.md)）：每版映像在私有 builder 通過 container 與 supply-chain gate 後，推送同一個已測 image ID（不重建），沒有經過 `public-release` workflow。2026-11-17 起改由 `.github/workflows/release.yaml` 在 GitHub 託管機器建置、驗收、推送，負責人在 `public-release` environment 批准（[發版流程](docs/operations/release.md)）。`RELEASE-GATES.json` 是之前的人工 gates 檔，仍全部 false，發版不再讀它。

## 文件

- [繁體中文操作與限制](docs/operations/guide.md)
- [同機／LAN client 與 Bearer 範例](docs/operations/clients.md)
- [手動更新、備份、migration、回復](docs/operations/update-backup-rollback.md)
- [故障驗收與證據格式](docs/operations/acceptance.md)
- [建置、CI、發佈關卡](docs/operations/release.md)
- [0.1.9 發佈紀錄](docs/operations/release-decision-0.1.9.md)、[0.1.9 HA 回歸](docs/operations/ha-test-0.1.9.md)（2026-10-11 獨立收斂審查 PASS，依主對話裁定完成原範圍驗收；窗口前根 client 登入 1 筆保留未更動、兩個 u018 probe 屬原 S5/S6 指定 runner 本輪清理範圍，原追加兩 client strict comparison exit=1 保留；推送／HA 交還以 S7/S8 實際回執為準）；[0.1.8 發佈紀錄](docs/operations/release-decision-0.1.8.md)、[0.1.8 HA 回歸](docs/operations/ha-test-0.1.8.md)；[0.1.7 發佈紀錄](docs/operations/release-decision-0.1.7.md)、[0.1.7 HA 回歸](docs/operations/ha-test-0.1.7.md)；[0.1.6 發佈紀錄](docs/operations/release-decision-0.1.6.md)、[0.1.6 HA 回歸](docs/operations/ha-test-0.1.6.md)（之前各版在同目錄）
- [授權範圍與第三方通知](THIRD_PARTY_NOTICES.md)

各產品 `addons/<product>/DOCS.md`、`CHANGELOG.md`、`translations/zh-Hant.yaml`
提供工具數、連線欄位、風險與更新狀態（工具數以[工具表](docs/tool-surface.md)各產品段落為準）。一台 HA 可分別選裝，每個 Add-on
獨立 token／資料／版本。Odoo 0.5.3 候選版同一個 Add-on 可開預設帳號＋最多 19 個額外帳號（0.5.1／0.5.2 為 5 個），LiteLLM、Nextcloud、EMQX、Hermes、Headscale 的 0.5.0 起可開預設帳號＋最多 3 個額外帳號，n8n 的 0.5.0 起可開預設帳號＋最多 2 個額外帳號（每個帳號一組後端、一把權杖；同產品可多帳號，
但不宣稱多租戶，也不宣稱子程式之間隔離：所有帳號的子程式是同一個系統帳號）；OpenDesign（商店停用）仍是每個 Add-on 一組後端。

## 管理功能與範圍

0.3.1 的管理面板區分設定已保存、等待套用、已套用與套用失敗；「已套用」代表目前子程序完成協定檢查，與後端服務健康分開顯示。修正初次顯示與更新套用狀態時末尾出現字面 `null` 的問題。表單帶入載入時的 revision，過期儲存回 409 並保留草稿；明確重新載入後才可再送出。管理程序重啟也需要重新載入舊表單。既有不帶 `If-Match` 的 API client 保持相容，但沒有這項衝突保護。詳細 API 與已保存但套用失敗的處理見 [runtime configuration](docs/runtime-configuration.md)。

[共用 UI](packages/mcp-admin-ui/README.md) 提供各產品 typed connection 的保留／完整替換／清除、
三維健康、明確 client endpoint、確認式 token reveal/rotate/revoke。已下架的 Odoo Manage（0.1.4 為止）支援 read/module；
module 必須已在後端安裝，UI 不安裝 Odoo 模組。工具頁依實際 metadata 顯示每個工具的停用開關與寫入授權（寫入工具一個 grant，混合工具每個寫入 operation 一個），
保存取代全部 `enabled_write_tools` 並 `writes_enabled:false`，disabled 優先；未知或過期契約拒絕保存。
0.2.1 起不再用本地有界模型（0.1.x 的 B1／B2／B3 有界範圍與輸出投影已移除，只剩已下架的 Odoo Manage 使用），見 [工具範圍](docs/tool-expansion.md)。

## 本地封裝驗證

先安裝固定的共用 core 相依套件，再安裝 hash-pinned PyYAML；封裝測試會使用
真實 core 授權 schema，不能只安裝 PyYAML。從 repository root 執行（需要 uv）：

```sh
PACKAGING_ENV="$(mktemp -d /tmp/woow-packaging-check.XXXXXX)"
UV_PROJECT_ENVIRONMENT="$PACKAGING_ENV" uv sync --frozen --no-dev --python 3.13
uv pip install --python "$PACKAGING_ENV/bin/python" --require-hashes --only-binary=:all: -r packaging/requirements-ci.txt
"$PACKAGING_ENV/bin/python" packaging/validate.py
"$PACKAGING_ENV/bin/python" -m unittest discover -s packaging -p 'test_*.py' -v
# 有 Docker 的隔離 runner 才執行；root context 最後的點不可省略
# 這不是已執行的成功紀錄：
docker build --platform linux/amd64 -f apps/n8n/Dockerfile -t local/mcp-n8n:0.4.5 .
"$PACKAGING_ENV/bin/python" packaging/container_acceptance.py n8n local/mcp-n8n:0.4.5
```

PR/main CI 沒有發佈權限；固定商店產品 matrix（與 `packaging/inputs.json` 相同）`push: false`。HA 無法以 Add-on
子目錄重建這些 root-context Dockerfile，只能使用已發佈的預建映像。預設手動啟動、
手動更新、不使用 latest、不開公網，protection mode 保持開啟。
