# HA Debian 安全修補來源（2026-12-02）

Odoo 0.5.3 候選的依賴修補；不是映像通過、公開發佈或 HAOS 驗收紀錄。
依賴來源保持釘選，沿用原 `packaging/os_upgrades.py`，沒有安裝主機套件或在 GitHub release route 以外建置 HA 映像。

## 實際候選失敗

[release run 46926089536](https://github.com/WOOWTECH/Woow_ha_mcp_addons/actions/runs/46926089536)
是 `575e32803c700f810add539a4ef73c9f19e9079c` 的 first attempt。
Source gate 成功；candidate job `143642342256` 在 CVE policy 失敗，publish skipped，沒有到 owner approval：

```text
supply-chain gate CLOSED; {"code":"cve-blocked","schema":1,"stage":"cve-policy","status":"closed"}
```

該次 image ID 是 `sha256:206fd22e650748e16f97e44051483151091bd1b9cde0013d199ac035002bb820`。
實際 OCI/mock 20 帳號通過：5 GiB／2 CPU、110.88 s、首啟動 18.46 s、正常重啟 19.05 s、
peak 1312.18 MiB、OOM 0、ready 後非預期 child restart 0、restore 撤銷 20、watchdog 恢復 1。
此 SHA 的 OCI 成功不能代替本次依賴修補後的新 candidate；也不是 HAOS／真 Odoo backend 驗收。
該 run 沒有保留 scanner report／artifact，固定 stage/code 不含 CVE 或套件身分，不能據此聲稱已取得其完整漏洞清單。

## 已發布 0.5.2 的獨立比對

讀取 [0.5.2 release run 45547394410](https://github.com/WOOWTECH/Woow_ha_mcp_addons/actions/runs/45547394410)
的 published artifact `15003691573`，核對 zip SHA-256
`b8bf95f9fc000291beac2729df6d66c68258d9662d8efcd4725ceb3413add45b`、subject 與 provenance；
既有 `supply_chain.verify_bundle` 通過。其實際 build source 是
`fec2e3ec292d76c22558497cea6499ef1a1dc7ae`，不是後來的 stable tag merge commit。
Image ID 是 `sha256:b960b24e6805014cad2db6e7971aae4c8e6cf75a897b2d9393b5d3142dda623c`；
Syft SBOM SHA-256 是 `21ed3671a5608d19f31d351fe252e62dd872bdc430933c2d20db641c327f7645`。

對照該 build source 和失敗候選 `575e3280`：root／Odoo `uv.lock`、兩個 `pyproject.toml`、UI lock、
base pins、OS upgrade 輸入、scanner pins、supply-chain policy 完全相同；Odoo Dockerfile 只有 BUILD_VERSION 不同。
這證明共同依賴來源，不宣稱兩份映像的所有檔案相同。

用相同釘版 Grype 0.120.0 重掃該已發布 SBOM；DB schema `6.1.10`、built `2026-12-02T06:27:14Z`、checksum
`a9fa80d51dad02ae5848335942f20fb336eda603972a6af8d81ab5959f96a8db`。
原封不動的 policy 再次得到 `cve-policy / cve-blocked`：5 筆 High、fix state 全部為 fixed。

| CVE | 主線已識別且與 0.5.2 SBOM 核對相符的套件 | 舊版本 | 修補版本 |
|---|---|---|---|
| CVE-2026-85091 | zlib1g | `1:1.2.13.dfsg-1` | `1:1.2.13.dfsg-1+deb12u1` |
| CVE-2025-6020 | libpam-modules、libpam-modules-bin、libpam-runtime、libpam0g | `1.5.2-6+deb12u2` | `1.5.2-6+deb12u3` |

apt／libapt 的舊 base layer 紀錄仍在 all-layers SBOM，修補後的 2.6.2 紀錄亦在；Grype 沒有阻擋這兩包。
主流程另行只讀掃描 pinned Python base 及 49 個鎖檔 purl；Python purl 沒有 blocked match，base 的 PAM／zlib 結果與上表相同。
主流程核對 Debian 官方 tracker：PAM 的 u2 修補未正確套用，u3 才修復 CVE-2025-6020；zlib 的 deb12u1 修復 CVE-2026-85091。

沒有在 workflow 新增漏洞輸出。調查 helper 的公開投影只容許嚴格格式 CVE／GHSA ID、固定 severity／fix-state、
SHA-256 套件身分；先以 30 個離線惡意欄位／遮罩案例驗證，再輸出投影。原始 scanner JSON 留在任務私有 evidence，
不提交、不回顯；本文件的套件名稱／版本取自使用者核准的修補清單與已驗證 Debian metadata。

## 固定 Debian snapshot

主流程驗證並提供 `20261201T194039Z`、suite `bookworm-security`、Debian main：

- 固定 archive：`https://snapshot.debian.org/archive/debian-security/20261201T194039Z/`。
- InRelease 由本機 Debian archive keyring 執行 `gpgv` 驗章通過；Release date `2026-12-01 19:40:00 UTC`。
- InRelease content-addressed URL：`https://snapshot.debian.org/file/097a13fc9565414b3182f9ab309f2824f1fdef4e/InRelease`。
- `main/binary-amd64/Packages.xz` SHA-256：`ebfb6b40a67249e8276d86467711a73a3ca5c3e9dca6049abb84568fd71fa828`，與已驗章 Release 的 hash 相符。
- 九包均在該 index，下表 SHA-256 來自該已驗證 index。主流程另外實際下載五顆新增 `.deb`，逐顆 SHA-256 與 signed index 相同，`dpkg-deb` 的 Package／Version／Architecture 亦全部吻合；沒有安裝系統套件或建 HA 映像。原四包的本次證據是 index 中版本仍存在，沒有重複下載。

| 套件 | 釘選版本 | Architecture | `.deb` SHA-256 |
|---|---|---|---|
| apt | `2.6.2` | amd64 | `796fc7fe18866f5b1fb27a115d7339e549d71b7ddbc15b8d6fc4226c243e96d1` |
| libapt-pkg6.0 | `2.6.2` | amd64 | `023a7017b75295fc7037c7a4352847f9516a36a82cc5e1650d6832d238860913` |
| libssl3 | `3.0.22-1~deb12u2` | amd64 | `cb4784740daa9b3b0eaea2b444bbefa686794afbbf3d678d238c1fd9875f2efd` |
| openssl | `3.0.22-1~deb12u2` | amd64 | `5cdf0b735b1c8a96ae0bf83ed328c83c2170f8320dedb035e98705b60b2d0cfe` |
| libpam-modules | `1.5.2-6+deb12u3` | amd64 | `70df6c0f65623896680c3b1199b980fdac9f2274bdfcb24685eca1100644db1d` |
| libpam-modules-bin | `1.5.2-6+deb12u3` | amd64 | `085074025fc11242d320d0aea861f614e075cf80a273024666b950ffe0411f51` |
| libpam-runtime | `1.5.2-6+deb12u3` | all | `7781327aaebee1fc215eeb280385385122a424b964169ca48763f26390aba509` |
| libpam0g | `1.5.2-6+deb12u3` | amd64 | `2cc3411d70739d7f09ee8f1dd145903320294e36bf6bda3cb56dd25eb9a8505f` |
| zlib1g | `1:1.2.13.dfsg-1+deb12u1` | amd64 | `ad9f1ea0537a32c9eaecc619563a9db596a5dee33afce8393b1083f22d301e1d` |

`libpam-modules` 的 Pre-Depends 要求同版 `libpam-modules-bin`；四個 PAM binary 一起 exact-pin。
zlib 的 epoch `1:` 保留在 apt 與安裝後版本檢查。其餘四包版本完全保留，不做一般系統升級。

## 修改與驗證範圍

`packaging/inputs.json` 只改 OS snapshot／增加五包。未修改的 `os_upgrades.render` 生成九份 `apps/*/Dockerfile` 的共同區塊；
維持獨立 SourceList／空 SourceParts、Debian archive keyring、`--no-install-recommends --only-upgrade`、每包 exact version，
以及安裝後九個 `dpkg-query` 相等檢查。原有 signature／snapshot Valid-Until 處理不變，不用 base 的滾動 sources。
各產品的 BUILD_VERSION、base digest、Python／npm locks、scanner pins、policy、triage、workflow 與 required gates 全部不變。

唯一受影響的額外摘要是 `tests/test_output_schemas.py` 的 n8n Dockerfile current-byte pin，更新為
`26ba91e192537d162874dffccd64c948239c750149dd0231b178bfd9703dec7e`。
歷史 source commit 與其 bytes、runtime output schema registry 均不變；沒有 runtime 程式變動，不修改 runtime ledger 摘要或工具清單。

新增來源回歸先在舊四包輸入失敗（`evidence/os-security-pins-red-01/results.xml`），再檢查完整 PAM family、zlib epoch、保留四包與逐包安裝後版本檢查。
定向執行 `packaging/test_supply_chain.py`、`test_supply_chain_diagnostics.py`、`test_validate.py`、`test_context_closure.py`
及 `tests/test_output_schemas.py`：**252 passed，4.24 s**（`evidence/os-security-targets-green-01/results.xml`）。
所有 pytest 使用本任務各 suite 的唯一 evidence basetemp，沒有重跑廣泛 core／UI 套件。
`packaging/validate.py` 通過（`evidence/os-security-validate-01`）；ledger precheck 三帳本 186／70／160 個摘要零漂移、零缺檔，
沒有未列管 runtime 變更（`evidence/os-security-ledger-01`）。最終 commit 的增量 secret precheck 輸出另存本任務 evidence，供主流程 review。

主流程 review／push 後仍須用新完整 source SHA 發起新的 `release.yaml` first attempt。
只有新的 exact candidate 通過全部 image／OCI／secret／SBOM／CVE／license／J1900／handoff 關卡，才到 owner 的 `public-release` 實際 approval；
之後還有 published-image readiness、upgrade comparison、`check-approved`、`claude-delivery` PR merge 與 stable／Store。
舊 SBOM 診斷、snapshot metadata 與本地測試均不能取代這些關卡。
