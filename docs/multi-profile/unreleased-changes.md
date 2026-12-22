# 各產品下一版會帶出去、CHANGELOG 還沒記的變更（發版交接清單）

- **用途**：列出每個產品**上一次發版之後**合併進 `claude-delivery`、會跟著它下一版出去，但 `addons/<產品>/CHANGELOG.md` 還沒記的變更，
  每項附 CHANGELOG 建議句子（英文，各產品 CHANGELOG 的語言）。依據是計畫 §11.5（repo 外，
  `artifacts/ha-multiprofile-parity-20261114/PLAN-zh-TW.md`）：任何產品下一次發版，CHANGELOG 都要寫明帶出去的不受開關管變更；
  升版前逐一核對上一版以來合併、但 CHANGELOG 沒記的修正。
- **為什麼別人的改動也會跟著出去**：每個產品的映像都整包複製 `packages/mcp-admin-core`、面板（`packages/mcp-admin-ui`）、`apps/runtime`、
  `packaging/entrypoint.py`、`packaging/management_launcher.py` 與 `docs/provenance/`（見 `apps/<產品>/Dockerfile` 的 `COPY`）。共用程式一改，
  下一個發版的產品就帶出去，不管是哪條工作線改的。
- **誰讀、什麼時候讀**：任何產品的升版 PR（含其他工作線替某個產品發的修補版）開 PR 之前。寫 `addons/<產品>/CHANGELOG.md` 與根目錄
  `CHANGELOG.md` 時照這裡逐項核對，並做第 5 節「發版時要另外驗的事」。
- **怎麼更新**：
  1. 之後每個不受開關管的片，或任何改到映像行為、使用者看得到的修正，在自己的 PR 裡加一項（產品節或共通節）：PR 號、片名、看得到的變化、
     CHANGELOG 建議句子與出處。commit 寫合併 commit；還沒合併就寫「合併後補」，由合併的人或下一個改本檔的 PR 補上。
  2. 受開關管、開關關時逐位元不變的片：只在第 4.2 節加一行說明，不寫 CHANGELOG 句子。例外：某個產品開通的功能 PR（HM-21～HM-26）
     可以在該產品節加「開通時要寫」，只列那個產品自己的句子；每個產品開通都一樣的改變不在產品節重複，以契約第 1.4 節（計畫 §7.2
     的完整清單，HM-18 定稿）與本檔第 7 節為準。
  3. 發版的 PR：句子寫進 CHANGELOG 之後，同一個 PR 改本檔：該產品節的「上次發版」換成新版號與升版 commit，寫進去的自身項目刪掉；
     共通項目在「已發」填產品與版號，適用的產品都發過才刪。
- **基準**：`claude-delivery` `907bd39`（2026-11-17，#117 的合併）。查法、每項出處與沒列進來的變更見
  `docs/provenance/ha-multiprofile-unreleased-changes-20261117.md`。0.4.14 升版 PR（升版 commit `7252d9e`，基準 `40f6d10`）照第 3 點
  把 Odoo、n8n、Hermes、EMQX、LiteLLM、Nextcloud 與 OpenDesign（只升來源版本）寫進 CHANGELOG 的項目移掉。A7（HA Core 2026.11.2 審查，#120，基準 `40f6d10`）2026-11-17 加；使用者同日決定
  併進 0.4.14，七個產品的 0.4.14 CHANGELOG 都寫了它（和 B1 合成一句），只剩 Headscale 要寫。Headscale 0.4.19 升版（2026-11-18 準備，
  升版 commit 合併後補）照第 3 點把 A1～A7 寫進 Headscale 的 CHANGELOG；A1～A7 適用的產品都寫了，從第 1 節刪除。
  2026-11-19 HM-18（基準 `claude-delivery` `c90b214`）：0.4.14 與 Headscale 0.4.19 已在 2026-11-18 合併（#119，`53ffe61`），表與各產品節跟上；
  #108（HM-13b）、#112（HM-13c）、#116（HM-27）、#109（HM-16）合併時沒改本檔，照第 6 節原本寫的補進第 1、4 節（A8、A9）；加第 7 節：
  開通某個產品的那一版要寫的事（契約第 1.4 節的清單、兩個位元組變化的 CHANGELOG 建議句）。
  2026-11-19 HM-19a（Odoo 0.5.0 升版 PR，基準 `claude-delivery` `95b7e9d`；升版 commit 合併後補）：照第 3 點把 A8、A9 與第 7 節寫進 Odoo 的
  0.5.0 CHANGELOG；Odoo 開通（`MULTI_PROFILE_PRODUCTS` 只有 `odoo`），第 4 節對 Odoo 不再是「看不到」，表、第 1、3.1、4、7 節跟上。
  2026-11-23 火車 A 升版（分支 `release/train-a-0.5.0-20261123`，基準：Odoo 發版分支 `27c17b3` 與整合分支 PR #134 `d8fe291` 的 merge commit）：LiteLLM、Nextcloud、EMQX 開通
  （`MULTI_PROFILE_PRODUCTS` 是 `odoo`、`emqx`、`litellm`、`nextcloud`），A8、A9、第 7 節與各產品自己的句子（L2～L6 的更新版、NC1 與 HM-22 句子、EMQX 的 #153 三句與子程式政策）寫進三個 0.5.0 CHANGELOG，
  表與第 1、3.4～3.6、4.2 節跟上；Hermes、Headscale、n8n 開關與版號不動。
  2026-11-25 維修版（分支 `release/maintenance-20261125`，基準 `claude-delivery` `092b1b5`）：第 1 節加 A10（HA Core 2026.11.3 與已審查月份後續修補版自動放行）、A11（面板讀弱 ETag，F2），總表與各產品節的「要寫」跟上；版號與 `addons/` 不在這一片。
  2026-11-25 維修版（基準 `claude-delivery` `092b1b5`）：EMQX 加 E4（`emqx_list_topics` 的說明對齊 PaaS #160；不受開關管；PR 號與合併 commit
  合併後補），總表與第 3.4 節跟上；其他產品與版號不動。
  2026-11-25 維修版升版（分支 `release/maintenance-20261125`，基準 `claude-delivery` `092b1b5`，寫進 CHANGELOG 之前的分支 head `3bcfa1f`，PR #138；升版 commit
  合併後補）：照第 3 點把 A8～A11 與 E4 寫進各產品 CHANGELOG（Odoo 0.5.2、EMQX／LiteLLM／Nextcloud 0.5.1、n8n／Hermes 0.4.15、Headscale 0.4.20、
  OpenDesign 只升來源版本到 0.4.15）。A8、A9、A10 適用的 8 個產品都寫了，E4 只有 EMQX，從第 1、3.4 節刪除；A11 只有開通多帳號的產品看得到，n8n、
  Hermes、Headscale 開通的那一版才寫，留在第 1 節（句子與事實已改正：帳號清單在 Cloudflare 上量到不受影響）。總表與各產品節跟上。
  2026-11-25 維修版（Node 基底；分支 `release/maintenance-20261125`，`f988a5f`，在 `80ed536` 之後）：Node 基底映像 26.12.1 → 26.13.1（Node 26.12.1
  執行檔被 7 個 High 漏洞命中，n8n 候選映像過不了供應鏈關卡；26.13.1 修掉）。這一項不是 A～H 的功能片、也不受開關管，直接寫進 CHANGELOG，
  所以總表與各產品節的「要寫」不變：n8n 0.4.15 寫完整的一條（n8n 是唯一把 Node binary 放進最終映像的產品）；Odoo 0.5.2、EMQX／LiteLLM／Nextcloud 0.5.1、
  Hermes 0.4.15、Headscale 0.4.20 各寫一句（只有面板建置階段換了基底映像；本機用兩個版本的官方執行檔各建一次面板，443 個檔逐位元相同）；根 CHANGELOG 一條。
  OpenDesign 的來源帶同一個釘版，它的 CHANGELOG 沒有另寫（照前例指向根 CHANGELOG）。
  2026-11-25 火車 B 升版（分支 `release/train-b-0.5.0-20261125`，基準：整合分支 `integ/train-b-20261125` `0ab5393`，依序以 merge commit 併入維修版分支 `release/maintenance-20261125`（PR #138，`fec2e3ec292d`）與 `feat/duplicate-jsonrpc-id-20261125`；升版 commit 合併後補）：
  Hermes、n8n、Headscale 開通（`MULTI_PROFILE_PRODUCTS` 是 `odoo`、`emqx`、`litellm`、`nextcloud`、`hermes`、`n8n`、`headscale`），A8、A9、A11、第 7 節、各產品自己的項目（Hermes 的 H3～H5 句子照 2026-11-20 定案、n8n 的五句與 S-1、Headscale 的 HS1～HS9、HS8 與權杖不再顯示）與 A12（重複 JSON-RPC id，原稿叫 A10，和維修版的 A10 撞號改編）寫進三個 0.5.0 CHANGELOG；A11 從第 1 節刪除（七個開通的產品都寫了）；A12 只有 Hermes、n8n、Headscale 寫了，Odoo、EMQX、LiteLLM、Nextcloud（維修版的映像沒有它）與 OpenDesign 的來源還沒寫，留在第 1 節。總表與第 1、3.2、3.3、3.8、4.2、7 節跟上。升版後（同日）又加：n8n 補認證被拒退避的「下一版要做」（第 3.2、6 節與總表；契約第 1.4 節第 12 點、第 7 節「健康監看」列與第 9 節 #18 加 n8n 例外），0.5.0 照現況發。
  2026-12-22（分支 `fix/ha-role-core-2026-12`，基準 `claude-delivery` `bcc167b`；PR #148，合併 commit `fab047f`）：第 1 節加 A13（HA Core 2026.12.0–2026.12.3，新月份的完整審查），總表、各產品節的「要寫」與第 5 節第 4 點跟上；版號與 `addons/` 不在這一片。
- **本檔只管 CHANGELOG**。`upgrade-notes.yaml` 照 `AGENTS.md` 第 3 點與升版比對（`Upgrade comparison`）的要求另外判斷；版號資料照
  `docs/operations/release.md`「升版時要改的版號資料」。
- 「主對話補寫」：該片的筆記沒有英文句子，是照筆記的中文要點或程式照實寫的，最後的英文由發版片定。其他句子照筆記原文。

2026-12-02：Odoo 0.5.3 本地候選已把 A12 寫入自己的 CHANGELOG（20 帳號片）；尚未建置或發佈。下表 Odoo 0.5.2 列保留為上次狀態，其他產品的 A12 待辦不變。

2026-12-21 Hermes 0.5.1 升版（分支 `release/hermes-0.5.1-20261222`，基準：`claude-delivery` 的 #146 合併 commit `bcc167b`；升版 commit 合併後補）：照檔頭「怎麼更新」第 3 點把 Hermes 自己的 H6（PR #146，woow-mcp-server #165 的 Dashboard HTTPS 工作階段修正）寫進 Hermes 0.5.1 的 CHANGELOG。#143（Odoo 0.5.3）與 #144 合併時沒改本檔；這一版照第 1 點補進第 1 節（A14～A16；#148 先合併、用了 A13，所以這三項從 A14 編），Hermes 0.5.1 已寫，其他產品下一版寫。總表 Hermes 列與第 3.3 節跟上；其他產品的版號與列不動（Odoo 0.5.3 已上架，表上的 Odoo 列仍是 2026-11-25 的狀態，留給 Odoo 下一版改）。2026-12-22：負責人選甲（驗收主機 sbx-haos32 是 Core 2026.12.2），#148（A13）合併成 `fab047f` 之後以 merge commit 併入本分支，A13 也寫進 Hermes 0.5.1 的 CHANGELOG 與 DOCS、README 的支援版本句（根 README、`docs/operations/guide.md`、契約的「Images that accept」一併改成 Hermes 0.5.1 起）；總表 Hermes 列與第 3.3 節跟上，A13 的「已發」填 Hermes 0.5.1。

## 總表（2026-11-25 維修版升版後）

| 產品 | 目前版號 | 上次升版 commit | 映像來源 | 要寫進 CHANGELOG 的項目 | 已合併、CHANGELOG 沒記的產品自身修正 |
|---|---|---|---|---|---|
| Odoo | 0.5.2（2026-11-25 維修版；0.5.1 是 2026-11-24 上架的多帳號首發，0.5.0 已推 GHCR 但從未上架；0.4.14 是 #119 `53ffe61`） | 維修版升版 commit（合併後補） | 尚未建置（`release.yaml` 待負責人批准） | 2（A12、A13；A10、A11 已寫進 0.5.2） | 無 |
| n8n | 0.5.0（火車 B 升版，2026-11-25 準備；0.4.15 是維修版，0.4.14 是 #119 `53ffe61`） | 火車 B 的升版 commit（合併後補） | 尚未建置（`release.yaml` 待負責人批准） | 1（A13；A8、A9、A11、A12、第 7 節與 n8n 自己的項目已寫進 0.5.0） | 無（下一版要補 n8n 認證被拒退避，還沒合併：第 3.2、6 節） |
| Hermes | 0.5.1（2026-12-21 準備，PR #146 的 Dashboard HTTPS 修正；0.5.0 是火車 B，PR #140 合併 `49bc4b7`，映像來源 `22705ce`） | 0.5.1 的升版 commit（合併後補） | 候選 run 50914414177（`64e6ae4`）被 CVE 閘門擋下、沒有推送；修正後在新 head 重新建置 | 0（A12 已寫進 0.5.0；A13～A17 與 H6 已寫進 0.5.1） | 無 |
| EMQX | 0.5.1（2026-11-25 維修版；0.5.0 是火車 A，2026-11-24 發佈到 GHCR、#136 合併） | 維修版升版 commit | 尚未建置（同上） | 2（A12、A13；A10、A11、E4 已寫進 0.5.1） | 無 |
| LiteLLM | 0.5.1（同上） | 同上 | 尚未建置（同上） | 2（A12、A13；A10、A11 已寫進 0.5.1） | 無 |
| Nextcloud | 0.5.1（同上） | 同上 | 尚未建置（同上） | 2（A12、A13；A10、A11 已寫進 0.5.1） | 無 |
| OpenDesign | 0.4.15（只升來源版本，商店停用；同上） | 維修版升版 commit | 沒有映像 | 2（A12、A13，寫成「applies to its source too」；A8、A9、A10 已寫進 0.4.15） | 無 |
| Headscale | 0.5.0（火車 B 升版，2026-11-25 準備；0.4.20 是維修版，0.4.19 是 #119 `53ffe61`） | 火車 B 的升版 commit（合併後補） | 尚未建置（`release.yaml` 待負責人批准） | 1（A13；A8、A9、A11、A12、HS8、HS1～HS9、權杖不再顯示與第 7 節已寫進 0.5.0） | 無 |

- 0.4.13：PR #76 在 2026-11-09 合併（`e2108f6`）。六個映像從 `4966f40` 建（`docs/operations/release-decision-0.4.13.md`）；`4966f40` 之後
  #76 只多一個紀錄 commit（`0913611`）。
- Headscale 0.4.18：映像從升版 commit `55f3528` 建（`docs/provenance/headscale-0.4.18-provenance.json`），PR #88 在 2026-11-12 合併（`bb48449`）。
- 0.4.14：升版 commit `7252d9e`（2026-11-17）。映像從凍結的 PR head 建（`24de6ec`），映像來源記在 `docs/operations/release-decision-0.4.14.md`
  與各產品自己的紀錄；PR #119 在 2026-11-18 合併（`53ffe61`）。
- Headscale 0.4.19：升版 commit `5a7c191`，和 0.4.14 同一個 PR #119 合併（`53ffe61`）。映像來源記在 `docs/operations/release-decision-headscale-0.4.19.md`。
- 2026-11-25 維修版：升版 commit 與映像來源（凍結的 PR head）合併／建置後補；版號資料與發佈紀錄見 `docs/operations/release-decision-<產品>-<版號>.md`
  （7 份，草稿）。0.5.1（Odoo）與火車 A 的 0.5.0（EMQX、LiteLLM、Nextcloud）在 2026-11-24 已發佈到 GHCR 並通過展示機驗收，#137、#136 已合併。
- 2026-11-13 之後到 0.4.14 合併之前沒有任何產品發版。0.4.14 合併之後到 2026-11-19 也沒有（之後合併的是 #108、#112、#116、#109，都沒改版號）。

## 1. 所有產品共通（A：不受開關管的共用變更）

A1～A7 適用的產品都寫進 CHANGELOG 了，照檔頭「怎麼更新」第 3 點刪除：

- 已發：0.4.14（Odoo、n8n、Hermes、EMQX、LiteLLM、Nextcloud；OpenDesign 只升來源版本；升版 commit `7252d9e`，A7 由 `2dab8c2` 合進來，
  和 B1 合成一句）與 Headscale 0.4.19（升版 commit 合併後補；A7 寫成主因那一句）。n8n 不適用 A2；A5 的 n8n 那一句只寫在 n8n。
- 刪掉的項目：A1 HM-02 紀錄遮罩（#98）、A2 HM-06 子程式 bearer（#94）、A3 HM-13a 還原標記（#97）、A4 HM-14 initialize 錯誤的遮罩（#103）、
  A5 HM-31 請求內容位元組預算與 JSON 結構守門（#105）、A6 HM-09 追補（#106）、A7 管理員驗證接受 HA Core 2026.11.2（#120）。原來的句子、
  看得到的變化與出處見 `4cc7bee`（#120 的合併）的本檔與 `docs/provenance/ha-multiprofile-unreleased-changes-20261117.md`。寫進 CHANGELOG 時
  照 0.4.14 那批的寫法：A3、A6 補 PR 號，A4 寫明狀態碼、其他標頭與其餘文字不變、只有 `Content-Length` 跟著變；以各產品 CHANGELOG 為準。

A8～A11 適用的產品都寫進 CHANGELOG 了，照檔頭「怎麼更新」第 3 點刪除：

- 已發：A8（HM-13b 開機守門，#108）、A9（HM-13c 單帳號還原後的面板提示，#112）：Odoo 0.5.0／0.5.1 與 LiteLLM、Nextcloud、EMQX 0.5.0（開通的版本，和第 7 節的還原那一點寫在一起），
  2026-11-25 維修版的 n8n、Hermes 0.4.15、Headscale 0.4.20 與 OpenDesign 的來源版本 0.4.15（寫成「applies to its source too」）。A10（HA Core 2026.11.3 與已審查月份後續修補版自動放行，
  DQ-35）：8 個產品都在維修版（Odoo 0.5.2、EMQX／LiteLLM／Nextcloud 0.5.1、n8n／Hermes 0.4.15、Headscale 0.4.20、OpenDesign 來源 0.4.15）；升版 commit 合併後補。
  A10 放進維修版的條件（負責人：先做獨立安全審查）已滿足：2026-11-25 獨立審查修正後通過，並用真的 Core 2026.11.3（67／67）、2026.11.2（30／30）、2026.11.0（30／30）驗過 `ha_role`（官方套件加 Supervisor 代理替身；沒有真的 2026.11.4 以上的 Core）；規則對每個已審查月份都成立，但 HA 已不再出舊月份的修補版，實際效果只在 2026.11.4 起。見 `docs/provenance/ha-core-later-patch-review-20261125.md`。
- 刪掉的項目：A8 HM-13b 開機守門（#108，`f5e296f`）、A9 HM-13c 單帳號還原後的面板提示（#112，`e108a12`）、A10 管理員驗證接受 HA Core 2026.11.3 並自動放行已審查月份的後續修補版
  （維修版分支，DQ-35）。原來的句子、看得到的變化與出處見 `3bcfa1f` 的本檔。n8n、Hermes、Headscale 的 A8、A9 照原來的建議句寫，A8 另外補上「上一版留下標記並一直保留、這一版才讀它並刪掉」與 log 開頭的文字，
  和 0.4.14 的 A3 那句（「之後的版本會讀並刪掉它」）對得起來。
- 維修版寫 CHANGELOG 時，對 n8n、Hermes、Headscale 核對了 `24de6ec`（0.4.14／0.4.19 映像的來源）到 `092b1b5` 之間動到共用執行期程式的 53 個非合併 commit（`packages/mcp-admin-core`、`packages/mcp-admin-ui/src`、`apps/runtime`、`apps/<產品>`；`packaging/entrypoint.py`、`management_launcher.py` 沒有動；分屬 #108、#112、#116、#137 與 #136）：開關關時看得到的變化只有 A8、A9；其餘都在開關後面、只對 Odoo 或火車 A 的產品起作用，或預設值與以前相同（連線池參數、選用的 `WOOW_CAPACITY_METRICS` 診斷）。唯一的邊界是 `gateway.py` 的 owner-defaults 提示動作（`owner-defaults/restore`、`dismiss`）：回應的 `configuration` 改在子程式重啟之後才重算（`cb94cf0`，火車 A 的 Nextcloud）；n8n、Hermes 這條路不重啟子程式，回應相同，Headscale 沒有舊版狀態（`owner_defaults.apply_legacy_upgrade` 對它直接拒絕），不會有這個提示，所以沒有寫進 CHANGELOG。JSON 結構守門的掃描換了寫法（HM-19c 的效能修正，#137），用 60,630 個輸入、7 組上限對照改寫前後，答案逐一相同。沒有漏掉的項目。
- 之後不受開關管的共用變更照檔頭第 1 點加在這一節，從 A18 編起（A1～A17 已用在各 PR 與發版紀錄裡）。

- **A13　管理員驗證接受 HA Core 2026.12.0–2026.12.3（新月份的完整審查；分支 `fix/ha-role-core-2026-12`，PR #148，合併 commit `fab047f`；不受開關管）**
  - 看得到的變化：在 Core 2026.12.0、2026.12.1、2026.12.2、2026.12.3 上管理面板照常確認 HA 管理員（以前是新月份、不在自動放行之內：面板每個請求都回 403
    「這個 HA Core 版本尚未審核：2026.12.x」、add-on 紀錄一行說明，MCP 端點不受影響）。2026.12.4 起照 DQ-35 的規則自動放行（add-on 紀錄每個版本一行）；
    2026.12 的預覽版與下一個月份（2027.1.0）照舊拒絕。消費的契約沒變（`config/auth/list`、`require_admin`、使用者欄位、`system-admin`、Supervisor
    代理的 `auth_required`／`auth_ok`）；審查與 Supervisor 2026.12.4 的代理變更見 `docs/ha-role-core-contract.md` 的「2026.12 review」。
  - CHANGELOG 建議句（英文最後由發版片定）：

    ```text
    - The management panel now accepts Home Assistant Core 2026.12.0–2026.12.3, reviewed as a new month (`docs/ha-role-core-contract.md`), and by the existing later-patch rule 2026.12.4 and later. Before, every 2026.12 release was a month this add-on had not reviewed, so the panel refused every request with "這個 HA Core 版本尚未審核" while MCP endpoints kept working. The consumed contract (`config/auth/list` behind `require_admin`, its user fields and the `system-admin` group, and Supervisor's `auth_required`/`auth_ok` frames, checked at Supervisor 2026.12.4) is unchanged; 2026.12 pre-releases and 2027.1.0 are still refused.
    ```
  - 出處：`docs/ha-role-core-contract.md`（2026.12 review）、`docs/provenance/ha-core-2026-12-0-blobs.json`～`ha-core-2026-12-3-blobs.json`。`upgrade-notes.yaml` 不用列（只多接受審查過的版本）。
  - 適用：全部 8 個產品（OpenDesign 寫成「applies to its source too」）。**已發：Hermes 0.5.1**（2026-12-22 以 merge commit 把 `fab047f` 併進發版分支後寫進它的 CHANGELOG，DOCS、README 的支援版本句同步；尚未上架）。**還沒寫：Odoo、n8n、EMQX、LiteLLM、Nextcloud、Headscale 的下一版與 OpenDesign 的來源**（「applies to its source too」）。適用的產品都發過才刪。

- A11（面板讀弱 ETag，F2，維修版分支）：適用的七個開通多帳號的產品都寫進 CHANGELOG 了，照檔頭「怎麼更新」第 3 點刪除：Odoo 0.5.2、EMQX／LiteLLM／Nextcloud 0.5.1（維修版）與 Hermes、n8n、Headscale 0.5.0（火車 B；Headscale 沒有「瀏覽器來源檢查」卡片，只寫帳號清單那一半）。原來的句子、看得到的變化（含 2026-11-25 在真的 HA 加 Cloudflare 上的量測）與出處見 `fec2e3ec292d`（維修版分支）的本檔。

- **A12　同一個 session 內進行中的重複 JSON-RPC id 被拒（PaaS #161 的移植；合併後補 PR 號；不受開關管；原稿叫 A10，和維修版的 A10 撞號，火車 B 升版時改編為 A12）**
  - 看得到的變化：同一個 `Mcp-Session-Id` 內，已有進行中的請求用了這個 id（`7` 與 `"7"` 同一個）時，第二個請求立刻回 HTTP 400、JSON-RPC `-32600`、
    `"id": null`、訊息寫明重複的 id（最多 64 字、跳脫），閘道不轉送；以前轉送，兩個請求搶 MCP SDK 裡同一條回應串流（回應被覆蓋、有的卡到 330 秒的期限）。
    id 不重複的用戶端（規格要求的用法，官方 SDK 的用戶端每個請求都遞增 id）每個回應逐位元照舊。請求結束（回應送完、用戶端斷線、子程式錯誤、逾時、token 換掉）
    就釋放，之後同一個 id 可以再用。通知、`initialize`、GET 串流、DELETE 與閘道自己回答的請求不檢查。登記表全 add-on 512 筆、每帳號最多等於它的轉送名額
    （32；額外帳號 16），滿了或 id 超過 256 個字就照舊轉送、不檢查，並記一行節流 WARNING（每帳號每情況 60 秒一行）。拒絕本身也是一行節流 WARNING。
    八個產品都帶（n8n 的子程式是 Node，閘道的檢查照樣生效；OpenDesign 只有來源，照前例寫一行「applies to its source too」）。
  - CHANGELOG 建議句（英文最後由發版片定）：

    ```text
    - A request whose JSON-RPC id is already in flight in the same MCP session (same `Mcp-Session-Id`; `7` and `"7"` are one id) is now refused at once with HTTP 400, JSON-RPC error `-32600` and `"id": null`, naming the id (PaaS #161), and is not sent to the MCP server. Before, the MCP SDK keyed both requests' answers by that id, so they overwrote each other: with eight such requests none got its own answer and seven hung until the gateway's own limit. The id can be used again once its request ended (answered, client gone, error, timeout or token change); notifications, `initialize`, GET streams, DELETE and the answers the gateway gives itself are not checked. Clients that use a new id for every request, as MCP requires, see no change. At most 512 ids are tracked for the add-on and 32 per profile (16 per additional profile); beyond that, or for an id longer than 256 characters, the request is forwarded unchecked and one warning a minute is logged.
    ```
  - 出處：`docs/provenance/ha-duplicate-jsonrpc-id-20261125.md`；契約第 1.2 節「PaaS #161 的不受開關管變更」、第 2.8 節、第 9 節 #145（原稿 #134，火車 B 升版時依「後合併的重編」改號）。`upgrade-notes.yaml`
    不用列（沒有破壞性變更：只有違規的請求被拒）。
  - 適用：全部 8 個產品。**已發：Hermes、n8n、Headscale 0.5.0（火車 B；句子加了「Claude.ai 與 ChatGPT 的用戶端不重複使用 id，不會觸發」，n8n 加一句「閘道的檢查和子程式無關」）。還沒寫：Odoo、EMQX、LiteLLM、Nextcloud（維修版 0.5.2／0.5.1 的映像不含它，下一次發版寫；共用閘道的程式已經在 repo 裡）與 OpenDesign 的來源（「applies to its source too」）。**適用的產品都發過才刪；PR 號與合併 commit 合併後補。

- **A14　執行期映像的 Debian 安全修補：PAM 與 zlib（#143 的 `378b1ad`；不受開關管；2026-12-21 Hermes 0.5.1 補列）**
  - 看得到的變化：每個產品的執行期映像（`packaging/inputs.json` 的 `os_security_upgrades`，`packaging/os_upgrades.py` 產生，9 個 `apps/*/Dockerfile` 都帶）從 Debian security 快照 `20261201T194039Z` 升四個 PAM 套件到 `1.5.2-6+deb12u3`（CVE-2025-6020）、`zlib1g` 到 `1:1.2.13.dfsg-1+deb12u1`（CVE-2026-85091），原有 apt、OpenSSL 釘版與安裝後版本檢查不變。出處：`docs/provenance/ha-os-security-20261202.md`。
  - CHANGELOG 建議句：照 Odoo 0.5.3 那句（`addons/odoo/CHANGELOG.md`）或 Hermes 0.5.1 的「Runtime image security updates」那句。
  - 已發：Odoo 0.5.3（#143）、Hermes 0.5.1（本片）。還沒寫：n8n、EMQX、LiteLLM、Nextcloud、Headscale 的下一版，OpenDesign 的來源。
- **A15　執行中新增的帳號在 add-on 停止時也關閉（#143 的 `d727aad`；不受開關管，只對開通多帳號的產品有作用）**
  - 看得到的變化：在面板新增、還沒重啟過的額外帳號，add-on 停止時也關掉它的 store 與 HTTP client（釋放寫入鎖），和開機時打開的帳號一樣（`profile_runtime._close_extras`）；之後重開 token 不變。
  - 同一個 commit 為 Odoo 的 20 個帳號放寬的共用上限（`profiles.MAX_EXTRA_PROFILES` 5→19、還原紀錄上限 1→2 MiB、拒絕訊息節流快取 256→512、面板帳號清單 6→20 列）：其他產品的 `EXTRA_PROFILE_LIMITS` 不變，看不到變化，不寫 CHANGELOG。
  - 已發：Odoo 0.5.3、Hermes 0.5.1。還沒寫：n8n、EMQX、LiteLLM、Nextcloud、Headscale 的下一版。
- **A16　權杖歷史接受六位小數秒的時間（#144，`fd7f421`；不受開關管）**
  - 看得到的變化：權杖歷史的 `rotated_at` 可以是帶六位小數秒的 UTC 時間（PaaS 寫的格式），原樣保留與顯示；整秒的照舊。出處：`docs/provenance/paas-token-history-precision-candidate.md`。
  - 已發：Hermes 0.5.1。還沒寫：Odoo（草稿 PR #145 的 0.5.4 就是為了它）、n8n、EMQX、LiteLLM、Nextcloud、Headscale 的下一版。

- **A17　執行期映像的 Debian 安全修補：util-linux、glibc、shadow（Hermes 0.5.1 發版分支 `release/hermes-0.5.1-20261222`，commit 合併後補；不受開關管）**
  - 看得到的變化：每個產品的執行期映像（`os_security_upgrades`，9 個 `apps/*/Dockerfile` 都帶）改用 Debian security 快照 `20261215T201358Z`，多升 12 包：util-linux 的 8 包到 `2.38.1-5+deb12u4`（bsdutils `1:2.38.1-5+deb12u4`；CVE-2026-53613、CVE-2026-53615）、`libc6`／`libc-bin` 到 `2.36-9+deb12u15`（CVE-2026-136270）、`login`／`passwd` 到 `1:4.13.1+dfsg1-0+deb12u1`（CVE-2026-150246）；A14 的 9 包不變。起因是 Hermes 0.5.1 第一個 candidate（run 50914414177）停在 `cve-policy / cve-blocked`。出處：`docs/provenance/ha-os-security-20261222.md`。
  - CHANGELOG 建議句：照 Hermes 0.5.1 的「More runtime image security updates」那句。
  - 已發：Hermes 0.5.1（本片；尚未上架）。還沒寫：Odoo、n8n、EMQX、LiteLLM、Nextcloud、Headscale 的下一版，OpenDesign 的來源。

## 2. 0.4.13 這條線共通（B：Headscale 以外的 7 個產品）

Headscale 那條線改了共用程式，Headscale 自己已經發版、CHANGELOG 也記了；其他 7 個產品在 0.4.14 帶出去（OpenDesign 只升來源版本）。

B1（#81：管理員驗證接受 HA Core 2026.11.0、2026.11.1）與 B2（#77：儲存工具政策會重啟子程式的提示變短）適用的產品都在 0.4.14
寫進 CHANGELOG（升版 commit `7252d9e`），照檔頭「怎麼更新」第 3 點刪除。原來的句子與出處見 `40f6d10` 的本檔與
`docs/provenance/ha-multiprofile-unreleased-changes-20261117.md`。

## 3. 各產品

每個產品要寫的共通項目見第 1 節；這裡列上次發版、產品自己的項目與發版時要另外驗的事（每個產品都要做的見第 5 節）。

### 3.1 Odoo

- 版號註記（2026-11-23）：0.5.0 已推 GHCR 但從未上架，負責人決定修好 F1（GET 串流不占回覆票券）再發 0.5.1；0.5.1 是第一個上架的多帳號版，下面「0.5.0」都讀成 0.5.1。
- 上次發版：0.5.2（2026-11-25 維修版，PR #138；升版 commit 與合併 commit 合併後補）。之前是 0.5.1（2026-11-24 上架，#137；映像來源 `403e4c8`）與 0.4.14（升版 commit `7252d9e`；映像來源
  `24de6ec`；#119 在 2026-11-18 合併）。
- 要寫：A13（HA Core 2026.12.0–2026.12.3）。A12（重複 JSON-RPC id；維修版的映像不含它，下一次發版寫）。A10、A11 已寫進 0.5.2；A8、A9 與第 7 節（開通）已寫進 0.5.0／0.5.1；A1～A7、B1 已寫進 0.4.14。
- 自己的修正：沒有。`apps/odoo` 在 0.4.13 之後沒改；`addons/odoo` 只改了 0.5.0 的版號、CHANGELOG、DOCS、README，並加 `upgrade-check/`（HM-16 的
  hook，從 `packaging/hooks/` 搬來）。Odoo 專屬的 HM-12（#110、#114：換身分換 token、新來源重填秘密）受開關管，0.5.0 開通後看得到，已寫進 CHANGELOG。
- 發版時另外驗：第 5 節；`docs/operations/release-decision-odoo-0.5.2.md` 的驗收計畫。計畫 §10.6（Odoo 首發標準，HM-19b）已在 0.5.1 做過。

### 3.2 n8n

- 上次發版：0.5.0（火車 B 升版，2026-11-25 準備；升版 commit、PR 號與合併 commit 合併後補）。之前是 0.4.15（2026-11-25 維修版，PR #138）與 0.4.14（`7252d9e`；映像來源 `24de6ec`；#119 在 2026-11-18 合併）。
- 要寫：A13（HA Core 2026.12.0–2026.12.3）。A8、A9、A11、A12、第 7 節（開通）與下面 n8n 自己的項目已寫進 0.5.0；A1～A7、B1 已寫進 0.4.14，A10 與 Node 基底已寫進 0.4.15；A2 不適用。
- 自己的修正：沒有。`apps/n8n` 在 0.4.13 之後的改動除了開通要寫的項目，只有 HM-04（#91，port 參數化）與 HM-20（#102，開通後才拒絕 loopback 與檢查存檔）。
- **下一版要做（還沒合併）：n8n 補認證被拒退避。** 火車 B 的 0.5.0 照現況發（2026-11-25 發版準備時決定，不改共用核心）：n8n 的 401 文字不在
  `health.AUTH_REFUSED` 裡，所以 n8n 的監看在 API key 被拒時仍每 15 秒檢查一次、沒有 15→300 秒退避，其他開通的產品都有。契約第 1.4 節第 12 點、
  第 7 節「健康監看」列、第 9 節 #18 與 n8n 0.5.0 的 CHANGELOG 已照實寫這個例外（三處一致）。
  - 補的做法由那一片定：n8n-mcp 內部把 401 叫 `AUTHENTICATION_ERROR`（npm 套件 n8n-mcp 2.96.2 的 `dist/utils/n8n-errors.js`），
    它回給 MCP 的結果長什麼樣要先量；可以把那段文字加進 `AUTH_REFUSED`，或像 Headscale 的 `health.refused_login` 另外辨認。要在
    `tests/test_health_backoff.py` 加 n8n 的案例（現在那個測試用 n8n 當探測的外殼，但文字是測試自己給的，沒有釘 n8n 真正的 401）。
  - 共用的 `health.py` 一改，下一個發版的產品都會帶出去，但只有 n8n 看得到變化（其他產品的認證被拒文字本來就認得）。
  - 合併時（照第 6 節）：n8n 節的「要寫」加下面這句，把 0.5.0 CHANGELOG 裡「this add-on's n8n health check has no such back-off」那句的說法在新版改掉，
    並拿掉契約的 n8n 例外（第 1.4 節第 12 點、第 7 節、第 9 節 #18）與第 10 節補一列。建議句（草稿，英文；做法定了再改）：

    ```text
    - Health: when the n8n server refuses a profile's API key (HTTP 401), that profile's checks now back off to 15, 30, 60, 120 and then 300 seconds apart (normally every 15 seconds) until new credentials are saved, the child is restarted in the panel or the server answers anything else, as they do for the other products with multiple profiles; in 0.5.0 the n8n check stayed at 15 seconds.
    ```
- **（歷史，已寫進 0.5.0）開通 n8n 的項目**：HM-25（#129）的額外帳號部分，用 `505212c`（11-19 兩份獨立審查過的那一版），加安全審查 S-1（負責人 2026-11-25 定，整合分支 `5552f20`；契約 #90）。
  0.5.0 CHANGELOG 寫了：額外帳號上限 2、沒後端的額外帳號不起子程序且每支工具回 `Backend not configured`、session 名額每帳號各自（20 個、10 分鐘）、每個額外帳號自己的 node catalog 與 workflow 版本歷史（`/tmp`，
  不進備份）、webhook／chat／form 連線拒絕這個 add-on 自己的位址（區網照舊）、換網址要重填 API key 與 MCP Access Token、n8n 網址不能填 loopback、兩個帳號接同一台 n8n 時 webhook 與 form 共用；
  DOCS 改寫了「共用 20 個同時 session」那一句、已知限制，webhook 模式維持 permissive。n8n 沒有認證被拒的健康檢查退避（`health.AUTH_REFUSED` 不認得它的 401 文字；CHANGELOG 已寫）。
- 發版時另外驗：第 5 節；`docs/operations/release-decision-n8n-0.5.0.md` 的驗收計畫。n8n 自己升版號時（不跟預設版號一起升），`apps/n8n/run.py` 走 `run_product` 的 runtime、照其他產品傳 `version_for_product('n8n')`，
  `serverInfo` 與面板報的就是 `PRODUCT_VERSIONS` 的版號。

### 3.3 Hermes

- 上次發版：0.5.1（2026-12-21 準備，分支 `release/hermes-0.5.1-20261222`；升版 commit、PR 號與合併 commit 合併後補）。之前是 0.5.0（火車 B，PR #140 合併 `49bc4b7`，映像來源 `22705ce`）、0.4.15（2026-11-25 維修版，PR #138）與 0.4.14（同 Odoo）。
- 0.5.1 寫進 CHANGELOG 的自身項目（照第 3 點刪除，記在這裡備查）：H6（PR #146）：Hermes Agent Dashboard v0.23.6 經 HTTPS 只認依請求命名的 `__Host-`／`__Secure-hermes_session_at`，子程式改成保留登入回應的 cookie jar 原樣送回、登入要 `{"ok": true}` 加上 session cookie、session 讀取要有 `sessions` 清單（woow-mcp-server #165，`f8ef747a`）；DOCS 加 `dashboard_url` 要用 Hermes 看到的 scheme。
- 要寫：沒有。A13～A17 與 H6 已寫進 0.5.1；A8、A9、A11、A12、第 7 節（開通）與下面 Hermes 自己的項目已寫進 0.5.0；A1～A7、B1、H1 #85、H2 HM-33 #115 已寫進 0.4.14，A10 已寫進 0.4.15。
- 發版時另外驗：第 5 節；`docs/operations/release-decision-hermes-0.5.0.md` 的驗收計畫。HM-33 筆記交發版片定的兩件，0.4.14 這樣處理：`addons/hermes/README.md`、`DOCS.md` 沒補「Hermes Agent v0.17.0
  or v0.22.x」那句（這兩個檔沒有安裝前提的段落，HA 也沒在 v0.22.x 上實測；要補另開文件 PR）；trigger 會把停用的排程改回啟用寫在 H2 的 CHANGELOG 句子裡（Hermes 自己的行為，PaaS 在 Hermes Agent v0.22.5 量過），HA 沒有實測。
- **（歷史，已寫進 0.5.0）開通 Hermes 的項目**：HM-24 筆記第 9 節的句子，照 2026-11-20 的定案改寫（換 Gateway 網址、Dashboard 網址或使用者，含補上或清空 Dashboard，保留 MCP 權杖，舊網址連到新後端；與 PaaS 一致），
  加 Dashboard 登入限流在帳號之間共用、長 `hermes_chat` 佔該帳號自己的轉送名額（預設 32、額外 16）、換網址要重填對應的秘密、Gateway 與 Dashboard 網址不能填 loopback。
  HM-24 筆記第 9 節第 2 句的「換身分換 token」沒有照抄。60 分鐘負載量測（免費模型，只記錄、不擋發版）在發佈紀錄與 `acceptance.md`。

### 3.4 EMQX

- 上次發版：0.5.1（2026-11-25 維修版，PR #138；升版 commit 與合併 commit 合併後補）。之前是 0.5.0（火車 A，2026-11-24 發佈到 GHCR，#136；映像來源 `84483b7`）與 0.4.14（同 Odoo）。
- 要寫：A12、A13（同 Odoo）。A10、A11、E4 已寫進 0.5.1。A8、A9、第 7 節（開通）、E3（#153 三句）與子程式政策（2026-11-20 候選，含火車 A 審查 F-1 的修正）已寫進 0.5.0；A1～A7、B1、B2、E1 #87、E2 HM-32 #113 已寫進 0.4.14。
- 發版時另外驗：第 5 節，加上展示機的真 broker 驗收（`docs/operations/release-decision-emqx-0.5.1.md`；0.5.0 的驗收在 `release-decision-emqx-0.5.0.md`）。
- E4（`emqx_list_topics` 的說明對齊 PaaS #160，2026-11-25）與 EMQX 5.9 以前的開源版不強制 `viewer` 角色（展示機驗收發現，DOCS 與 CHANGELOG 已補）已寫進 0.5.1，照檔頭第 3 點刪除；
  E4 原來的句子、看得到的變化與出處見 `3bcfa1f` 的本檔與 `docs/provenance/emqx-topics-wording-20261125.md`。

### 3.5 LiteLLM

- 上次發版：0.5.1（2026-11-25 維修版，PR #138；升版 commit 與合併 commit 合併後補）。之前是 0.5.0（火車 A，2026-11-24 發佈到 GHCR，#136；映像來源 `84483b7`）與 0.4.14（同 Odoo）。
- 要寫：A12、A13（同 Odoo）。A10、A11 已寫進 0.5.1。A8、A9、第 7 節（開通）與下面 L2～L6（照整合分支的行為更新：L5 的連線池是 50、健康探測獨立；另加 URL 正規化與三個工具改要 `create` 權限）已寫進 0.5.0；A1～A7、B1、B2、L1 HM-32 #113 已寫進 0.4.14。
- 發版時另外驗：第 5 節（`docs/operations/release-decision-litellm-0.5.1.md`）；0.5.0 的真 LiteLLM 驗收在 `release-decision-litellm-0.5.0.md`。
- **（歷史，已寫進 0.5.0）開通時要寫（HM-21 交，PR 號合併後補）**：HM-21 是 LiteLLM 開通的功能 PR，沒有程式（計畫 §9：LiteLLM 不需要產品專屬程式），開關關時
  沒有任何變化（第 4.2 節）。LiteLLM 的升版 PR 把 `litellm` 加進 `features.MULTI_PROFILE_PRODUCTS`、升 0.5.0 時，L2～L6 是 **LiteLLM 自己的**
  句子，一行一個變化（檔頭第 2 點的例外；DOCS 與 `upgrade-notes.yaml` 要寫的見 `docs/provenance/ha-multiprofile-HM-21-20261119.md` 第 12 節）。
  每個產品開通都一樣的改變（帳號選單與 `X-MCP-Profile`、8081 的每帳號准入、看門狗與健康檢查的容忍、還原、全部撤銷、Origin 清單、記憶體檢查、
  8099 的兩個位元組變化等）不在這裡列，照檔頭第 2 點的單一來源（契約第 1.4 節、本檔第 7 節）寫；Odoo 首發（HM-19a）先寫了就照那裡的
  句子對齊（審查 S-1）。L3 後半與 L6 是共通項（HM-12 新來源重填秘密、HM-20 loopback：契約第 1.4 節第 17、18 點）的 LiteLLM 寫法：
  寫了它們，共通的那兩句就不再寫一次。數值以發版當時的契約第 5 節為準（HM-19c 量測前都是暫定）；PR 號照當時已合併的多帳號 PR 補。
  - L2：`- LiteLLM can now serve up to three profiles besides the default one, as memory allows: each profile has its own MCP token on both connection methods (Bearer /mcp and /private_<token>/mcp), its own LiteLLM URL and key, its own tool policy and its own MCP child, and the token alone decides which profile a request reaches. A profile can do what its key allows, so give each profile its own key: a virtual key limited to that profile's models, or a proxy_admin_viewer user's key, not the master key.`
  - L3：`- Changing a profile's LiteLLM key or URL keeps its MCP token and URLs, as before and as on the PaaS server; only that profile's MCP child restarts with the new values. New: moving the URL to another server (scheme, host or port) needs the key again: the panel asks for it before saving, and the server refuses the save without it (HTTP 422, CREDENTIAL_REPLACEMENT_REQUIRED_FOR_NEW_ORIGIN).`
  - L4：`- Saving a profile's tool policy restarts only that profile's MCP child; the other profiles keep their sessions. As before, with every write grant revoked the child runs read-only (LITELLM_MCP_READONLY=true) and registers no write tool.`
  - L5：`- Each profile's MCP child keeps its own pool of at most four backend connections to LiteLLM (four per child as before; the PaaS server allows 50): a fifth call at once on one profile waits for a free connection (up to 60 s), and a profile that keeps four calls busy does not delay another profile. The profile's health check needs one of these connections too: if four calls keep them busy through two health checks in a row (each check waits 5 s for one; checks come every 15 s; before, one such check was enough), the profile's new tool calls get -32603 Backend unreachable until a check passes, although LiteLLM itself is fine.`
  - L6：`- A LiteLLM URL can no longer point at loopback (127.0.0.0/8, ::1, localhost): saving one is refused, and the MCP child refuses to connect to one (PR #102). Inside the add-on, loopback only ever reached the add-on's own ports; use the LiteLLM host's LAN address or name.`

### 3.6 Nextcloud

- 上次發版：0.5.1（2026-11-25 維修版，PR #138；升版 commit 與合併 commit 合併後補）。之前是 0.5.0（火車 A，2026-11-24 發佈到 GHCR，#136；映像來源 `84483b7`）與 0.4.14（同 Odoo）。
- 要寫：A12、A13（同 Odoo）。A10、A11 已寫進 0.5.1（UC-12 已確認，0.5.0 CHANGELOG 的「presumed」改寫、DOCS 補上）。A8、A9、NC1、第 7 節（開通）與 HM-22 筆記第 9.5 節的句子（照 11/20 的 PaaS 對齊更新）已寫進 0.5.0；A1～A7、B1、B2 已寫進 0.4.14。
- **NC1：Nextcloud PaaS 正規化與政策重啟對齊**（候選，PR／合併 commit 待補；不受多帳號開關管）：存檔正規化貼上的頁面網址與帳密空白；政策收緊或不變不重啟，放寬且子程式執行中才重啟，停著不啟動。換身分換 token 仍只在開通後生效。HA 保留目的地與跨來源秘密檢查。建議 CHANGELOG：

  `Nextcloud connection saves normalize pasted page URLs and credentials; policy restrictions apply without restarting, while enabling tools restarts only a running child.`

  出處：`docs/multi-profile/nextcloud-paas-parity-20261120.md`；實機 HAOS 驗收另行完成。Nextcloud 專屬的 HM-22 換身分換 token 受開關管（第 4.2 節）。
- 發版時另外驗：第 5 節（`docs/operations/release-decision-nextcloud-0.5.1.md`）；0.5.0 的真 Nextcloud 驗收在 `release-decision-nextcloud-0.5.0.md`。
- **（歷史，已寫進 0.5.0）** 開通那一版（Nextcloud 的升版 PR，把 `nextcloud` 加進 `MULTI_PROFILE_PRODUCTS`）才寫：Nextcloud 自己的 CHANGELOG 句子與同一個 PR
  另外要改的檔在 HM-22 筆記第 9.5 節（`docs/provenance/ha-multiprofile-HM-22-20261119.md`；HM-22 審查 S-5，照檔頭第 2 點，同 HM-24
  審查 S-7 的做法）。HM-22 受開關管，還沒開通的版本不寫、也不刪這一行；開通那一版寫進 CHANGELOG 之後照第 3 點刪。

### 3.7 OpenDesign（商店停用，只升來源版本）

- 上次發版：0.4.15 只升來源版本（2026-11-25 維修版；升版 commit 合併後補），沒有建映像，也沒有 HAOS 驗收；CHANGELOG 照前例寫「source only (disabled)」，
  共通項目寫成一行「applies to its source too」。之前是 0.4.14 只升來源版本（升版 commit `7252d9e`）。
- 要寫：A12、A13（寫成「applies to its source too」；下一次它升來源版本時寫）。A8、A9、A10 已寫成「applies to its source too」，在 0.4.15。A1～A7、B1、D1 #86 已寫進 0.4.14；D1 照檔頭第 3 點刪除。
- 發版時另外驗：沒有映像，第 5 節的映像項目不適用；商店開放它的那一版才全部適用。

### 3.8 Headscale

- 上次發版：0.5.0（火車 B 升版，2026-11-25 準備；升版 commit、PR 號與合併 commit 合併後補）。之前是 0.4.20（2026-11-25 維修版，PR #138）與 0.4.19（升版 commit `5a7c191`；映像來源 `24de6ec`；和 0.4.14 同一個 PR #119，2026-11-18 合併）。
- 要寫：A13（HA Core 2026.12.0–2026.12.3）。A8、A9、A11、A12、HS8、HS1～HS9、權杖不再顯示與第 7 節（開通）已寫進 0.5.0；A10 已寫進 0.4.20；A1～A7 已寫進 0.4.19；0.4.18 的來源 `55f3528` 已含 #77～#88，B1、B2 也在內。
- 自己的修正（**HS8**，子程式核對 state 的 child token，不受開關管；維修版 0.4.20 比它早，沒有帶它，所以 0.5.0 才第一次寫）和下面開通的項目都已寫進 0.5.0 CHANGELOG（HS8 的英文句子照原句，加「every installation, whatever the profile switch」）。
- **（歷史，已寫進 0.5.0）開通 Headscale 的項目**：HS1～HS7、HS9 的句子（開通後所有產品共通的改變照契約第 1.4 節與第 7 節寫，第 5、10、19 點的 Origin 政策部分不寫：Headscale 不換 token、Origin 照舊，
  CHANGELOG 另有一句說明它的固定規則）、DOCS 的「多帳號」一節（同一台 Headscale 的帳號只靠工具政策分權、新帳號預設不能用 `headscale_api_keys` 的建立／作廢／刪除、清理時用 `headscale apikeys list`），
  以及 **2026-11-20 的 Headscale 權杖揭露對齊 PaaS**（`cbf4fe4`；不受開關管；原本沒有列在本檔）：面板不再顯示現有權杖、`token/reveal` 回 404、「顯示 Claude.ai 連線網址」改成輪替權杖的「產生新的 Claude.ai 連線網址」；
  CHANGELOG、DOCS、README 與根目錄 `upgrade-notes.yaml` 都寫了。
- 發版時另外驗：第 5 節；`docs/operations/release-decision-headscale-0.5.0.md` 的驗收計畫（短效測試 key、全程不呼叫 `headscale_api_keys` 的 create、清理用 `headscale apikeys list` 核對）。Headscale 0.4.19 起走 GitHub 發版流程
  （`amd64-mcp-headscale` 套件的 Actions 權限，`docs/operations/release.md`「負責人要在 GitHub 設定的項目」第 4 項）。
- HM-26（Headscale 開通前的產品片）：受開關管的部分（伺服器拒絕 key 時監看的認證退避 HS7、面板後端設定說明的每帳號版本 HS2、新建帳號不複製 `headscale_api_keys` 的寫入 HS9）在 0.5.0 變成看得到的改變，已寫進 CHANGELOG。

## 4. 沒有可見變化的片（不用逐項寫 CHANGELOG）

### 4.1 不受開關管、但對沒開通的產品看不到

| 片 | PR | commit | 為什麼看不到 |
|---|---|---|---|
| HM-04 子程式 port 參數化 | #91 | `e5e6e74` | 預設 3000 時子程式的 argv、env、cwd 和以前逐位元相同（快照 `tests/contract/child_spec_default.json`） |
| HM-05 每帳號執行套件 | #95 | `8e02ac1` | 預設帳號的行為逐位元不變，`/data/mcp` 不多任何檔 |
| HM-07 帳號資料層 | #93 | `e5fa5c7` | 對沒開通的產品不讀寫帳號資料（開機守門只查名稱，見 HM-13b 那列）；Odoo 0.5.0 起開通（HM-19a），對 Odoo 已寫進 CHANGELOG |
| HM-11 收據格式 | #107 | `f4c7718` | 預設帳號的收據 key 與 4 個鍵的紀錄不變 |
| HM-17 發版基礎 | #92 | `56f22f7` | 只改發版工具（`packaging/`、workflow），不在映像裡；影響發版步驟（第 5 節第 6 點） |
| HM-13b 開機守門（A8 以外） | #108 | `f5e296f` | 撤銷每個帳號（連預設帳號）、隔離讀不到的帳號、獨立驗證、寫還原紀錄、休眠處理，對沒開通的產品都只在磁碟上有帳號資料時動作；全部撤銷的標記（`.revoke-all-pending`）不看帳號資料、一樣撤銷預設帳號，但只有開通的路由寫得出來。沒有產品開通過，今天沒有安裝有帳號資料或這個標記（2026-11-19 HM-18 補列） |
| HM-16 驗收工具 | #109 | `c90b214` | 只改 `packaging/`（容器探針的多帳號階段、P9 kit 的帳號參數、升版比對 hook 的草稿）、測試與文件，探針與 P9 kit 不在映像裡；影響發版時的容器驗收（第 5 節第 3 點）（2026-11-19 HM-18 補列） |
| HM-25 n8n 的 runtime 改走 `run_product` | #129 | 合併後補 | `apps/n8n/run.py` 帶 n8n 的 adapter 跑 `run_product` 的 runtime（契約第 1.2 節：不受開關管，n8n 下一次發版不管開不開通都帶出去）；預設帳號逐位元照舊：HM-01 黃金回歸、兩個契約凍結、子程式 spec 快照照過；`serverInfo` 的版本照舊（n8n 沒有自己的版號）；用戶端看不到的差別只有帳號 ETag 的 HMAC domain 帶 `default`、關閉時先關 client 再停子程式（HM-25 筆記第 3.1 節） |

### 4.2 受開關管：開關關時沒有可見變化

這些片的程式都在映像裡。`MULTI_PROFILE_PRODUCTS` 是 `odoo`（0.5.0 起，HM-19a）與 `emqx`、`litellm`、`nextcloud`（火車 A 的 0.5.0 起）、`hermes`、`n8n`、`headscale`（火車 B 的 0.5.0 起），只有 OpenDesign 沒開通（商店停用），**開關關時沒有可見變化**（下表「開關關時」那一欄寫的是關著的行為，也是緊急關閉版會回到的樣子；七個開通的產品都已經把下表每一片的改變寫進各自的 CHANGELOG）：`state.json` 位元組不變、不產生新檔、
bootstrap 不變、兩條 MCP 網址同一把 token 同一組錯誤碼、名額／看門狗／健康檢查／管理管線照舊（計畫 §3.3、§7.1）。各片產品開通後的改變，
由該產品的升版片照契約第 1.4 節（計畫 §7.2 的完整清單，HM-18 定稿）寫進 CHANGELOG（第 7 節）。

| 片 | PR | commit | 映像多帶了什麼 | 開關關時 |
|---|---|---|---|---|
| HM-08 | #99 | `b5d10c5` | MCP token 路由、每帳號准入與位元組額度、過載回應、回覆遮罩聯集 | 不掛分派器、不讀索引；8081 回應逐位元照舊 |
| HM-09 | #101 | `c523474` | 子程式生命週期（port、看門狗、錯開啟動、監看退避） | 看門狗照舊（同一次啟動最多 4 次後 failed），監看照舊每 15 秒、不退避 |
| HM-20 | #102 | `269f5a5` | 後端網址拒絕 loopback（存檔與子程式） | 子程式不帶 `WOOW_MCP_DENY_LOOPBACK`，存檔不擋 loopback |
| HM-14（A4 以外） | #103 | `7c6f80c` | 排隊上限、保留名額、`-32004`／`-32005` | 轉送名額逾時仍 503、子程式斷線仍 502、token 換掉時照舊 |
| HM-10 | #104 | `d00a338` | 管理 API 的帳號路由與共用管線 | 管理 API 一個位元組都不變：`/api/profiles*` 照舊 404、不要求 `X-MCP-Profile` |
| HM-11 面板 | #107 | `f4c7718` | 帳號選單、切換、回聲、建立後切換 | 面板畫面與送出的請求不變（HM-11 筆記：72 個比較 0 差異） |
| HM-12 | #110 | `7646f0f` | Odoo 換身分換 token、新來源重填秘密（後端） | 換身分不換 token，回應沒有新欄位 |
| HM-30 | #111 | `ebefebe` | 回覆處理工作執行緒、待送回覆額度、健康檢查容忍 | 不建工作執行緒，回覆照舊在事件迴圈處理 |
| HM-12 面板 | #114 | `165dbaf` | 換 token 的提示、新來源重填秘密的表單 | 面板畫面、請求與提示不變（HM-12 面板筆記：216 個比較 0 差異） |
| HM-13c（A9 以外） | #112 | `e108a12` | 全部撤銷、還原紀錄、核對、刪除隔離目錄的路由與面板的核對卡；8081 擋全部撤銷沒撤銷成功的權杖 | 沒有這些路由（`/api/profiles*` 照舊 404），面板不畫核對卡；只有 A9 的還原提示（2026-11-19 HM-18 補列） |
| HM-27 | #116 | `fcd0b22` | 密鑰網址的服務層級 Origin 清單（預設 report-only）、`/api/origin-policy`、面板「瀏覽器來源檢查」卡片；還原時封存政策旁的收據 | 不讀不寫 `origin-policy.json`、`/api/origin-policy` 照舊 404、密鑰網址照舊不看 Origin、面板不畫卡片（2026-11-19 HM-18 補列） |
| HM-21 LiteLLM 開通的功能 PR | 合併後補 | 合併後補 | 沒有程式：只有測試（`tests/test_litellm_multi_profile.py`）與文件；映像只多 `docs/provenance/` 的筆記 | 沒有任何變化；開通時的句子見第 3.5 節 |
| HM-22 | 合併後補 | 合併後補 | Nextcloud 開通的功能片：換 url、username 換 token（url 照伺服器與存的路徑比）、面板 `identityBound` 加 Nextcloud；面板等核對時被擋的存檔說明寫自己產品的身分欄位（`identityChange`，HM-22 審查 MF-1） | 換身分不換 token，回應沒有新欄位；面板的提示與請求不變（Odoo 的說明文字逐字不變） |
| HM-24 | 合併後補 | 合併後補 | Hermes 與 PaaS 一致：換後端身分不換 token；仍保留來源變更重填秘密及帳號隔離 | 換身分不換 token，回應、面板與子程式照舊；Odoo 的說明文字逐字不變 |
| HM-26 | 合併後補 | 合併後補 | Headscale 伺服器拒絕 key 時監看的認證退避（`health.refused_login`）；面板 Headscale「後端設定」說明的每帳號版本；新建 Headscale 帳號不複製 `headscale_api_keys` 的寫入（`profile_initial_state`，2026-11-25）與面板建立說明的 Headscale 版；Headscale 開通前的測試（第 3.8 節） | 監看照舊每 15 秒、不退避，記下的原因不變；說明逐字照今天；沒有建立帳號的路徑，建立說明不會出現 |
| HM-25（開通後才走的部分；runtime 收斂在第 4.1 節） | #129 | 合併後補 | 額外帳號的子程式（HOME、`nodes.db` 副本與換後端時重做、命令列的 port、沒後端不起）、沒後端的額外帳號每支工具都 `backend_not_configured`、刪帳號（含孤兒、隔離目錄）清 catalog 副本、容器探針多帳號階段收 n8n | 沒有額外帳號：額外帳號的 spec 在關時直接拒絕，`prepare_child`、產品清理與 `documentation_child` 的額外帳號分支都不會被呼叫 |
| HM-25 安全審查 S-1（`backend_policy.cjs`） | 合併後補 | 合併後補 | n8n 的 webhook、chat、form 連線也拒 loopback（`SSRFProtection.createPinnedAgents`，和 HM-20 同一個 `WOOW_MCP_DENY_LOOPBACK` 變數；負責人 2026-11-25 定） | 子程式不帶那個變數，`createPinnedAgents` 與 `createPinnedFetch` 是 n8n-mcp 原本的函式（測試逐字比對），三種連線照舊 permissive 全放行 |

要用一句話交代第 4 節（可選；主對話補寫，照計畫 §3.3、§7.1）：

```text
- This image also carries the groundwork for multiple profiles per add-on (PRs #91, #93, #95, #99, #101–#104, #107, #110, #111 and #114). It stays switched off for this add-on: requests, responses, the admin panel and the files in `/data/mcp` are unchanged apart from the changes listed above.
```

0.4.14 的六個產品與 Headscale 0.4.19 的 CHANGELOG 都寫了這一句；Odoo、LiteLLM、Nextcloud、EMQX 的 0.5.0 不寫（開通之後這些片都看得到，照第 7 節逐項寫；HM-19a）。n8n、Hermes（0.4.15）與 Headscale（0.4.20）寫了下面第二句（2026-11-25 維修版），PR 清單改成 #108、#112、#116 加上「Odoo、EMQX、LiteLLM 與 Nextcloud 在 #136、#137 合併的多帳號工作」；火車 B 之後三個產品都開通，這兩句只剩 OpenDesign 的來源版本用得到，下一次它升來源版本時不寫。其他產品的下一版只交代那之後合併的片：映像裡多帶、開關關時看不到的是 #108（A8 以外；
不受開關管，第 4.1 節）、#112（A9 以外）、#116（#109 不在映像裡）、#129（HM-25：n8n 的 runtime 收斂不受開關管，第 4.1 節；其餘受開關管，第 4.2 節）；HM-22 合併後也在其中（第 4.2 節；PR 號合併後補，建議句的 PR 清單跟著加）。建議句（HM-18 補寫；HM-25 合併 `claude-delivery` 時加 #129）：

```text
- This image also carries more groundwork for multiple profiles per add-on (PRs #108, #112, #116 and #129). It stays switched off for this add-on: requests, responses, the admin panel and the files in `/data/mcp` are unchanged apart from the changes listed above.
```

## 5. 發版時要另外驗的事（每個發映像的產品；計畫 §11.5）

1. 走完整的既有發版流程，不能只看單帳號黃金回歸（HM-05、HM-06 合併後的規定）。
2. 該產品的 HAOS P9 回歸（`docs/operations/ha-p9-kit.md`；要用主機的步驟照既有規定先取得負責人同意）。
3. 建置時的容器驗收（`supply_chain.py candidate` → `container_acceptance.py` 跑 `packaging/container_probe.py`）這兩段都要過，不要放寬：
   - 子程式 bearer 的直連 401 檢查（`assert_child_bearer`；n8n 驗 n8n-mcp 的同一個 child token）。
   - HM-13a 的 root 還原樹（Supervisor 式還原後的啟動：標記在、還原項目改回 10001、`state.json` 位元不變）。
   - 0.4.14 與 Headscale 0.4.19 的 candidate（2026-11-18，GitHub 託管機器）已在真容器跑過這兩段，都通過（`docs/operations/release-decision-0.4.14.md`
     第 1a、1b 項）。之後 HM-13b、HM-13c、HM-16 改了還原階段的檢查：守門刪掉標記、留下還原提示（A8、A9），log 裡 `re-owned N` 與守門的
     `KEPT_NOTICE` 各剛好一行、守門沒有別的行（`docs/operations/acceptance.md`）。下一版的 candidate 是第一次在真容器跑這些新檢查；失敗時先查
     探針、entrypoint 與守門（HM-06 筆記第 12.3 節、HM-13a 筆記第 11 節、HM-16 筆記），不要放寬。（2026-11-19 HM-18 改寫：原本寫「還沒在真容器跑過」）
   - 火車 B（Hermes、n8n、Headscale 0.5.0）的 candidate 是這三個產品第一次在真容器跑**多帳號階段**（建兩個額外帳號、三個子程式在 3000、18000、18001、每個帳號的 bearer 與路由、SIGKILL、30 秒內停止、還原階段的守門），
     本機沒有 Docker：只有 `packaging/test_container_probe.py`（`TrainBProductsTests`）與 `packaging/test_container_profiles.py`（`TrainBCommandLineTests`、`TrainBProfileFixtureTests`）的單元測試和真子程序的測試。
     最可能出問題的地方：`MULTI_PROFILE_PROBE_SECONDS`（360 秒）的餘裕（Headscale 的子程式啟動最慢，約 6 秒）、n8n 三個節點子程序的記憶體與 `/tmp` 目錄（tmpfs）、探針的 mock 要用私有橋接位址（`container_profiles.private_mock_host`；
     開通後 loopback 後端會被拒）、七路版本運算式第一次由 GitHub 算。失敗時先查探針與 entrypoint，不要放寬。
4. HA Core 版本：管理員驗證逐版審過到 2026.12.3（#81、#120、A10、A13），並自動放行已審查月份的後續修補版（2026.11.4、2026.12.4 起；A10）。目標 HAOS 的 Core 是新月份的版本（例如 2027.1.x）
   或預覽版時，要先補審（計畫 §11.3 的升版 PR 清單：`Hc/ha_role.py` 與 `docs/ha-role-core-contract.md`），不然面板拒絕每個請求。
5. HM-31 的預算常數是暫定（契約第 5 節）。那裡的「HM-19c 放行條件」（在目標硬體量閘道＋子程式的放大倍數與 MemAvailable，不過就不能發版）
   是為 Odoo 首發寫的，但 A5（HM-31，#105）不受開關管，任何產品下一版都會帶出去。HM-19c 量測之前要發版，先請負責人決定要不要先量。
6. 版號資料 7 處照 `docs/operations/release.md`「升版時要改的版號資料」；readiness 只認該產品自己的
   `docs/operations/release-decision-<產品>-<版號>.md`（HM-17）。
7. 發版鎖：同一時間只有一個凍結中的升版 PR（含其他產品的修補版；計畫 §11.5）。
8. 根目錄 `CHANGELOG.md` 照前例寫這一版包含哪些 PR（例如 0.4.13 那段的「Includes the merged post-0.4.12 source changes in PRs #73–#75」）。
9. J1900 指令集檢查（DQ-42，負責人 2026-11-17 定每次發版都跑）：QEMU user-mode `-cpu Nehalem` 跑候選映像（做法見
   `docs/operations/release-decision-0.1.7.md`「0.1.8 待辦」最後一點）。

## 6. 還沒合併、合併後要來改本檔的片

目前沒有。2026-11-17 這裡列的四片都已合併：#108（HM-13b，`f5e296f`）、#112（HM-13c，`e108a12`）、#116（HM-27，`fcd0b22`）、
#109（HM-16，`c90b214`）。它們合併時沒改本檔；HM-18（2026-11-19）照這一節原本寫的「合併時要改本檔的地方」補了：第 1 節 A8（HM-13b）、
A9（HM-13c），第 4.1 節 HM-13b 的其餘部分與 HM-16，第 4.2 節 HM-13c 的其餘部分與 HM-27。之後的片照檔頭「怎麼更新」在自己的 PR 裡改。

2026-11-25 加一片（預計下一版，還沒開）：**n8n 補認證被拒退避**（內容與建議句見第 3.2 節）。它合併時在自己的 PR 改本檔：第 3.2 節的「下一版要做」改成「要寫」（句子已備好）、總表 n8n 列的最後一欄改回「無」，並同一個 PR 拿掉契約的 n8n 例外。

## 7. 開通某個產品的那一版（升版片把它加進 `MULTI_PROFILE_PRODUCTS`；2026-11-19 HM-18 加）

- **誰讀**：開通某個產品的升版 PR（Odoo 是 HM-19a，之後 HM-21～HM-26）。第 1～6 節照舊（不受開關管的共通項）；這一節是「開通」才出現的改變，
  只寫進被開通的那個產品。**2026-11-25 火車 B 之後，七個商店產品都已開通（OpenDesign 商店停用、Odoo Manage 已下架，DQ-28 不開通）**：
  這一節的項目都已逐項寫進各產品的 CHANGELOG 與 DOCS，留著當緊急關閉版再開通、或日後有新產品要開通時的清單。
- **CHANGELOG**：契約第 1.4 節（計畫 §7.2 的完整清單，HM-18 定稿）逐項寫進該產品的 `addons/<產品>/CHANGELOG.md`，只有預設帳號的安裝也看得到。
  標「Headscale 除外」的點（Origin 政策：第 5、10、19 點）開通 Headscale 時不寫（HM-26）。第 4.2 節各片的「映像多帶了什麼」在開通那一版變成看得到的
  改變，以第 1.4 節的寫法為準。
- **DOCS**：`addons/<產品>/DOCS.md` 照 repo 的 `docs/operations/clients.md`、`guide.md`、`update-backup-rollback.md` 的多帳號段落改寫（HM-18 寫的是
  repo 層的文件；產品 DOCS 與 README 只在升版 PR 改，計畫 §11.1）。
- **開通後會變錯、要一起改的句子**（FM-94；計畫 §17 交 HM-18、HM-19a）：改成「每個帳號一組後端、一把權杖；同產品可多帳號（不宣稱多租戶）」，
  並補該產品的帳號上限與注意事項：
  - 根目錄 `README.md` 第 46～47 行「每個 Add-on 一組後端、獨立 token／資料／版本；不宣稱多租戶或同產品多 profile」：第一個開通的產品就要改，
    寫明哪些產品開通了。
  - 被開通的產品的 `addons/<產品>/DOCS.md`：「一個 Add-on 只有一組後端：…」（Odoo 第 26 行；n8n、Hermes、EMQX、LiteLLM、OpenDesign 同一句）、
    Nextcloud 的「一個 Add-on 只有一個 Nextcloud 帳號」、Headscale 開頭「填入一台 Headscale 控制伺服器的網址」那段。
  - `addons/n8n/DOCS.md` 第 55 行「所有 client 共用 20 個同時 session」：開通後每個帳號有自己的子程式。HM-25 照實際行為寫好了改法（第 3.2 節；
    功能片不改 `addons/`），由開通 n8n 的升版 PR 改。
  - `addons/nextcloud/config.yaml` 的 `description`「one Nextcloud account」（HM-22）。
  - 面板 `packages/mcp-admin-ui/src/contracts.js` 的 Headscale 說明「這個 Add-on 只管理同一個 Headscale 執行個體」（HM-26；面板改了照規則重算帳本）。HM-26 已改：開通後（面板有帳號時）「後端設定」顯示每帳號的說明（`connectionHelpFor`），沒開通照今天逐字；帳本已重算，升版片不用再改（第 3.8 節 HS2）。
- **`upgrade-notes.yaml`**：照 `AGENTS.md` 第 3 點，升版比對要求時才建；建的話內容照計畫 §7.3：契約第 1.4 節的全部項目、回退的三條路
  （`docs/operations/update-backup-rollback.md`「回退與緊急關閉」）、還原守門的涵蓋範圍（同一份文件「涵蓋範圍」一點）。
- **兩個位元組變化**（HM-10 審查 S-6；契約第 1.4 節第 4 點、第 3.1 節；HM-18 在本機用 8099 的兩種方法表核對過）的 CHANGELOG 建議句
  （HM-18 補寫；英文最後由升版片定）：

  ```text
  - Admin API (port 8099), once multiple profiles are switched on for this add-on: a PATCH or DELETE request that fails the identity check (for example one without the CSRF header) now gets HTTP 403 `{"error":"request denied"}` from that check (HTTP 400 with the same body when its `X-Ingress-Path` header is malformed) instead of HTTP 405 `Method Not Allowed`, because the identity check now runs before the method check.
  - Admin API (port 8099), once multiple profiles are switched on: a request with any method other than GET, HEAD, POST, PUT, PATCH and DELETE (for example OPTIONS) still gets HTTP 405 `Method Not Allowed`, but its `Allow` header now lists six methods instead of four (`PATCH` and `DELETE` are added). The order of the methods in that header has never been fixed.
  ```
- **其他項目的原句**：各片筆記交給升版片的句子，用的時候以契約第 1.4 節的事實為準：HM-20 筆記第 13 節（後端網址不能填 loopback，中文）、
  HM-12 筆記第 15 節（換身分換 token、新來源重填秘密、503 時重啟後確認網址）、HM-27 筆記第 13 節（Origin 清單）、HM-09 筆記第 13.2 節
  （§7.2 要補的六點）、HM-13b 筆記第 13 節（還原會變的事）、HM-22 筆記第 9.5 節（Nextcloud 開通那一版自己的句子與同一個 PR 另外要改的檔，
  第 3.6 節；HM-22 合併 `claude-delivery` 時補）。
- **發版時另外驗**：第 5 節，加上計畫 §10.6（Odoo 首發標準）與 `docs/operations/acceptance.md` 的多帳號驗收；容器驗收的多帳號階段第一次真跑是
  HM-19a 前的乾跑；Hermes、n8n、Headscale 第一次在真容器跑是火車 B 的 candidate（第 5 節第 3 點）。


### 2026-11-20 EMQX 子程式政策候選

（2026-11-23 起已寫進 EMQX 0.5.0 的 CHANGELOG。）

依使用者指示，EMQX 子程式每次列出或呼叫工具讀取並驗證本帳號 state，拒絕停用工具、操作與未授權寫入；state 不安全、損壞或身分不符時關閉。固定唯讀健康探測保留；政策儲存仍重啟本帳號子程式。未發布、未合併。

**火車 A 審查 F-1（2026-11-23）修正**：帶 `EMQX_MCP_STATE_PATH` 時，子程式**不再**改用空的 `ToolGate`。環境閘（`EMQX_MCP_READONLY`、`EMQX_MCP_DISABLED_TOOLS`）在每個模式都照常生效，`PolicyMiddleware` 是疊在上面的第二層（即時讀 state），不是取代。所以 `child_spec` 設的兩個環境變數仍然有作用，防線維持閘道＋子程式環境閘＋子程式即時政策三層。單帳號、沒開通的行為不變（`tests/contract/child_spec_default.json` 的環境本來就含這兩個變數）。測試：`tests/test_emqx_child_gate.py` 在 EMQX 自己的 venv 以映像相同的 `PYTHONPATH` 起 server，證明有 state path 時 READONLY 與 DISABLED_TOOLS 仍擋住註冊，同時證明該 venv 能 import `mcp_admin_core.products` 與 `emqx_child_policy`（`apps/emqx/Dockerfile` 複製 `packages/mcp-admin-core` 並把它放進 `PYTHONPATH`）。

- **Odoo 已照本節寫（HM-19a，2026-11-19）**：`addons/odoo/CHANGELOG.md` 0.5.0 段（契約第 1.4 節 20 點，依面板與管理 API、8081、子程式與健康、
  後端設定、資料與還原分段；兩個位元組變化照上面的建議句，拿掉「once … switched on」，因為那一版就是開通的版本；A8、A9 併進還原那兩點）、
  `addons/odoo/DOCS.md`「多帳號（0.5.0 起）」與第 26 行那句、`addons/odoo/README.md`、根目錄 `README.md` 第 46～47 行、根目錄 `CHANGELOG.md`、
  根目錄 `upgrade-notes.yaml`（人讀的條目，計畫 §7.3；`addons/odoo/upgrade-notes.yaml` 照 `AGENTS.md` 第 3 點，等升版比對要求才建）。
  `addons/odoo/config.yaml` 的 `description` 沒有「一組後端」的字句，沒改。之後開通的產品照同樣的分段寫，Headscale 拿掉 Origin 的點（第 5、10、19 點）。
