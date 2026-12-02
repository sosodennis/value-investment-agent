# #495 季度與 TTM 驗收紀錄

狀態為 WIP。PR [#523](https://github.com/sosodennis/value-investment-agent/pull/523) 尚未完成正式功能驗收。實作票 [#495](https://github.com/sosodennis/value-investment-agent/issues/495)，parent [#490](https://github.com/sosodennis/value-investment-agent/issues/490)。本紀錄不授予展示或估值資格。

## Apple current 的正式產品切片

2026-12-02 的整合交付位於 [PR #562](https://github.com/sosodennis/value-investment-agent/pull/562)，前端修正 commit 為 `7ac40188c10453428716236f8687ad9f7ebdbf36`。Service materialization 使用 `3b78c8f556f763c6b53d0c94e73485788cb85ff9`，image 為 `sha256:168fc265647957d844422f9e41e9fd09b427f3c7a491053e1ad3b34b772d726e`。後續 operator、preflight 與前端修改沒有變更該 Service package 或 Core 執行程式。原 source-stage 證據保留原版本。

八份 Apple current 原件沿保留的 `293c` capture 重新執行當前 validation，均為 `complete_matched`、offline、network attempts 0。未重新擷取 SEC，也未改固定預期。八份來源及 candidate、display 已通過未作者審閱。最後一份的 Docker 容量後置檢查曾失聯，原 ERROR 與過時的 UNRUN 保留。追加核對證實原容器身分未變，來源程序確實 exit 0。

| 正式操作 | 觀察結果 |
| --- | --- |
| Candidate | exit 0，200.836 秒 |
| Display decision | exit 0，68.732 秒 |
| Publish | exit 0，115.291 秒 |
| Activation | exit 0，38.630 秒，實讀舊指標後 CAS revision 1 至 2 |
| 標準共享 runtime preflight | exit 0，報告 SHA-256 `f92063c5482a3d5c24a65dbea8550ff252f0a01f6ef1a93e934ba8ffd3a7565a` |
| 認證季度與 TTM read | 各 HTTP 200，28.426 與 28.454 秒，`private, no-store` |
| 固定資料 checker | 325 格、252 次 DAG 算術與 crosscheck 通過 |

新 manifest 為 `84040c6ee70e782df929f4b9f05a6e7e60c72ae6cae2cbbebd68ccafa9ff744c`。認證讀取使用唯一 published port 24192，signed deadline 30 秒、transport 35 秒。未作者另核 release Ed25519、canary、部署公開 verifier 的 suite pin 與輸出綁定。無認證、錯 audience 及錯 organization 均為 401。錯 scope 為 503 `FISCAL_RELEASE_INVALID`，沒有財務 payload。Conditional read 仍回傳 200 且不快取。

Checker 沿用凍結的原文 Decimal 預期。新版本的 325 格金融比較列與前版相同，新 node IDs 使完整比較 digest 改為 `20ba8bcd3055f74bcef388b88f16c2d3e469297193c21d39cdde0bc68990a523`。季度有 154 reported、38 derived、8 unavailable，TTM 有 65 reported、55 derived、5 unavailable。Apple FX 缺失及 unresolved 勾稽保留。

正式 workspace 已用 edition `aapl-current-3b78c8f5` 顯示八季及五個 TTM windows 的三表。實際操作包括 Q4 全年減九個月、全年與 YTD 原文輸入、SEC 入口、FX 缺失理由、TTM 四季輸入及季末現金存量。另核 saved URL 重開、同 edition 年度切換及焦點返回。UI 是抽樣操作，325 格的完整核對由獨立 checker 完成，沒有宣稱逐格點擊。

隔離 runtime 已合併為一個非 admin writer 及一個 SELECT-only reader，保留必要簽署身分。已安裝的正常命令不另加逐步人工批准。前端只合併同 identity 在途 GET 的 focus 事件，完成後仍重新檢查 current 與權限。Quarter 的 FY 鏈標記僅在表頭顯示 Q4，原金融 payload 與 evidence 不變。這四檔修正已經未作者審閱，25 項 focused tests、typecheck、ESLint 與 hooks 通過。前端 image 為 `sha256:fa2bb8c324c8c99b51b069dd2d295f4370ecdecb452312b436db8f228dc39530`。

修後頁面在 320、390、768、1440px 均無整頁橫向溢出，表格保留局部橫捲。Light、dark、鍵盤 Tab、Escape 及原按鈕焦點返回已實測。真正 200% browser zoom 與 touch 尚未完成，Q13 保持 partial。

季度頁面首次載入期間仍出現 `REQUEST_DEADLINE_EXCEEDED`，request `530941eb-cf16-4c66-97e0-7c86596b1d80`，最後才顯示成功。原 FAIL 保留。已證實在途 focus 會重發讀取的程式機制，但該次 503 的因果與暴露頻率仍未知，不能稱前端修正已解決所有逾時。

本切片的公開結果及限制分別記於 [Service 與首次 workspace 結果](https://github.com/sosodennis/value-investment-agent/issues/495#issuecomment-7329620195)、[前端修後結果](https://github.com/sosodennis/value-investment-agent/issues/495#issuecomment-7330251608)。PR 保持 Draft。其他三案、完整 1300 fiscal 格、500 annual 格、Q01–Q14、restore、最終獨立審閱及 main 交付尚未完成。

## 保留年度 release 接回

[#561 的正式 transfer 與 API 結果](https://github.com/sosodennis/value-investment-agent/issues/561#issuecomment-7329781128) 保留年度 manifest `e45b21ec5ec2cf37dc3dbff2d09b98d2cb4958c5084372933fc425b16ef6b5fc`、source revision `31b2483d064e5aee8b3ea6bc79e391eeec6ae7a5` 與原 verification pair。修後 transfer exit 0，65.147 秒。完整集合為 510 artifacts、561 content registrations、511 unique hashes，registration bytes 合計 241,823,258。未作者直接比對 source 與 target bytes，並核原 Ed25519 簽章。既有季度 release、指標及 history 的 11 組前後快照相同。

認證 Core annual create 與 saved artifact GET 均為 200。原 #494 golden 獨立核對 125 格，120 reported、5 missing FX，原 provisional 與 valuation 限制保留。正式頁面亦已從同一 saved edition 切換至年度三表，抽查 FY2026 收入完整值 `478834000000`、實際期間與 SEC 入口。此結果不代表另外三案年度回歸或全 500 格已完成。

## 固定預期

四案為 Apple 與 Microsoft 的 historical/current，每案八個實際 fiscal quarters。Cohort 保留 33 個不同 accessions、34 個 case bindings、800 個季度格及 500 個 TTM 格。另有 500 個年度格，只作 #494 frozen regression。固定範圍、原文重建、行項政策與獨立 Decimal 預期見[季度 fixtures](../../fundamental-service/tests/fixtures/quarterly-statements/README.md)。不得依 production 結果改成 expected missing。

Apple FX 缺失及 unresolved 勾稽維持原義。`supported_history_threshold=null`、`valuation_eligibility=not_evaluated` 不變。既有年度 materialization、serving 與 manifest 身分沿 [#494 acceptance](issue-494-acceptance.md)，不改標為本次 build。

## Source-stage runtime

[Runtime tuple](issue-495-runtime.json) 記錄 implementation `293c068cc8cca6a4329b13a21f88ce93c1b47326`、隔離 project、ordered Compose、env-file SHA、資源、image 與來源 digest。此階段只有 Fundamental service，沒有 application 或 browser session。Tuple 的 generic service profile 是既有 schema 的要求，所有未執行的 valuation checks 保持 `not_run`。

正式來源使用新 taxonomy cache `af63b0b36d5cad6f2788e90fc323b56955ce581fd84e41330bac4ba765f3a6f0`，container 上限 3 GiB、parser child 上限 2 GiB、1 CPU。Overlay 包含既有 `docker-compose.parser-actions.yml`，強制唯讀 image、no-new-privileges 與獨立 scratch。年度 cache 身分維持 `fbcd82b406a2420f37bf17c7afc8baa823e7cfadd2308ccb8bfecf88648a9691`。

以 tuple 的完整參數執行 `scripts/acceptance_preflight.sh`，並設 `REQUIRE_SEC_IDENTITY_RESOLUTION=1`，exit 0。Report SHA 為 `de3618384a77c6e7b9b685c90b25c1b5f7a3b61c50c7bf3b5d4705575f618b07`。這只證明該 runtime 的來源、pins、health 與 identity readiness，不代表 Q01–Q14 通過。

## 已觀察的正式來源結果

Apple `0000320193-23-000064`、period end `2023-04-01`，已經正式 CLI discovery、完整 EFM/DQC validation 與 retained read，三個命令均 exit 0。結果為 `complete_matched`、metadata matched、raw quality pass，829 個 facts，normalized/archive 共 6 個 action references，parser network attempts 為 0。Retained read 的 evidence 與首次輸出相同。

Validation artifact 為 `fiscal-original-validation:8b9ee0010f489ee672d64d6949d05e9ad9defa8745101f8e0ca0a351e7b3c478`，content hash 為 `5a62a71e97ddb784cf187383c0ad01ef6b02b1deda400d5f4a372dcd896cc3e8`。完整原件與 parser bodies 依 SEC retained-storage 用途保存，不在公開驗收附件再分發。

固定 `293c068c` 的完整 cohort 已完成 33 份不同原件、34 個 case bindings 的正式 CLI validation 與 retained read。32 個 bindings 為 `complete_matched`，同一 Microsoft `0000950170-24-118967` 在兩個 cutoff 的兩個 bindings 均為 `complete_refused`，metadata matched、原始品質 block。34 次 retained read 均與各自首次 validation evidence 相同。

凍結原始 observations 與正式完整 parser reports 的 checker 使用 `--require-complete` 及 Python `-O` 執行，exit 0。結果為 34 個 case/cutoff bindings、33 個 accessions、2,111 次 observations 比對，缺件與差異皆空。凍結的 unique observations 是 2,061 筆，共用 Microsoft 原件在第二個 cutoff 的 50 筆另核一次。Checker 只比對已承諾的原始 observations，不代表額外 facts、候選衝突或 production 季度公式已驗。

來源完成摘要的 SHA-256 繫結如下。

| 記錄 | SHA-256 |
| --- | --- |
| 完整 validation/read cohort | `5b152c944a19be5c9f74bfed9287f4b101e3082aae0852775fb6eaea21b2742f` |
| 原始 observations 完整比較 | `4bf5d86aba4c86229c0a20872d21294b288d23f733c78ab18d689b2480e55bc8` |
| 修正版比較工具 | `fdea4f8cd7132ec3294092d6e4b2fbd03495f3042fd2629d59dfead51c27b94d` |
| 凍結 golden manifest | `4706db4be83a1ac530fee7ca5c27991dda466fb83a771f3f71eac75cff0ae41f` |

四個正式來源代表另由未參與實作的 reviewer 直接讀取 SGML、DEI、index、ZIP、兩種表示的 raw reports、metadata、action、delivery、current build 與掛載資源，限定來源審閱通過。Reviewer 也獨立對 30 個已完成快照的 1,842 次 observations 直比，全部相符。比較工具的 case/cutoff 與 fixture 完整性 findings 已修正，另一輪獨立審閱以 12 個暫存正反案例核對後通過。

這完成固定 build 的原始來源驗證與 replay 關卡。#521 展示准入、季度與 TTM 推導、release/read、core/artifact、workspace、Q01–Q14 及 main 交付仍待完成。後續 production source build 改變時，依當前 action identity 重新 materialize，不將本次 artifacts 改標新版本。

## 修正與未解關卡

第一輪 source runtime 漏配既有 immutable-parser overlay，正式驗證明確拒絕。修正設定後使用新 tuple，原失敗紀錄保留，沒有放寬 parser guard。

[#524](https://github.com/sosodennis/value-investment-agent/issues/524) 的 operation deadline、SQL、索引、節流、提交及取消清理已完成限定獨立審閱與真 PostgreSQL 回歸。[#525](https://github.com/sosodennis/value-investment-agent/issues/525) 的完整 CLI report JSON 輸出已修正，正向測試涵蓋 Path、時間與保存的 evidence，並以本次正式 Apple CLI 重跑。兩票均待全功能及 main 驗證，不在切片整合時結案。

[#521](https://github.com/sosodennis/value-investment-agent/issues/521) 的原始 DQC blocking finding 保持拒絕。可信 source-bound witness、獨立 accounting classification、分權簽署 decision、期限及撤銷檢查尚未完成。[#522](https://github.com/sosodennis/value-investment-agent/issues/522) 的新 cache 資源已建立，但年度與 fiscal runtime pins 在同一服務共存，以及 #494 四案的正式 read/replay，仍須完成。

## 檢查範圍

`293c068c` 整合後的 golden/source/CLI 聚焦測試為 195 passed、1 個需要 PostgreSQL 的 skip，exit 0。CLI 修正作者另以 owned PostgreSQL 執行 116 項相關測試，全數通過。獨立 CLI reviewer 執行非空三命令輸出與 deadline 回歸，2 passed、1 PostgreSQL skip，並額外核對 strict DTO 拒絕不完整 payload。

前一個 adapter 版本 `1d608959` 的 [CI](https://github.com/sosodennis/value-investment-agent/actions/runs/45513797328)、[本版本 CI](https://github.com/sosodennis/value-investment-agent/actions/runs/45517088588) 及首份驗收 metadata 的 [CI](https://github.com/sosodennis/value-investment-agent/actions/runs/45517972808) 均已通過。Ruff、mypy、兩個 architecture guards 及 52 個保護檔案的逐位元組核對已有本切片證據，不能代替 browser 驗收。
