# Odoo 0.5.3 發佈與候選 HAOS 驗收紀錄

截至 **2026-12-03 00:41 UTC**，`woow_mcp_odoo` 0.5.3（預設＋19 額外帳號）的映像已經 protected release 流程發布，並在 HAOS 的獨立候選 add-on 完成本節列出的 13 人驗收。**PR 尚未合併，Stable Release／Store 上架與原有 add-on 升級尚未完成。** 實際 non-admin 與新原生備份 restore 的缺項見下文，不宣稱完整驗收全過。

## 已發布的精確來源與映像

- Build source：`378b1ade43abc336128ca7ef7e83318b64bfac97`；分支 `release/odoo-0.5.3-20-accounts-20261202`，[PR #143](https://github.com/WOOWTECH/Woow_ha_mcp_addons/pull/143) 的目標為 `claude-delivery`。
- [Release run 46934099341](https://github.com/WOOWTECH/Woow_ha_mcp_addons/actions/runs/46934099341)，`workflow_dispatch`、**attempt 1**、`app=odoo`、`source_sha` 等於上述 SHA；gate、candidate、publish 均成功。沒有在 GitHub release 流程外建 HA 映像。
- Tag：`ghcr.io/woowtech/amd64-mcp-odoo:0.5.3`。
- Candidate／published image ID：`sha256:49cc21d1e5269a404fa84418dc6bd5e65e2b0edc738668cbdb9b3f13f61b28f0`。
- Published manifest digest：`sha256:b3bd193df06d37f612c465fdc07e563649960ec3a882695e594cb54ac345e5a8`。
- 穩定比較基準：`woow_mcp_odoo-v0.5.2`，`7dbec9ae84ae8ed6bc4b8a60e250ab24d2ef77ec`。只有 Odoo 升版及增加帳號配額；其他產品版號、配額不變。

較早的 [46926089536](https://github.com/WOOWTECH/Woow_ha_mcp_addons/actions/runs/46926089536) 在 `575e3280` 因 `cve-policy / cve-blocked` 失敗。依 [OS 安全修補紀錄](../provenance/ha-os-security-20261202.md) 修補 PAM／zlib 五包後，以新的 378b 來源開啟上述 first attempt；不是重跑失敗 attempt，也沒有放寬 scanner policy／triage／pins 或 release gate。[實作與本地驗證紀錄](../provenance/ha-odoo-20-accounts-20261202.md) 保留當時的歷史狀態，本檔記錄後續發布結果。

## 實際批准與候選自動驗證

使用者明確授權「授權幫我核可」，**本次以該指示覆寫操作方式，由主線代理代 owner 呼叫 pending-deployment approval API**；不是 owner 在網頁手動點擊的聲明。批准前主線覆核 exact SHA／candidate／首次 attempt；`public-release` owner reviewer、branch restriction、無 admin bypass 及實際審查收據驗證均保留。2026-12-02 23:31:28 UTC 的 `approval.json` 驗到 User 165237880 的 approved=1、rejected=0；publish 於 23:31:53 UTC 成功。未偽造批准，也未更改受保護流程。

| 關卡 | 378b 實測結果 |
|---|---|
| Source gate | Packaging **417 tests**（40.461 s）；Python **7251 passed**、2 warnings（2687.34 s）。`unit.sh` 整步 47分21秒；UI/browser、inventory 及結果檢查亦完成 |
| Odoo 20 OCI/mock | **20 帳號、5 GiB／2 CPU、112.31 s、peak 1311.98 MiB、OOM 0、非預期 child restart 0**；首啟18.50 s、正常重啟19.14 s，正常重啟 token 穩定；restore 撤銷20、watchdog恢復1 |
| Supply chain | source/history/image secret、SBOM、CVE policy、license gate 均 PASS；162 packages，291筆掃描 match 經原政策判定，不是零CVE的聲明。固定 snapshot `20261201T194039Z` 的9包 exact pins 均存在於 SBOM |
| J1900 check | QEMU user mode、Nehalem CPU：core79、child83個可原生匯入模組於 QEMU 通過，smoke PASS；沿用既有 `_tkinter` native exception allowlist。這不是實體 J1900 驗收 |
| Handoff／publication | 同一 image ID 的206206464-byte archive完成 handoff；publish核對 bundle與映像後推送，匿名 manifest/config 與 workflow 的匿名完整 pull驗證成功，沒有 rebuild |

建置與發布 runner 為 GitHub-hosted Ubuntu24／classic overlay2；Docker client/server 28.0.4、Buildx v0.39.1。J1900 使用 qemu-user-static `1:8.2.2+ds-0ubuntu1.18`；scanner為 Gitleaks8.28.0、Syft1.54.0、Grype0.120.0。

Published evidence artifact `15667053086`（1,951,146 bytes），SHA256 `227cbe7a5964a5354984599806180c2112a7c6fdbbc2742f4828d704e821a01b`，已驗下載 checksum及 `supply_chain.verify_bundle`。內含 candidate／published provenance、SBOM／scan summary、J1900、handoff與 approval 收據；是 **unsigned protected-workflow receipt，不是 signed attestation 或 SLSA 認證**。

## 真實 HAOS：獨立候選的13人驗收

受測為 `68ed099e_woow_mcp_odoo` 0.5.3，執行中 image ID 符合上述已發布值；Supervisor2026.11.0、Core2026.7.2。原有 `1b7b4ce7_woow_mcp_odoo` 0.5.2 仍 stopped、保留原備份；**此為 branch repository 候選並存安裝，不是原 add-on 的0.5.2→0.5.3升級結果**。

- 真實 owner 身分及合法 Ingress session 已驗。13個獨立 Odoo 身分完成設定，default對應UID2；公開 HTTPS 驗證於 **00:22:26 UTC** 完成：13個實際 UID／自身讀取、每人41 tools、ACL檢查、偽造 profile header不換身分、156個跨 session拒絕；13 sessions清理、cleanup failure0。業務呼叫為唯讀；ACL檢查不是實際建立／修改／刪除業務資料的驗收。
- 公開入口裸 MCP401、無效私密路徑404、管理API不公開；直連管理port403。這些結果不等同真實 non-admin的 Ingress角色驗證。
- 共用 endpoint於 **00:30:07 UTC** 經真owner Ingress、fresh CSRF及AdminApi CAS保存；proof為 `status=verified`，**13個 token hash、profile index及child launch revisions全數不變**。沒有重跑 provisioning、輪替 token或將MCP token當管理憑證。
- 候選設為 `boot=auto`、`watchdog=true`，備份後再核對仍 started。新原生加密 partial backup **`5f1b95c4`** 的匯出於00:32:25 UTC驗證，20,480 bytes，SHA256 `d28f00fd9fc72027b1440f9ed097f29ddadcaf104978f9684f95dd3f4ced35d0`；原生副本保留。**這份新備份尚未實際 restore**，匯出完整性不等於還原成功。
- 原生 cold backup／服務恢復期間共49次無憑證HTTP採樣：48次401、1次502；含不可用採樣的觀測視窗8.505221 s，**不是精確停機時長**。
- 備份後再驗於 **00:35:51 UTC** 完成、主線程序exit0：13人UID／自身讀取／ACL、41 tools、156跨session拒絕再次PASS，13 sessions清理、failure0；13個 token hash逐一等於備份前。

**保留的缺項／範圍界線：** 真實 non-admin帳號對 Ingress面板／管理API的拒絕尚未測試；新原生備份實際restore尚未做；原Store add-on升級與後續13人資料遷移／驗收屬主線未來步驟。CI20帳號不等於本機已建滿20；PaaS／Podman有5個tool annotation差異的修正仍待完成，不宣稱三平台完全一致。

## 證據位置（不含憑證）

以下為操作工作區保留的證據路徑，不是本repo提交的檔案；本紀錄不附原始API key、token URL、Ingress cookie、帳號姓名或備份解密材料。

- HA任務工作區 `ha-mcp-20-accounts-20261202/`：`evidence/release46934099341-candidate-evidence-01/verified-candidate.json`、`evidence/release46934099341-published-evidence-01/verified-publication.json`；完整可下載工件見上述release run。
- 主線工作區 `mcp-20-accounts-evidence-20261202/`：`parity-ha-public-first.json`、`parity-ha-after-native-backup.json`、`ha-thirteen-native-backup-completed.json`、`ha-thirteen-native-backup-export.json`、`ha-thirteen-persistent-service-verified.json`、`ha-post-native-backup-service-health.json`、`ha-native-backup-http-monitor-summary.json`、`ha-thirteen-runtime-resource-snapshot.json`。
- Endpoint前後雜湊證明：主線工作區 `private/ha-endpoint-set-20261203-01/{before,after,proof}.json`，私有保管，未提交原始 token。

## PR、Stable與Store的後續條件

[PR run 47000657770](https://github.com/WOOWTECH/Woow_ha_mcp_addons/actions/runs/47000657770) 在378b的 `readiness`、真正PR context的 `Upgrade comparison / runtime` 與 `/ compare` 已PASS；[Release train 47000658060](https://github.com/WOOWTECH/Woow_ha_mcp_addons/actions/runs/47000658060) 已PASS。00:36:22 UTC觀測 `checks` 仍在 `unit.sh`，不宣稱該PR整體完成。本次紀錄push會觸發最終文件head的新PR checks，不能以舊head結果代替。

有效ruleset25540346的精確 required checks為 **`checks`、`readiness`、`Upgrade comparison / compare`**，沒有 required label；PR review count為0、無CODEOWNERS要求、無bypass。原稿誤列的額外批准檢查名稱已移除，實際以required contexts與既有publication收據為準。

1. 主線review本紀錄及上述實機缺項，等最終head的三個required checks與Release train通過後，才以exact head核對及merge commit合併 `claude-delivery`。本紀錄更新不做merge；**保留目前HA使用中的release分支，不刪branch**。
2. 合併後的非PR CI發Stable Release `woow_mcp_odoo-v0.5.3`，再由source notification／Store受控同步驗證stable commit、成功producer、source/config/context fingerprints及已發布映像。Store要求 `.github/workflows/woow-addon-release.yml` 與 `.github/workflows/release-train.yml` 的相關成功非PR結果；不能拿PR空比較或手工狀態代替。
3. Store上架後，原有正式slot的實際升級、候選13人資料處理與驗收仍由主線安排；本次候選結果不預告這些步驟已完成。

本次發布後commit只改本操作紀錄。**映像build source仍是378b，並非新的文件head或未來merge SHA。** `docs/operations/`未入映像；`docs/provenance/`會被Dockerfile複製入映像，因此其內容與ledger、所有產品／建置輸入都保留378b原樣。依[既有發版步驟](release.md)在映像發布後補此紀錄，不需要新image build、release dispatch或重新批准，也不得覆寫0.5.3映像。

## 保護與回復限制

HA完整20帳號准入推導仍為 **4591 MiB**，CI候選使用5 GiB；不以PaaS的較低實測門檻替代。request／reply／FD／並行啟動保護保留，低RAM不刪帳號或輪替token。0.5.2只能讀5 extras索引；超過6總帳號時不能直接交回舊版，回復需相容備份及既有restore review／全token撤銷流程。既有備份與stopped原slot繼續保留。
