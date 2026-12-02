# HA Odoo 20 帳號候選來源（2026-12-02）

範圍：`woow_mcp_odoo` 0.5.3 候選，HA 獨立實作；不複製 PaaS 整檔，不依賴 PaaS 的 merge。只有 Odoo 升版與增加帳號配額。這份紀錄不是映像、HAOS 或發佈核准。

## 來源與工作隔離

- 基準：`WOOWTECH/Woow_ha_mcp_addons` 的 `claude-delivery`，`ef585ffc288262a32c4276031b23240bc379ecd6`；沒有使用落後的 GitHub default `main`。
- 穩定基準：`woow_mcp_odoo-v0.5.2`，`7dbec9ae84ae8ed6bc4b8a60e250ab24d2ef77ec`。
- 專用 checkout：`/data/pi-agent/home/work/ha-mcp-20-accounts-20261202`；本地分支 `release/odoo-0.5.3-20-accounts-20261202`。本工作不 push、merge、deploy、建置或執行 OCI，也不開代理。
- Remote refs 未發現 Odoo 0.5.3 tag／release branch 衝突；GitHub API 匿名存取受限，registry tag 是否可用仍由實際 release gate 重查，不能由本地 refs 推論。
- 每次 clone、相依安裝與測試資料操作先執行 storage guard，預估額外 0.1–3 GiB，保留至少 30 GiB。相依安裝在本 checkout；Odoo 的兩個 wheel patch 先將 uv hardlink 複製成獨立檔案再改，沒有修改共享 runtime／cache。
- 所有 pytest 均由 `evidence/run.py` 指定本任務 `evidence/<suite>/tmp` 的唯一 `--basetemp`；不使用預設 retention。`evidence/manifest.json`、`provision-manifest.json`、`browser*-manifest.json` 記錄目錄、PID、命令與退出碼。證據不提交。Packaging unittest 的 pilot 測試明確要求輸出在 checkout 外，因此使用本任務獨占 `/tmp/ha-mcp-20-accounts-20261202-packaging`；沒有使用 pytest 預設暫存區。

## 實作與保護

- `profiles.py` 的索引上限及 Odoo 額外配額為 19；其餘產品的政策配額、每帳號配額與權限不變。UI 接受至多 20 列，保留所有格式、id、default、重複、名稱、port、狀態驗證。
- 保留完整 HA 資源公式：`256 + 76 + 20×100 + 150 + 512 + 221 + 352 + 64×16 = 4591 MiB`。這是准入推導，並非實測 RSS；4 GiB 拒絕額外帳號，5 GiB 可通過。未知／不足 RAM 保留全部帳號與 token，僅停用額外帳號；恢復容量後重啟可重新啟用。沒有照搬 PaaS 的較低門檻。
- 20 個帳號共享 8 個回覆 ticket／512 MiB；預設最多 3 個、額外各最多 1 個。GET streams 上限 176，逐 stream 仍為 2 MiB；保留 request amplification 20、保守 admission factor 64、解析／回應保護。8081 listener 上限 672；FD 估計 1384、soft target 1730；hard limit 不足照原邏輯只服務預設帳號。啟動仍最多同時 2 個。
- Refusal log 的有界 LRU 由 256 改為 512，避免 20 帳號的 320 個正常情況立刻逐出彼此；節流時間、遮罩與每帳號日誌上限不變。
- Restore record 上限由 1 改為 2 MiB，容納 20 個接近 64 KiB 的帳號狀態再加 10 個 orphan；超限仍拒絕，格式／版本不變。Restore／revoke-all 撤銷所有 20 個 token，全部 child token 更新。
- 20 帳號正常重啟回歸發現：舊 manager 只登記開機時的 extra，面板新增的 store／HTTP client 沒在關閉時釋放。改為關閉時列舉所有仍登記的 extra，逐一關閉；刪除過的 entry 不留在 callback 中。保留先平行停止所有 child、任一 close 失敗仍繼續關閉其餘的行為。
- 核對周邊：健康檢查錯開時間按 19 配額重算；FD、stream、索引 encode、管理 API、warning cache、20 份日誌、20 子程序關閉、20 token lookup 與 UI fixture／瀏覽器案例同步。保留 unrelated token history 5 筆、其他產品配額、port 池 100、restore tree 512 entries／8 levels、inflight table 512 等原上限。
- 8 個列管 runtime 檔的 SHA-256 與說明同步於 [runtime-patches.json](runtime-patches.json)。沒有改 launch/runtime tool handlers，不需重產工具面；工具清單檢查零漂移。

## 本地驗證

Python 3.13.15、Node 22.23.5；CI pin 為 Python 3.13.16／Node 26.13.1。這台機器沒有 Docker、HA CLI 或 sudo，不聲稱完整 CI 或實機驗收。

| 驗證 | 結果與證據 |
|---|---|
| 核心、profile、request/stream、restore/revoke、管理 API、Origin、Odoo 多帳號／身分輪替（21 個檔） | 996 passed、1 deselected，225.58 s；`evidence/core-regressions-04/results.xml`。Deselected 為需要 root 的 UID10001 store owner 證明，留 CI，未修改斷言 |
| Packaging 全套 unittest，含新 OCI 入口的 storage／protocol／failure-path 測試 | 407 tests，402 passed／5 skipped（root ownership 案例）；41.075 s；`evidence/packaging-all-02/output.log` |
| Node UI 單元測試 | 127 passed；`evidence/ui-tests-02/output.log` |
| Playwright 帳號操作回歸 | 20 passed（1.4 分鐘），包括 UI 選取所有 20 列、建立第 20 個、拒第 21 個與窄畫面；`evidence/browser-profiles/output.log`；fixture child 已正常關閉／reap |
| UI build／closure | PASS：434 byte-identical fonts、435 本地引用、6 licenses；`evidence/ui-build-01`、`evidence/ui-closure` |
| 新 OCI twenty-account probe 單獨測試 | 10 passed；`evidence/packaging-odoo20-02/output.log`；沒有啟動 OCI |
| 全部 `test_odoo_*.py` 與 reply／inflight／child resources／provenance／upgrade 補充套件 | Odoo 168 passed；其餘 327 passed、6 個 upgrade-hook 案例遇 AF_UNIX 路徑過長（下述重驗通過）；`evidence/odoo-protections-01/results.xml`。與核心套件有重疊，不相加冒充獨立測試數 |
| Store upgrade hooks 全檔重驗 | 24 passed，18.99 s；`evidence/h2/results.xml`。任務專用 plugin 只將 `tmp_path` 產生名稱縮為 `cN`，仍在 `evidence/h2/tmp`；不改測試／產品邏輯或網路保護，解決長 checkout 路徑超過 Linux AF_UNIX 108 bytes 的限制 |
| Ledger／tool inventory | 三帳本 186／70／160 個摘要零漂移、無缺檔、無待安裝項；Odoo 41 工具與其餘產品工具面不變 |
| Secret precheck | 釘版 gitleaks 8.28.0：本分支 commit range、HEAD source tree、完整 Git history 零命中；最終 commit 再驗，輸出 `evidence/secret-final-*/output.log`。沒有新增 scanner 例外 |
| 來源 admission／其他靜態檢查 | `packaging/validate.py`、`git diff --check`、修改文件的相對連結與本產品 release-record 格式通過；以本地 SHA／release ref 模擬 `check_release.py` source-input admission 通過，沒有執行遠端 environment／registry gate |

初次 red tests 如預期擋在舊 6 列／5 extras／1 MiB record；首次綠測試暴露上面的關閉漏登記，修正後通過。早期測試另有未安裝 runtime／未 build UI，以及 task 目錄繼承 setgid、pilot 輸出必須在 checkout 外等問題，均以本任務安裝／目錄修正解決，不改驗證條件。中止過一次未備妥環境的廣泛套件，只終止該測試自有 process group，不計為通過。

20 帳號 token lookup：cached mean/p95 270.3/284.0 µs、unknown 272.8/283.3 µs、全部 state 重讀 2365.0/2646.7 µs；是本機量測，非 HA 硬體結果。

## PR #143 source CI 修正（2026-12-02）

主流程推送 `d727aade9f1a22621293a91010035b1d8300a1c3` 後，[WOOW addon release 46907348775](https://github.com/WOOWTECH/Woow_ha_mcp_addons/actions/runs/46907348775) 的 `checks` 在 packaging unittest 出現 1 error（407 tests、5 skipped），尚未執行 `packaging/unit.sh`。`test_n8n_runs_the_stage_and_checks_each_profile_s_catalog` 用 Odoo 作為非 n8n 對照，誤入新 20 帳號 stage，讀取 runner 不存在的 `/sys/fs/cgroup/memory/memory.limit_in_bytes` 而拋出 `FileNotFoundError`。先前本地有 cgroup 檔，5 GiB 不符的 `AssertionError` 被測試 harness 收集後忽略，造成該案例假通過。

修正只涉及測試：通用三帳號 harness 改以其餘五個產品作對照，並逐一斷言沒有收集到失敗；Odoo 專屬 stage 測試另斷言從未呼叫 n8n catalog 檢查。實際 OCI 的 cgroup／5 GiB／20 帳號保護及 workflow 不變。先加失敗斷言的 red case 確實失敗（`evidence/pr143-catalog-red-01/output.log`），修正後兩個受影響檔共 **71 tests 通過，19.831 s**（`evidence/pr143-packaging-green-01/output.log`）。`packaging/validate.py` 與三帳本零漂移檢查通過（`evidence/pr143-validate-01`、`evidence/pr143-ledger-01`）；沒有重跑完整 core／UI／packaging，也沒有建映像。

同次 run 的 `readiness` 是 `ghcr.io/woowtech/amd64-mcp-odoo:0.5.3` 匿名拉取 HTTP 404；`Upgrade comparison / runtime` 與 `/ compare` 同樣因未發布該映像失敗。[Release train 46907349221](https://github.com/WOOWTECH/Woow_ha_mcp_addons/actions/runs/46907349221) 通過。主流程需先推本修正、以更新後完整 PR head SHA dispatch `release.yaml`（`app=odoo`、原 `release/*` 分支）；candidate 通過後仍由 owner 實際批准 `public-release`，發布映像並補實證紀錄後才重跑 readiness／升級比較。本地修正不代表這些遠端關卡已通過。

## 實際 OCI 20 帳號入口與未完成關卡

原有 `container_profiles.stage` 只建 default + 2 extras，不能驗收 20。現在 GitHub `release.yaml` 的 `supply_chain.py candidate` → `container_acceptance.py` → `container_probe.py` → `container_profiles.stage` 對 Odoo 必定進入 [container_odoo_twenty.py](../../packaging/container_odoo_twenty.py)。不用新 workflow 或手動追加測試，不影響其他產品原本三帳號探針。

Odoo Docker invocation 固定 `--memory=5g --memory-swap=5g --cpus=2`，probe 總限時 900 s；每次等 20 child listening 至多 180 s。執行真 packaged entrypoint，停機建立 default + 19 的合成帳號，真實啟動 20 個 Odoo child，逐一及全配對驗證 Bearer／secret URL、session 與 child bearer 隔離；SIGKILL 最後一個 extra 後驗恢復且其他 PID 不變；正常重啟後再全數驗證 token、state、index 不變；Supervisor-style restore 後驗 20 token 撤銷、20 child token 更新、所有舊憑證遭拒，停止仍須 30 s 內且無 orphan。

Job log 的 `PASS Odoo twenty-account OCI/mock:` JSON 輸出帳號數、首啟動／正常重啟時間、停止時間、cgroup peak MiB、OOM kill 數（必須 0）、ready 後非預期 child restart（必須 0）、tree entries 及總時間。保留實際數字後才能填結果；本地不填 PaaS 的數字代替 HA。探針的 mock backend、停機 storage fixture 不代表真 Odoo／HA Ingress／Supervisor 管理 API 驗收；HTTP 建滿與拒 21 另由 core 與 browser 測試驗證。

發佈順序、人為 gate、候選自動流程與待填證據見 [0.5.3 發佈紀錄草稿](../operations/release-decision-odoo-0.5.3.md)。

## 候選 supply-chain 診斷（2026-12-02）

主流程推送 `6b9f5461e312d33b84f1ad0552d845a8c5cc2d2b` 後，source run
[46911494406](https://github.com/WOOWTECH/Woow_ha_mcp_addons/actions/runs/46911494406) 的 `checks` 與
[release run 46911503961](https://github.com/WOOWTECH/Woow_ha_mcp_addons/actions/runs/46911503961) 的 `gate` 均通過：
各為 packaging 402 passed／5 skipped、browser 174 passed、Python 7251 passed／0 skipped。
Source workflow 整體仍因未發布 0.5.3 的 readiness／upgrade comparison 失敗；不能將 source checks 的成功寫成整體成功。

Release 的 candidate job `143600563839` 確實完成 HA Odoo 20 OCI/mock：20 帳號、5 GiB／2 CPU、
112.96 s、首啟動 18.51 s、重啟 18.94 s、peak 1312.1 MiB、OOM 0、非預期 child restart 0、
restore 撤銷 20、watchdog 恢復 1。建置 image ID 是
`sha256:f38484a2260869e20f03f96bf485da6a6390260a47650f35541da0e3cab69d47`。
這是該次 run 的實際 container/mock 證據，沒有 HAOS／真後端驗收聲明。

同一 candidate 在 OCI 完成後以 `supply-chain gate CLOSED`、exit 1 結束。既有 log 沒有階段、例外類型或精確原因；
J1900／handoff／artifact upload 均未執行，run 的 artifact 數為 0，publish skipped，未到 owner approval。
不由輸出時間差推測是哪一個 scanner；父程序 stdout 可能緩衝。當時釘版 gitleaks 對本地該 SHA 的增量、HEAD tree、
完整已取得 history 預檢通過，也不能據此排除遠端 refs／image layers／SBOM／CVE／license 問題。

本次只修改 [supply_chain.py](../../packaging/supply_chain.py) 的診斷邊界及 CLI，附
[離線回歸](../../packaging/test_supply_chain_diagnostics.py)。失敗時 stderr 保留一行固定前綴與 JSON，仍 exit 1，例如：

```text
supply-chain gate CLOSED; {"code": "tool-timeout", "schema": 1, "stage": "grype-db-update", "status": "closed"}
```

上例只是格式示例，不是本次失敗原因。所有輸出欄位只接受程式內固定詞彙；未知例外為 `unexpected-error`，
不格式化 exception／cause／context，不輸出 scanner stdout/stderr、原始 JSON、secret matches、檔名、套件值、環境或 token。
診斷行不是通過證據，也不加入或取代既有 candidate receipt／artifact。

| 階段 | 可判別的失敗 |
|---|---|
| `source-preflight`、`source-secrets`、`history-secrets` | Git 前置條件與兩次獨立掃描；nonzero 是 `tool-exit`，不臆測為已證實 secret 命中 |
| `image-export`、`image-layers`、`image-secrets`、`evidence-secrets` | 映像匯出、逐層綁定／解包、layer 與保留證據掃描；未核准的 report 是 `secret-findings` |
| `sbom-generation`、`sbom-validation` | Syft 執行失敗與 JSON／image／scope 綁定驗證失敗 |
| `grype-db-update`、`grype-scan`、`grype-report`、`grype-db-validation` | DB 下載、掃描、report 結構／版本、DB schema／checksum／freshness；可區別工具錯誤與 DB 過期 |
| `licenses`、`cve-policy` | `license-missing`／`license-denied`、`cve-blocked`；判定順序與 owner 已核准的 policy 完全保留 |
| `scanner-integrity`、`candidate-preflight`、`container`、`bundle-verification`、`image-verification`、`evidence-export` | 工具摘要、來源／映像身分、OCI、證據綁定及匯出失敗 |

未修改任何 scanner pin、triage、license／CVE policy、workflow、owner environment、first-attempt 或 build-route 控制。
結構比對確認原有 62 個 `require` 條件與所有工具命令的 AST 相同；掃描範圍、先後順序與 report 擦除仍保留。
只有非 runtime 的 packaging 程式有變更，無新增 runtime ledger 項目。

定向驗證：舊 CLI 兩個 red case 如預期缺少診斷；修改後診斷／既有 supply-chain／secret triage 共 **33 passed**
（`evidence/supply-diagnostics-green-01/results.xml`）。其中以實際 candidate orchestration 加離線工具回應注入 15 種失敗，
均 exit 1、不匯出 pass receipt、不印 candidate PASS，並確認下游掃描不會在前置失敗後繼續。
測試涵蓋惡意例外字串、原始 stdout/stderr、環境值、ANSI／GitHub annotation 字元、非字串診斷欄位與 hash report 擦除。
Handoff／registry／release admission／validator／secret-precheck 相依回歸 **60 passed**
（`evidence/supply-diagnostics-consumers-01/results.xml`）；J1900 證據拒絕／CLI 相容性 **2 passed、41 deselected**
（`evidence/supply-diagnostics-j1900-01/results.xml`）。本次合計 95 個定向測試通過，沒有重跑完整 core／UI／packaging。
pytest 全部使用各自任務 evidence basetemp。`packaging/validate.py` 與三帳本 186／70／160 個摘要零漂移檢查通過
（`evidence/supply-diagnostics-validate-01`、`evidence/supply-diagnostics-ledger-01`）。

這項變更不能回溯還原先前已清除的 scanner payload，也未證明 supply-chain 已通過。主流程 review／push 新 commit 後，
需以新完整 SHA 在既有 release 分支開新的 `release.yaml` first attempt；讀取該次固定診斷後修正真正原因。
完整 candidate 通過後才進入 owner 的 `public-release` 實際 approval；其後仍須 published-image readiness、upgrade comparison、
`check-approved`、`claude-delivery` PR merge、stable／Store 流程。

後續 `575e3280` 的 [run 46926089536](https://github.com/WOOWTECH/Woow_ha_mcp_addons/actions/runs/46926089536)
已取得固定原因 `cve-policy / cve-blocked`，且該 SHA 的 20 帳號 OCI/mock 再次通過。
已發布 0.5.2 SBOM 的同版 Grype 重掃、與失敗候選依賴比對、PAM／zlib 五包修補及已驗證 Debian snapshot
見 [2026-12-02 OS 安全修補紀錄](ha-os-security-20261202.md)。依賴修補後仍需新的 exact candidate，沒有放寬 policy／triage／release controls。
