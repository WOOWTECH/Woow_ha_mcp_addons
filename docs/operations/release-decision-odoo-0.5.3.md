# Odoo 0.5.3 發佈紀錄草稿

`woow_mcp_odoo` 0.5.3：預設＋19 額外帳號。**僅來源候選，未發佈、未核准、未驗收 HAOS。** 本檔供主流程補上實際結果，不是發布 clearance。

來源：`claude-delivery` `ef585ffc288262a32c4276031b23240bc379ecd6`，本地分支 `release/odoo-0.5.3-20-accounts-20261202`；穩定比較基準 `woow_mcp_odoo-v0.5.2` `7dbec9ae84ae8ed6bc4b8a60e250ab24d2ef77ec`。[實作與本地證據](../provenance/ha-odoo-20-accounts-20261202.md)。只有 Odoo 的七處版號來源改為 0.5.3；其他產品版號、配額不變。

## 主流程接手

1. Review 本地 commit，確認發版鎖及 0.5.3 tag／registry 沒衝突；push 此 `release/*` 分支並開對 `claude-delivery` 的升版 PR。不得改推 default `main`。
2. 確認 PR 的 source checks，凍結 head；以完整 head SHA 作為 `source_sha`、`app=odoo`，在同一 release 分支 dispatch `.github/workflows/release.yaml`。首次 attempt 才可接受；失敗後修正來源需新 SHA 與新 dispatch，不能 re-run 舊 approval。
3. 候選自動完成：來源／環境 gate、全套 unit/browser/package tests、GitHub-hosted amd64 build、**20 帳號 OCI/mock**、secret/SBOM/CVE/license gate、J1900 check、同一 image ID handoff 與證據 artifact。這裡不另開 dind／OCI build。
4. **真正的人為 gate**：owner 檢查該次 candidate、source SHA＝PR head、版本與 image ID、首次 attempt、未過期 artifact，再在 GitHub `public-release` environment 實際批准。代理不呼叫 approval API，不填假 approved。本次 `packaging/` 新增 20 帳號驗收並修改 invocation／測試，超過通常「只改版號」範圍；owner 核准前需覆核這些差異，既有 environment／supply-chain／release gate 程式未鬆綁。
5. Approval 後自動驗審查紀錄、載入已驗同一 image ID、核對證據及 unused tag、推 GHCR，匿名 pull 與 digest 核對；記錄 workflow run／source SHA／image ID／published digest。
6. 補本檔實際 OCI 與授權 HA 驗收結果；PR `readiness`（image 可匿名拉取及本產品紀錄）與 `Upgrade comparison / compare` 通過。比較包括既有已發映像與候選的漏洞／設定／升級啟動；只有 comparison 要求才新增 `upgrade-notes.yaml`。紀錄存在本身不是驗收證明。
7. 主流程遵守現有 `check-approved`／required checks 後，才合併 `claude-delivery`；接續 stable Release `woow_mcp_odoo-v0.5.3` 與 Store sync。合併是上架動作，不可先合併再補候選。

## 待填實證

| 關卡 | 狀態 |
|---|---|
| Source SHA／PR | PR #143；已執行 `575e32803c700f810add539a4ef73c9f19e9079c`。本次 OS 依賴修補後需主流程 review 新 head 並 dispatch 新 first attempt |
| GitHub release run／candidate image ID | [46926089536](https://github.com/WOOWTECH/Woow_ha_mcp_addons/actions/runs/46926089536)：source gate 成功、candidate 失敗；image ID `sha256:206fd22e650748e16f97e44051483151091bd1b9cde0013d199ac035002bb820`，不是本次依賴修補後的映像 |
| HA Odoo 20 OCI（5 GiB／2 CPU） | 上述 SHA 實際通過：110.88 s、peak 1312.18 MiB、OOM 0、非預期 child restart 0、正常重啟 token 穩定、restore 撤銷 20。新 source 仍需再驗；不是 HAOS 驗收 |
| Supply chain／J1900 | 上述 run 以 `cve-policy / cve-blocked` 關閉；J1900／handoff 未執行。五包依賴修補及調查證據見 [OS 安全修補紀錄](../provenance/ha-os-security-20261202.md) |
| Owner public-release approval | 未批准 |
| GHCR digest／匿名 pull | 未發佈 |
| HAOS／Supervisor／Ingress、升級與備份還原 | 未執行；主流程依實際授權與可用容量安排 |
| Readiness／Upgrade comparison／check-approved | 未執行遠端 required checks |
| claude-delivery merge／stable／Store | 未執行 |

## 保護與回復限制

不把 PaaS 的 3 GiB 實測當成 HA 證據。HA 完整 20 帳號准入推導 4591 MiB，候選驗收先用 5 GiB；request／reply／FD／並行啟動保護保留。低 RAM 不刪帳號或轉動 token。0.5.2 只能讀 5 extras 的索引，建第 7 個總帳號以前保留相容備份；已有 20 帳號時不能直接以舊版讀新索引，回復要採相容備份與既有 restore review／token 撤銷流程。
