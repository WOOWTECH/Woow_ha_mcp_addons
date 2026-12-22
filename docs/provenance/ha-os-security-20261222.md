# HA Debian 安全修補來源（2026-12-22）

Hermes 0.5.1 候選的依賴修補；不是映像通過、公開發佈或 HAOS 驗收紀錄。做法照 [2026-12-02 的 PAM／zlib 修補](ha-os-security-20261202.md)
（`378b1ad`）：只改 `packaging/inputs.json` 的 `os_security_upgrades`，用沒有改過的 `packaging/os_upgrades.py` 重產 9 份 `apps/*/Dockerfile`
的共同區塊。沒有在 GitHub release route 以外建置 HA 映像，也沒有安裝主機套件。

## 實際候選失敗

[release run 50914414177](https://github.com/WOOWTECH/Woow_ha_mcp_addons/actions/runs/50914414177) 是
`64e6ae4cd3170677582315985dfffbf1cc08cf2d`（`release/hermes-0.5.1-20261222`，PR #147）`app=hermes` 的 first attempt（`run_attempt` 1，
2026-12-21T22:27:16Z 觸發）。gate job `157167069618` 成功；candidate job `157189758402`（23:04:41Z～23:08:19Z）在
「Test and scan this candidate exactly once; fail closed」失敗；publish job `157191987562` skipped，沒有到負責人批准，沒有推 GHCR，0.5.1 沒有燒掉。
容器驗收全部通過之後，supply-chain gate 關閉：

```text
supply-chain gate CLOSED; {"code":"cve-blocked","schema":1,"stage":"cve-policy","status":"closed"}
```

這次 run 沒有 artifact（公開 API 2026-12-22 查：`total_count` 0），固定的 stage／code 不含 CVE 或套件身分，所以不能說取得了那次掃描的完整清單。
下面的清單是用相同的 scanner 與設定重掃已發佈映像得到的重現。

## 重現（已發佈映像，同一套 scanner 設定）

- 工具：syft 1.54.0、grype 0.120.0；release tarball 的 SHA-256 等於 `packaging/scanner-pins.json`
  （`54a87372…c860`、`a5a1218d…700e`）。
- 設定與 `supply_chain.py` 相同：syft `--scope all-layers`、`file.metadata.selection: all`、`search-unindexed-archives`、
  `javascript.include-dev-dependencies`；grype `check-for-app-update: false`、`db.validate-age: true`、`max-allowed-built-age: 120h`，
  沒有 ignore 規則（兩份報告 `ignoredMatches` 都是 0）。政策照 `supply-chain-policy.json` 原樣套用（`enforce_policy` 的判斷）。
- Grype DB：schema `v6.1.11`、built `2026-12-21T06:26:26Z`、checksum `sha256:c764ad6126cd795ff56473ebb9cfcf6dfcd7ba91ddd48ac04a0eefd5dce322f5`。
  2026-12-22 `grype db check` 回「No update available」，是 candidate 執行當時（23:04Z）最新的一版；CI 實際用哪一版沒有紀錄可查。
- 匿名 registry 掃描（linux/amd64）：`ghcr.io/woowtech/amd64-mcp-odoo:0.5.3`（revision `378b1ad`，已含 PAM／zlib 釘版）與
  `ghcr.io/woowtech/amd64-mcp-hermes:0.5.0`（revision `22705ce`）。

`git diff 378b1ad 64e6ae4` 在 `apps/hermes/Dockerfile` 只改 `BUILD_VERSION`；base digest 與 OS 區塊（快照 `20261201T194039Z`、9 包）和 Odoo 0.5.3
的來源逐位元相同。`22705ce`..`64e6ae4` 沒有改 root 與 Hermes 的 `uv.lock`／`pyproject.toml`、面板的 `package-lock.json`，所以 0.5.1 的 Python／npm
套件和 0.5.0 相同；兩份映像都沒有被政策擋的 python、npm、binary 比對，也沒有 Unknown 嚴重度的阻擋。

Odoo 0.5.3 被政策擋的是 20 筆 High、fix state 全部是 `fixed`，4 個 CVE、12 個 Debian 套件，全部來自釘選的官方 Python 基底
（套件紀錄在 base 第 0～2 層，以及重寫 dpkg status 的 OS 區塊那一層）：

| CVE | 套件（Debian source） | 舊版本 | 修補版本（bookworm-security） |
|---|---|---|---|
| CVE-2026-53613 | bsdutils、libblkid1、libmount1、libsmartcols1、libuuid1、mount、util-linux、util-linux-extra（util-linux） | `2.38.1-5+deb12u3`（bsdutils `1:2.38.1-5+deb12u3`） | `2.38.1-5+deb12u4` |
| CVE-2026-53615 | 同上 8 包 | 同上 | `2.38.1-5+deb12u4` |
| CVE-2026-136270 | libc6、libc-bin（glibc） | `2.36-9+deb12u14` | `2.36-9+deb12u15` |
| CVE-2026-150246 | login、passwd（shadow） | `1:4.13+dfsg1-1+deb12u2` | `1:4.13.1+dfsg1-0+deb12u1` |

Hermes 0.5.0 多 5 筆（CVE-2025-6020 的四個 PAM 套件、CVE-2026-85091 的 zlib1g），0.5.1 已經由 `378b1ad` 的釘版修好（Odoo 0.5.3 沒有這 5 筆）。
這 4 個 CVE 是 12-02 以後才進 DB 的，所以 Odoo 0.5.3 在 12-02 通過，同一個 OS 區塊在 12-21 被擋。

## 固定 Debian snapshot

原快照 `20261201T194039Z` 沒有這些修補版本（只到 util-linux deb12u1、glibc deb12u7）。snapshot.debian.org 的 debian-security 第一次出現：
glibc `2.36-9+deb12u15` 在 `20261208T184340Z`、util-linux `2.38.1-5+deb12u4` 在 `20261208T232607Z`、shadow `1:4.13.1+dfsg1-0+deb12u1`
在 `20261215T201358Z`。改用 `20261215T201358Z`、suite `bookworm-security`、Debian main：

- 固定 archive：`https://snapshot.debian.org/archive/debian-security/20261215T201358Z/`。
- InRelease（SHA-256 `02efaacd684a908f7512e3069899b62e2f4de4cb4b94dc5dcd3c6764155acc06`）以本機 `/usr/share/keyrings/debian-archive-keyring.gpg`
  執行 `gpgv` 驗章通過（Debian Security Archive Automatic Signing Key (12/bookworm)，RSA `B0CAB9266E8C3929798B3EEEBDE6D2B9216EC7A8`）；
  `Date: Tue, 15 Dec 2026 20:13:30 UTC`。和原快照一樣，`Valid-Until` 會過期，由產生的 source line 的 `check-valid-until=no` 處理（沒有改）。
- `main/binary-amd64/Packages.xz` SHA-256 `c3bac242027286215b4219d81b1875b7cb18f37af863b6e87b0d7ec9fdd5f04c`，與已驗章 InRelease 的 hash 相符。
- 21 包都在這份 index，每包只有一個版本，就是釘選的版本。原有 9 包的 `.deb` SHA-256 和 [2026-12-02 紀錄](ha-os-security-20261202.md)逐一相同。
  新增的 12 顆 `.deb` 從這個快照實際下載，逐顆 SHA-256 等於已驗章 index，`dpkg-deb -f` 的 Package／Version／Architecture 全部吻合；
  `dpkg --compare-versions` 確認每個釘選版本都大於映像裡的舊版本，並且不低於 grype 給的修補版本（`bsdutils` 的釘選帶 epoch `1:`，grype 的修補版本沒寫 epoch，所以是「不低於」而不是字面相等）。

| 套件 | 釘選版本 | Architecture | `.deb` SHA-256 |
|---|---|---|---|
| bsdutils | `1:2.38.1-5+deb12u4` | amd64 | `2bb15378c26a9f49594838ce8cfa060716db686ad5c2f19948544885d4c1e4f0` |
| libblkid1 | `2.38.1-5+deb12u4` | amd64 | `20d0e4391f05a7223e446cc119ef32d5c94c8de0428ce670f46596bf21f7cc32` |
| libmount1 | `2.38.1-5+deb12u4` | amd64 | `95d66e64efcc91e3fb727d566e6e2c5d4eff03384bf9d18ccd64b21488e4d0cb` |
| libsmartcols1 | `2.38.1-5+deb12u4` | amd64 | `ddfca769625cfe74ff5f5ee7382caba0c9818e5a207b8cf36f6a242b537a806e` |
| libuuid1 | `2.38.1-5+deb12u4` | amd64 | `315500f13c5e74bffd953a7aa4ee5a524dfc3e01f385556953f68eac2f5d13eb` |
| mount | `2.38.1-5+deb12u4` | amd64 | `ffb73d361b2761e273051eac749c924740f5c8023d2fefa18382ebc3be05f823` |
| util-linux | `2.38.1-5+deb12u4` | amd64 | `8ebae6da0fee123e5204defcf0726459b8b7780eebe51a2d9c0c7d7389674485` |
| util-linux-extra | `2.38.1-5+deb12u4` | amd64 | `21b3b3e3cab69fa0eb0a0d7ff77845b66e0fc3aa7a685c289ad003e8077b0178` |
| libc6 | `2.36-9+deb12u15` | amd64 | `292f3899f35d62b04d97a519d099ed474bcf8208b4c2a367a80ed577810c2064` |
| libc-bin | `2.36-9+deb12u15` | amd64 | `3459e7cff90df2252857d38839cd19260b770e92dacca5696a8be4833a726a5f` |
| login | `1:4.13.1+dfsg1-0+deb12u1` | amd64 | `ac9301a38a247104e733d1237de1bf335f7a3c17d390dac7205552e6e5deca58` |
| passwd | `1:4.13.1+dfsg1-0+deb12u1` | amd64 | `f20781e7c046a253514c16d0d3ef2acf7961151952cf3d1e3b44f6d05a6f27f9` |

相依關係（index 的 Depends／Pre-Depends 對照 Odoo 0.5.3 SBOM 裡的基底套件）：`mount`、`util-linux` Pre-Depends `libmount1 (>= 2.38)`、
`libsmartcols1 (>= 2.38)`，`util-linux` Depends `util-linux-extra`；`libc-bin` Depends `libc6 (>> 2.36), libc6 (<< 2.37)`；`login`／`passwd`
要 `libpam*`（已釘 u3）、`libaudit1`、`libcrypt1`、`libselinux1`、`libsemanage2`。所以每個 source 家族一起 exact-pin；其餘相依
（`libgcc-s1`、`libsystemd0`、`libudev1`、`libcap-ng0`、`libtinfo6`、`zlib1g` 等）基底裡都有、版本都符合。新的 `.deb` 帶的 20 個 conffile
（`/etc/login.defs`、`/etc/pam.d/*`、`/etc/default/useradd`、`/etc/ld.so.conf*`、`/etc/gai.conf` 等）的 SHA-256 和已發佈映像基底第 0 層的檔案
逐一相同（後面的層沒有改這些檔），所以 dpkg 不會問 conffile。12 包在 9 份 Dockerfile 的 runtime 基底（同一個 `python:3.13.18-slim-bookworm`
digest）都已安裝，`--only-upgrade` 不會略過它們。bsdutils、login、passwd 的 epoch `1:` 保留在 apt 指令與安裝後版本檢查。

## 修改與驗證範圍

`packaging/inputs.json` 只改 OS snapshot（`20261201T194039Z` → `20261215T201358Z`）、增加 12 包；原 9 包版本不變。沒有改過的
`os_upgrades.render` 產生 9 份 `apps/*/Dockerfile` 的共同區塊：獨立 SourceList／空 SourceParts、Debian archive keyring、
`--no-install-recommends --only-upgrade`、每包 exact version，以及安裝後 21 個 `dpkg-query` 相等檢查。各產品的 BUILD_VERSION、base digest、
Python／npm locks、scanner pins、policy、workflow 與 required gates 全部不變。受影響的不只 Hermes：9 份 Dockerfile 共用這個區塊，
其他產品的下一版也會帶出去（`docs/multi-profile/unreleased-changes.md` A17）。

唯一受影響的額外摘要是 `tests/test_output_schemas.py` 的 n8n Dockerfile current-byte pin，改成
`b8ad2c9da106fc0a21490a05a5c9106e771d5ea46809373e0597a554bf911295`。沒有 runtime 程式變動，不改 runtime ledger 摘要或工具清單。
`packaging/test_supply_chain.py` 新增來源回歸 `test_os_security_pins_cover_util_linux_glibc_and_shadow`：先在 `64e6ae4` 的輸入上失敗
（快照仍是 `20261201T194039Z`），本修補後通過；2026-12-02 那一項改成只要求原 9 包不變（不再要求剛好 9 包）。

### 已驗證與沒驗證的

- 已驗證：快照的簽章與 index hash；12 顆 `.deb` 的 hash 與控制欄位；版本大小關係；相依關係與 conffile 對照（對已發佈映像的 SBOM）；
  9 份 Dockerfile 都是 renderer 的輸出（`test_deb_packages_only_come_from_the_pinned_official_base`）；`validate.py` 與帳本 precheck。
- 模擬（**不是驗證**）：把 12 包新版本當成 OS 區塊那一層的紀錄加進 Odoo 0.5.3 的已發佈 SBOM（舊版本的紀錄只留在基底層，和 0.5.3 SBOM 裡
  PAM u2／u3 的樣子一樣），用同一個 DB 與政策重掃：阻擋 20 → 0。Hermes 0.5.0 的 SBOM 加 PAM／zlib 與 12 包同樣做：0。這只說明這個 DB 對新版本
  沒有會擋的比對，不代表建出來的映像會通過。
- 沒驗證：沒有建映像（pi1 沒有 Docker），所以 apt 在 builder 上實際升級成功、安裝後的 `dpkg-query` 檢查、容器驗收、SBOM／CVE／license／J1900
  都要等新的 candidate。candidate 執行時若 DB 更新、又有新的已修補 High，仍會停在 `cve-policy / cve-blocked`。

主流程 review／push 後要用新的完整 source SHA 發起新的 `release.yaml` first attempt。只有新的 exact candidate 通過全部 image／OCI／secret／SBOM／
CVE／license／J1900／handoff 關卡，才到負責人的 `public-release` 批准；舊 SBOM 的重現、snapshot metadata 與本機測試都不能取代這些關卡。
