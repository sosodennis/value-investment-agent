# #495 季度與 TTM 驗收紀錄

狀態為 WIP。PR [#523](https://github.com/sosodennis/value-investment-agent/pull/523) 尚未完成全票驗收。實作票 [#495](https://github.com/sosodennis/value-investment-agent/issues/495)，parent [#490](https://github.com/sosodennis/value-investment-agent/issues/490)。已發布切片與未完成範圍分別記錄，本紀錄不授予估值資格。

## 最新狀態：四案產品、恢復與重啟通過，待main交付

### 恢復與重啟追加結果

上節所記export首錯已定位並以recovery-only修正 `86da6b83ce7e9d5669b44d42f34bb089b955e1f1` 處理。全庫實際另有第9份歷史publication，其verifier ID與Apple原發布相同但suite不同。原歷史roots的部署記錄、SHA及Ed25519獨核通過。Recovery明確載入現用與歷史兩份外部roots，依完整verifier/workflow/suite選公鑰，同tuple異key拒絕。正常publish/reader、原簽章與來源身分不改。9項focused、Ruff、mypy及architecture通過，未作者小diff審閱無finding。

修後一次正式export於61.238秒成功。Manifest為 `84a39bca25b6cabfc0c65f7bd4d8eae88a1b9ce6bd350b6155642ae60b85b73f`，完整4,157,584,906 bytes、26張表、15,801列及5,463份content獨核通過，全部9份pair簽章與4份snapshot保持。空隔離target的實際reader登入、ACL、OS及canonical授權pin通過。正式restore於223.424秒成功，同pin repeat於119.844秒回 `wrote=false`，相同activation保持。兩者均沿原work300秒及transport315秒。

新origin為 `4e350f20-6603-42e5-9422-664aa6df8666`，來源origin `d3748813-d0b1-456f-b9a5-68496cc91d81` 保留。實際PostgreSQL commit timestamp確認 `F < C <= U`，26表僅增加必要origin、restore link及activation三列。既有history owner拒絕將imported old authority作current。四案12份認證HTTP回應與原完整結果相同，涵蓋1300 fiscal及500 annual的期間、Decimal與provenance；受控Service重啟保持PG/container/content身分，均獲未作者獨審。

Core沿原image及登入，只將Service URL接往還原環境，四edition/catalog與其他容器身分保持，正式preflight通過。Root在新thread實際完成季度、Q4來源、TTM四季輸入、saved reload與年度切換。三份頁面artifact各一次GET的未作者核對通過，完整typed payload與原Service及restored response相同。原export首錯與啟動前runner、JSON boundary、image alias及Docker socket錯誤保留，沒有改expected或追溯PASS。[正式恢復紀錄](https://github.com/sosodennis/value-investment-agent/issues/495#issuecomment-7352997688)包含身分與限制。

PR #562已指向main。`86da6b83`的[必要PR CI](https://github.com/sosodennis/value-investment-agent/actions/runs/46926729331)全完成，13成功及1適用skip；Service為6765 passed、863 skipped，資源條件skip不替代本票已實際執行的來源驗證。手動workflow另觸發既有估值prod-cohort校準gate，過期profile及live-cohort仍FAIL，保留其結果，不宣稱季度交付授予估值資格。未作者最終矩陣已判定Q01–Q14適用pre-main範圍全部PASS；UI抽樣、Q11舊quarter請求實際取消及資源條件測試skip限制保持。可分享[evidence release](https://github.com/sosodennis/value-investment-agent/releases/tag/issue-495-quarterly-ttm-v1)保存完整審閱與實際驗收紀錄。Main合併與交付核對仍待完成，不提前關票。

Microsoft current 已完成第四條真來源、signed release、authenticated Service、Core/API/artifact 與 workspace 切片。正式 `a886f9bd` operator 的 display、publish、activation 分別為101.675、339.199、95.088秒，均正常exit0。Publish採使用者核定的work360秒及transport375秒，沒有提高其他期限。Manifest為 `af7c2b0ad2cf5bc5a708a3efde319ebfc6795aec6e5bcfc62977770e0d2f84b5`。來源、classification保存結果、candidate、release、Service325格及三頻App/workspace均有未作者限定審閱。Classification CLI的124.635秒deadline FAIL保持；一次exact唯讀確認完整signed artifact與control已提交，未重簽或追溯改判。

實際workspace完成季度、Q4來源、TTM四輸入、saved reload、年度與再次切頻。FY2026 Q4 Revenue為 `90007000000`，91天；年度及TTM為 `331839000000`，TTM365天，原文 `331,839`、scale6、accession `0001193125-26-323660`。Thread為 `thread_804ddcb3-cbf8-555e-91eb-e8f70a12e67a`。Quarter、TTM、annual artifact分別為 `2a1aeb39-39b1-457d-8b35-15e16a136022`、`3aaa3cb4-6cd5-4b4e-863e-4fd254097cc4`、`44645de7-d7ad-4e4f-b3ed-a0e9cf7fc4fb`。未作者各GET一次，完整結果與原Service response相同，未宣稱逐格點擊。

四案共1300個fiscal格及500個annual格已經正式產品與獨立數值核對，年度保留490 reported及10 Apple missing FX。Q01–Q14四案產品addendum保留原邊界測試及UI抽樣限制；最終restore、restart及main仍未完成。`082786b5`的CI為13成功及1項適用skip，不將其冒稱未來head的CI。[四案產品紀錄](https://github.com/sosodennis/value-investment-agent/issues/495#issuecomment-7351190466)保留實際執行與證據身分。

最終inventory的8組publication pair及4份snapshot獨審通過後，已排除writer並暫停本票三個來源API。一次官方export使用work300秒、transport315秒，在58.362秒後exit2，原錯誤為 `persistence recovery failed validation or storage access`，非transport timeout或OOM。失敗暫存檔已由owner清除，沒有完整backup bundle；target-init、restore、repeat、restart仍為UNRUN。首因unknown，先作一次有界唯讀診斷，不自動重試、加時或改驗收。[恢復首錯紀錄](https://github.com/sosodennis/value-investment-agent/issues/532#issuecomment-7351434469)與原FAIL保留。PR [#562](https://github.com/sosodennis/value-investment-agent/pull/562)保持Draft。

以下各節保留當時切片狀態，不以較早的未完成描述覆蓋上述最新結果。

## Microsoft historical 的正式 publish 與第三條產品切片

使用者直接核定 `issue-495-publish360-v1` 後，以正式程式 `a886f9bd`、image `sha256:93ff50dae4ac293835c76f74600a7ec11b6060b983ed88582d23849955fdac12` 執行一次 normal publish，work360秒、transport375秒。九份來源沿原293c bytes與receipts執行retained validation，8 matched及1 raw DQC refused，原負數finding保持。Classification CLI在123.492秒回報 `REQUEST_DEADLINE_EXCEEDED`，保留FAIL；一次exact唯讀與未作者審閱確認完整signed artifact與control已保存，可供既有candidate owner正常准入。沒有重分類、重簽或延長grant。

新candidate於336.320秒完成，固定325格獨審通過。實際candidate封包沿用v3配置volume，消費的roster、focus authority與mapping roots均逐檔核對相同，並記錄此差異；display與release使用新a886配置。Display於97.372秒、publish於332.050秒、activation於95.145秒正常exit0，無OOM或transport timeout。Manifest為 `3b8bda41c910bb94a9cb8e6def789fe2180a5c023e52e71a6de735387bfa7230`，cutoff為 `2024-11-02T00:00:00Z`。Exact pair、Ed25519、新verification suite、canary/checks、snapshot與activation獨審通過。原publish120／300 FAIL及原300首因unknown保留。

既有published Service的quarter與TTM認證HTTP均為200。獨立checker從實際HTTP bytes核對全部325個Decimal與availability，另重算173個DAG節點及96個crosschecks，核PIT、真期間、完整provenance與snapshot相等。Core沿原image只增加真manifest的Microsoft historical catalog；正式Compose／preflight通過，其他running containers未變。三頻create與saved GET成功，quarter／TTM的conditional GET保留完整相同payload。

真workspace完成季度→TTM→年度切換、Q4 lineage、TTM reload及再次切頻。FY2024 Q4 Revenue為 `64727000000`，91天，公式 `fiscal_year_minus_nine_months`；年度輸入 `245122000000`、原文 `245,122`、scale6、accession `0000950170-24-087843`。TTM Revenue為 `245122000000`，366天，保留四個連續季度輸入。年度FY2020–2024及FY2024同一原值可讀。未作者對頁面實際三個artifact各GET一次，完整fiscal payload等於Service，annual等於原年度response。不同artifact的created_at不要求相同；兩次checker過嚴的envelope／cache header斷言保留，沒有重試GET或改金融預期。

頁面thread為 `thread_28fc13ad-9658-558f-8165-8a887177a48c`，quarter artifact為 `379cb5af-001c-4495-a22b-d49033e90ea3`，TTM為 `fbdaa84c-07f1-4f0c-a7c0-3acd4527646f`，annual為 `6905c15f-e013-4110-b50f-ecb9892687f3`。本機證據在 `retained-original-recovery-20261201/publish360-{sources-historical,producer,candidates,delivery,product-historical}/`。[正式publish結果](https://github.com/sosodennis/value-investment-agent/issues/495#issuecomment-7348554189)保留實際操作身分與限制。

原Q05要求的不規則期間拒絕另以test-only commit `3d4816ea`補齊：79／106天季度、348／384天TTM精確拒絕原因與正常100／490控制。Focused6項通過並獲未作者審閱；dated annual FCFF原准入契約與既有CI回鏈通過。正式程式與執行中的a886來源身分不因這個測試提交改寫。

目前三案真產品共975個fiscal格通過限定獨審。Microsoft current的325格與年度Core/workspace、最終完整restore、適用Q01–Q14綜合判定、最終CI與main仍待完成。Current前兩份來源成功後，第三份在啟動前遇Docker socket斷線；原錯誤保留。Daemon自行恢復後核對原containers/env/capacity未變，只續未啟動七份，不重跑已完成項目。PR #562保持Draft。

## 顯示已發布結果的新產品驗收

使用者於 2026-12-02 核定 `published-statement-serving-v1`，規範見 [canonical 設計](../../fundamental-service/docs/fundamental-enterprise-grade-target-state.md#serve-published-statements-without-rerunning-release-verification)與 [PR #563](https://github.com/sosodennis/value-investment-agent/pull/563)。一般 render、saved GET、reload、focus、初次開啟及切頻讀取保存的已發布結果。完整來源、candidate、parser、resource、replay 與 release 驗證留在 prepare、publish 或明確 audit 作業。舊 per-read 完整重驗的 FAIL 與 verdict 保留原義，不再作新顯示路徑的驗收前置。

Core commit `078fb55bfe4d72cad7afce258f514b6e42a85d60` 移除 saved GET 的 `FiscalArtifactCurrentReader` 及唯一 caller 的 port、factory、export。登入、organization/thread/artifact/run-reference ownership、保存 payload 的 schema/digest consistency 與 fiscal `private, no-store` 保留。此 diff 的獨審 head 為 `ad5761f8`，兩者 tree 相同；未作者 focused 79 PASS，architecture guard 通過。

正式 Core image 為 `sha256:45e6c0c68d99d9095d3e5048f251d48e16ee9d973a5d48a90ed1f6cdf1f84f15`。832 份部署 source files 與該版本相同。僅替換 Core，其他 33 個 running runtimes 的 IDs、images、start times 保持，DB/session、前端及原 Service 沒有重置。

將 Core 的完整重驗依賴刻意設為不可連線，並從容器內確認 connection refused。正式 frontend 24201 的季度及 TTM saved artifact GET 均回傳 200，單次耗時分別為 0.320、0.324 秒。兩份完整金融 graph、provenance、edition、manifest、cutoff、frequency 與原獨立 325 格已核的 `3b78c8f5` 結果完全相同。這是新路徑的顯示觀察，不是原驗證作業的速度比較。未登入回傳 401，錯 thread 回傳 404，均無財務 payload。

真正 IAB 頁面已 reload 原季度 saved URL，顯示八季三表並打開 Q4 Revenue `102466000000`、全年輸入 `416161000000` 及 SEC 原文入口。另重開 TTM saved URL，查到 `478834000000`、實際 364 天與四個季度輸入。完整重驗依賴仍不可用。這是 UI 抽樣，沒有冒稱逐格點擊。完整結果的核對由另存的 API equality 記錄涵蓋。

[正式 saved GET 與 UI 結果](https://github.com/sosodennis/value-investment-agent/issues/495#issuecomment-7332165059)記錄舊 Core 版本的結果。#563 定義的 published-result serving 已實作至 Service 與 Core，並在本票隔離 Docker runtime 部署。

### Published statement serving 切片，2026-12-02

Serving policy 是 `published-statement-serving-v1`。Service 從正式 fiscal release 準備 immutable quarter 和 TTM 結果。正常 API read 讀取已發布 snapshot。Core saved artifact GET 讀取已保存 payload；兩條路徑都不遍歷來源 closure，也不重跑 candidate、parser、resource、replay 或 release 驗證。返回 payload 自身的 bytes、hash、schema 與 binding 檢查保留。完整發布驗證仍由明確 prepare、publish 與 audit 作業承擔。

本次 Service image 是 `sha256:037a4d8a59aefee2786eb869cabd932da98b837d1996db4768887239f0cebc5a`，來自 commit `12f0dc5bb477f06f35d2593b65285b3afcec6e0f`。映像中的252份 Service Python 檔案與該 commit 相同。Materialization 仍沿用原 commit `3b78c8f556f763c6b53d0c94e73485788cb85ff9`、release manifest `84040c6ee70e782df929f4b9f05a6e7e60c72ae6cae2cbbebd68ccafa9ff744c`、原293c capture lineage 與 cutoff `2026-11-24T00:00:00Z`。這次 serving build 沒有重新擷取或驗證來源，也沒有改寫 release 身分。

在隔離 runtime 中，writer 使用既有 PostgreSQL login 明確準備該 release 的快照，exit 0，耗時8.081秒。結果 artifact ID 為 `fiscal-published-result-v1:84040c6ee70e782df929f4b9f05a6e7e60c72ae6cae2cbbebd68ccafa9ff744c`，SHA-256 為 `96933931d229937de631e46a17a40f74a47f0638eef2e23dfe6ce1e0c2f92c1e`。只讀 Service 將該 runtime 的 content root 掛為唯讀，並載入既有的 static model trust roots 以符合通用 readiness。它沒有 source、parser 或簽署私鑰掛載。Service readiness 為 ready，SEC identity resolution 為 false，符合此次只讀已發布結果的 serving 範圍；來源 validation 的原 runtime 與證據身分分開保留。

認證 Service API quarter 與 TTM 都回 HTTP 200，signed deadline 30000 毫秒，HTTP transport 35000 毫秒。完整結果和原 release 輸出相等。Quarter SHA-256 digest 為 `785fc2f2c3e2e38f1352ead14706c421f30aa4a451f118ad682faba09dcfb220`，TTM 為 `d23ba1b38733b8c672836d776e021ef5167ebf1d8f61a4e75b423274a4e5cc75`。未認證仍為 401，錯 issuer scope 仍拒絕，沒有財務 payload。

同一 Core 與前端 runtime 已建立並保存 quarter、TTM 與 annual 報表。三頻的逐次切換都顯示保存的資料。Quarter 有八季及三張表，TTM 有五個連續的364天期間及三張表，年度有五期及缺失 FX 標示維持原樣。UI inspector 顯示完整精度、quarter Q4 的 `fiscal_year_minus_nine_months` 公式與 signed inputs。年度 report reload 後仍能讀取。

另停用 published Service 並測試既有 quarter 與 TTM saved GET。兩個 GET 都回 HTTP 200，完整 JSON 與原結果相等，耗時分別0.448秒與0.378秒。各自 payload SHA-256 仍為 `34f9d7c4460d811fb01b676b071ca56134c1d98ab1868f4a112d236f3c201851` 與 `85f6c284a206779672a36800d5e3393134109832b796626c6ccb9370dbeb9e8b`。這證明 saved artifact GET 不依賴 Service 可用性。停止 Service 時的年度 reload 與 TTM saved URL 也能載入結果。這是 saved GET 驗證，不聲稱停機期間可以建立新報表或取得尚未保存的頻率。

證據檔保存在本機驗收目錄 `~/.codex/issue-evidence/495/retained-original-recovery-20261201/published-service-12f0dc5b/`，包含 image source equality、快照準備與 Service API 結果、Compose/preflight/runtime tuple、App create/read HTTP receipts 與 saved GET offline receipts。CUA 曾驗證線上季度和 TTM render、切頻、inspector 與年度 reload。瀏覽器操作觀察不代表325格都已點擊。所有身份、organization、thread、artifact ownership 仍按 Core boundary 檢查。

舊 driver 在停機測試時誤執行了兩次 create POST，覆寫本輪先前的兩份成功 create 收據。失敗的503與說明保留，既有 artifact 及其完整相等的 saved GET 收據不受影響。服務恢復後的 create 驗證使用新的獨立目錄，driver 禁止覆寫證據。先前的 workspace 切頻成功觀察仍保留。舊 Service 的 HTTP 500、503 歷史 verdict 保留。它們基於逐次完整重驗的舊顯示設計，不作新 saved-read 的必要 blocker。

這是 Apple 一案的真實服務與 workspace 切片。其他三案、1300個 fiscal 格、500個 annual 格、Q01–Q14、完整 restore、最終獨立審閱、CI 全完成及 main 交付仍未完成。PR #562 保持 Draft。

### Apple historical 的第二條完整產品切片

Serving commit `a0bf62a78a8597ee028872a1b4f16a01963e5b14` 的獨立 Service checker 已通過 Apple historical 的200個季度格與125個TTM格。另以 Decimal 重算196個DAG節點及56個crosschecks，核對原件、PIT、真期間、來源及簽章。Materialization 和原293c capture lineage 保持原身分。Manifest 為 `9234ac31d9da82c770409eab3e650f5780071f373c9c44dff1de133b53363e41`，cutoff 為 `2024-11-02T00:00:00Z`。

原 publish 在120秒期限失敗，維持 FAIL。後續唯讀核對確認同一 manifest／verification pair 已持久保存，並由既有 activation owner 完成 pinned read、授權及同交易 CAS，43.007秒、exit 0，revision `0/null → 1`。這是獨立的恢復與 activation 成功，不追溯變更原 publish 判定。明確 snapshot preparation 及新季度、TTM 認證 Service API 均成功。

同一 App 已接入 `Apple historical statements`，真實頁面完成新建季度報表、切換 TTM／年度、TTM saved URL reload 及快速季度／TTM切換。頁面顯示八季三表、五個TTM windows，保留FY2023第一季98天及首個TTM的371天。Q4 Revenue 完整值 `89498000000`，公式 `fiscal_year_minus_nine_months`；inspector 可追到全年 `383285000000`、九個月輸入及 SEC accession `0000320193-24-000123`。TTM Revenue 完整值 `383285000000`，保留四個連續季度輸入。FX 仍為 `required_quarter_unavailable`，沒有補零。年度FY2023同值保留 later comparative 與原期間。

未作者以原 session 對上述UI建立的三個artifact各執行一次GET，均為200。季度與TTM完整結果等於已獨審325格的Service輸出；年度完整response等於獨立annual500中的historical輸出。這同時涵蓋完整provenance、edition、cutoff、frequency與digest。UI仍是指定值抽查，沒有宣稱逐格點擊。

| UI建立的報表 | Artifact |
| --- | --- |
| Quarter | `e71deb73-cec6-4fa9-b1bb-9dcb97dbc14e` |
| TTM | `95387cd6-0c55-4e6c-bf09-f3a4e52036d8` |
| Annual | `efc1e76b-1fa3-4d1e-9a1f-50299f462fb6` |

三者 thread 為 `thread_4adf8275-5fb7-571e-9b0e-1c6b088b53b0`。本機證據在 `~/.codex/issue-evidence/495/retained-original-recovery-20261201/published-service-a0bf62a7/apple-historical/`，包含當前runtime tuple、HTTP receipts、`independent-service325-review.md`及`ui-artifact-review/`。一般UI與saved GET讀取已發布內容，不增加來源重驗或角色。

### 四案年度 Service API 回歸

同一 serving commit 已接回四案年度 release。Apple current先前已轉入，其餘三案本輪沿既有transfer owner接回。未作者 checker 通過500格，490 reported、10 missing FX，四案回應與原31b版本完整相等，沒有改寫凍結golden。Microsoft historical FY2020稅前收入的later comparative QName採原31b profile已允許的概念，原primary-year QName不當成所有後續比較期的固定context。checker v1的首錯與v2的選樣修正分開保留。

證據在上述serving目錄的 `annual-four-cases-json-boundary/independent-annual500-v2-review.md`。這是四案年度Service API回歸，兩案Microsoft的App／workspace及季度／TTM仍未完成。全1300格、Q01–Q14、restore、最終獨審及main交付保持未完成；PR #562保持Draft。

## Apple current 的原發布與舊讀取設計


2026-12-02 的整合交付位於 [PR #562](https://github.com/sosodennis/value-investment-agent/pull/562)，前端修正 commit 為 `7ac40188c10453428716236f8687ad9f7ebdbf36`。Service materialization 使用 `3b78c8f556f763c6b53d0c94e73485788cb85ff9`，image 為 `sha256:168fc265647957d844422f9e41e9fd09b427f3c7a491053e1ad3b34b772d726e`。該階段的 operator、preflight 與前端修改沒有變更 Service package 或 Core 執行程式；Core 的後續變更另見上方新產品驗收。原 source-stage 證據保留原版本。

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

隔離 runtime 已合併為一個非 admin writer 及一個 SELECT-only reader，保留必要簽署身分。已安裝的正常命令不另加逐步人工批准。當時前端只合併同 identity 在途 GET 的 focus 事件，完成後仍重新檢查 current 與權限；完整 current 重驗要求現已由上方新產品決策取代。Quarter 的 FY 鏈標記僅在表頭顯示 Q4，原金融 payload 與 evidence 不變。這四檔修正已經未作者審閱，25 項 focused tests、typecheck、ESLint 與 hooks 通過。前端 image 為 `sha256:fa2bb8c324c8c99b51b069dd2d295f4370ecdecb452312b436db8f228dc39530`。

修後頁面在 320、390、768、1440px 均無整頁橫向溢出，表格保留局部橫捲。Light、dark、鍵盤 Tab、Escape 及原按鈕焦點返回已實測。真正 200% browser zoom 與 touch 尚未完成，Q13 保持 partial。

季度頁面首次載入期間仍出現 `REQUEST_DEADLINE_EXCEEDED`，request `530941eb-cf16-4c66-97e0-7c86596b1d80`，最後才顯示成功。原 FAIL 保留。已證實在途 focus 會重發讀取的程式機制，但該次 503 的因果與暴露頻率仍未知，不能稱前端修正已解決所有逾時。

本切片的公開結果及限制分別記於 [Service 與首次 workspace 結果](https://github.com/sosodennis/value-investment-agent/issues/495#issuecomment-7329620195)、[前端修後結果](https://github.com/sosodennis/value-investment-agent/issues/495#issuecomment-7330251608)。PR 保持 Draft。其他三案、完整 1300 fiscal 格、500 annual 格、Q01–Q14、restore、最終獨立審閱及 main 交付尚未完成。

## 保留年度 release 接回

[#561 的正式 transfer 與 API 結果](https://github.com/sosodennis/value-investment-agent/issues/561#issuecomment-7329781128) 保留年度 manifest `e45b21ec5ec2cf37dc3dbff2d09b98d2cb4958c5084372933fc425b16ef6b5fc`、source revision `31b2483d064e5aee8b3ea6bc79e391eeec6ae7a5` 與原 verification pair。修後 transfer exit 0，65.147 秒。完整集合為 510 artifacts、561 content registrations、511 unique hashes，registration bytes 合計 241,823,258。未作者直接比對 source 與 target bytes，並核原 Ed25519 簽章。既有季度 release、指標及 history 的 11 組前後快照相同。

認證 Core annual create 與 saved artifact GET 均為 200。原 #494 golden 獨立核對 125 格，120 reported、5 missing FX，原 provisional 與 valuation 限制保留。正式頁面亦已從同一 saved edition 切換至年度三表，抽查 FY2026 收入完整值 `478834000000`、實際期間與 SEC 入口。此結果不代表另外三案年度回歸或全 500 格已完成。

## Microsoft candidate 容量首錯與會計封包清理

正常 operator `9294696a8e73fddc8b6b586c2c75ad3e41166f81` 在 historical 九來源 mixed candidate 首次執行125.185秒後返回 exit 2、`FISCAL_CLOSURE_LIMIT`。工作期限1800秒、transport1815秒；沒有timeout或OOM。原FAIL保留，current candidate及相依display/release未執行。此問題由既有[#554](https://github.com/sosodennis/value-investment-agent/issues/554#issuecomment-7336731897)承擔，與被取代的逐次UI重驗要求不同。

唯讀分類准入直接定位至 producer evidence verifier 讀取 accounting basis：registered length8,351,560 bytes，derived集合當時已用1,009,983 bytes，只剩7,378,625 bytes，故在讀取/解碼前拒絕。這不是缺少source-origin的猜測。一次早期診斷在Docker create前遇daemon不可連線；恢復後的materialization只讀診斷因未供retained mapping approvals而提前停止，兩者均保留，不算candidate成功。針對原signed scope的分類准入診斷才取得上述精確邊界。

新producer寫入 `fundamental.fiscal-accounting-replay.v4`／`fiscal-accounting-replay-v4`。封包保存來源與witness引用、完整typed會計結果及四份輸入commitments；原validation/witness/scope/archive bytes由既有source owner保存，不再重複base64。Full verifier核對相同source bytes/refs/hash，再由原evaluator重現完整會計判定；current verifier保留既有prepared語義。Role與protocol必須一致，V4在JSON解碼前最多256KiB。舊V3保留原版本audit reader及身分，沒有改寫舊basis、簽章或歷史verdict。此變更沒有新增角色、key、DB權限或流程。

使用929兩份已簽來源的真實bytes作codec與會計重播核對，historical/current新封包各65,613 bytes；各16個facts、5個bridges及完整review與原signed classification相同。這是新codec對舊來源的行為證據，沒有把它冒稱新operator執行或新簽章。相關17項真來源、舊V3、輸入綁定、偽造結果、期限/上限測試及1項CLI邊界通過；Ruff、mypy1.19.1三份production檔案與architecture guard通過。未作者對相同四檔實際diff審閱為 `PASS_BOUNDED_V4_CODE_REVIEW_RUNTIME_PENDING`，修正了其指出的版本交叉綁定缺口，沒有未解diff finding。另以新V6上限執行73項source capacity／source closure測試通過，確認384MiB滿額後拒絕、16MiB單體上限、derived不得提升為source、typed來源與完整性檢查；mypy擴為四份production檔案通過。

另一個獨立缺口仍未解：九來源72個不同source canonical bodies的完整hash核對下限，historical為278,642,018 bytes，current為305,319,718 bytes，均超過operation的256MiB。它計算累積distinct bytes，同identity與hash去重、GC或streaming不能消除此差額。使用者已明確選擇「採384MiB版本化上限」，resource policy由V5改V6；source operation aggregate為402,653,184 bytes，單body16MiB、derived8MiB及4096 entries保持。程式與超限拒絕測試已採新值，runtime尚未採用。不按source reset、不刪必要原件、不減coverage、不重跑成功來源或將FAIL改PASS。

證據位於本機 `~/.codex/issue-evidence/495/retained-original-recovery-20261201/msft-producer-929-next/` 的 `candidate-publication/`、`classification-readonly-limit-diagnostic/`、`compact-accounting-v4-validation/result.json`及`compact-accounting-v4-code-review.json`。新image／適用pins與accreditation／新producer執行／candidate產品驗收仍未完成；不能以codec測試或獨審取代這些gate。Apple兩條產品切片與年度500格保持原證據身分，全票1300格、Q01–Q14、restore、CI與main仍待完成。

### V6 正式來源與 projection 儲存 V2

`2ca5d98c` operator 已採用 V6，Microsoft historical/current 共18份 retained validation 完成，原293c capture bytes、facts及receipts保持。Historical classification CLI因最後讀取逾期仍為FAIL；獨立核對證實原signed結果及control在120秒內提交，可交正常candidate admission，不重簽或追溯改判。該candidate隨後173.129秒返回 `FISCAL_CLOSURE_LIMIT`：source279,558,075 bytes在384MiB內，derived已用5,361,195 bytes，讀取4,026,482-byte projection時只剩3,027,413 bytes。

最小修正由既有projection owner保存版本化V2儲存表示。完整filing與basis observation在每份body中按canonical SHA去重，ordered proof refs還原原typed input/result；公開金融模型、數值、期間、proof順序、provenance及semantic digest不變。Candidate、envelope及依賴仍綁exact儲存wire hash。Display/read及backup recovery比較解碼後完整結果的semantic digest。V1沿原格式讀取，未改寫舊原件、簽章或已發布Apple snapshots。

原首錯的exact input/result分別由3,460,509／4,026,482 bytes改為1,536,992／2,104,591 bytes，還原canonical bytes完全相同。只精簡input的中間版本在完整Microsoft factory兩案仍FAIL，最後candidate約1,056,454 bytes而derived只剩459,090 bytes，因此同一表示延伸到result，沒有提高derived8MiB。24項四案roundtrip、pool完整性、角色、期限、舊V1及原首錯bytes測試通過。Microsoft兩案完整PG factory在採用已核定candidate1800秒後通過，包含固定650格、重試、唯讀及分類失效拒絕；原60秒測試FAIL保留。這使用真retained facts及synthetic source runtime adapter，不能冒正式新parser或產品PASS。未作者actual diff審閱為 `PASS_SCOPED_CODE_REVIEW`；另10項published-serving與真PG發布/快照/備份還原檢查通過，還原後完整quarter payload及semantic digest相同，舊epoch audit仍拒絕。這是受控fixture驗證，正式新Microsoft candidate、release、產品與最終產品restore仍待執行。證據在 `projection-storage-v2-validation/` 及 `msft-v6-candidates/projection-storage-v2-independent-review.json`，原FAIL保留。

## Microsoft 正式候選與 display，implementation `5d14e73d`

`5d14e73dd27a603a71a90e41bd2a0e5f86306173` 已提交並推送至PR #562，exact head的14個CI checks均為success或適用skip。Operator image為 `sha256:9eaa0d55352bfe71a32d555bfcdb5d81fa9ab478679ddebb4a3cbf93b1bfdc81`，254份Python source逐份hash與Git相同。兩案共18個正常retained validation完成，current與historical各8 matched、1原始DQC refused，原293c capture、facts、receipts與cutoff不變；兩組未作者來源審閱各重算164個保留物件hash。沒有SEC recapture。

兩案classifier CLI均在120秒工作期限後回報FAIL。各一次exact readonly觀察與未作者審閱確認final signed artifact、control、Ed25519、current grant、epoch、V4 commitments、16 facts及5 bridges完整。Control記錄分別在開始109.025432／108.202802秒，實體commit acknowledgement時刻未獨立量測；後續觀察時已committed。這些ref可交原normal candidate admission，不能把CLI FAIL追溯改PASS，也未重簽或重跑分類。

Historical candidate於397.795秒PASS，current於402.946秒PASS；兩份candidate的未作者審閱各直接比對固定325個Decimal、availability、期間與PIT，合計650格一致，沒有呼叫production金融derivation生成oracle。Historical display於114.263秒、current於116.386秒正式PASS，兩份decision的signature、grant、issuance及完整projection semantic digest已獨審。這650格屬正式candidate驗證，不能與既有Apple產品650格相加後冒稱全1300格產品驗收完成。

Historical signed publish於123.838秒FAIL `REQUEST_DEADLINE_EXCEEDED`，工作120秒、transport135秒，無OOM或transport timeout，activation未執行。一次exact manifest與本次時間窗SELECT-only觀察證明，envelope／checks在開始80.283／80.293秒已保存，沒有canary、signing或signed artifacts，manifest／verification pair不存在。其後單次正常唯讀canary owner亦在120秒工作期限FAIL，未寫資料、簽章或重跑publish。這定位必要發布驗證的時間缺口，不能據此宣稱300秒一定足夠。使用者其後核定僅publish採300秒、transport315秒，政策為 `issue-495-publish300-v1`，詳見[時間政策](issue-495-timing-policy.md)。舊兩項FAIL及原signed bytes保持，新操作另記身分與實際結果。

其後正常publish300沿同一image、原order、candidate及decision，實際305.055秒exit1，回傳 `FISCAL_RELEASE_UNAVAILABLE`，無OOM或外層transport timeout，其他runtime未變。一次exactmanifest與本次時間窗唯讀觀察：正式pair仍不存在，只新增canary `f0ce5ff1ca338aa776ffa48ffc33ad628bd169384ecbe704d30fcf7584a283f3`，其recorded_at距operation開始284.078493秒，沒有signing marker或signed verification。未activate，current publish仍未執行。未作者診斷指出finite deadline的ValueError與設定／order／儲存錯誤被同一generic catch合併；時間與逾時一致但不唯一，實際首因及exclusive limiter保持unknown，不能將FAIL追溯改判timeout。證據在 `projection-v2-publish300/`，未自動重試。

後續最小程式修正將 `FiscalReleaseRuntime.apply` 的finite expiry及authorize實際workdeadline分支改成既有 `SnapshotError/REQUEST_DEADLINE_EXCEEDED`，與timezone、order window、設定及儲存拒絕分開。該次沒有改metadata取消／提交owner、absolute deadline、CLIcap或其他政策。4項focused boundary tests、Ruff0.14.10、mypy1.19.1與兩項architecture guards通過，未作者delta審閱無必要finding；不由新錯誤分類反推原300秒首因。其後使用者在主chat直接選定「360」，下一次明確publish採work360／transport375，政策 `issue-495-publish360-v1`；原300秒FAIL及unknown保持。Runner接受上限360，runtime對實際受保護order檢查，只有publish可取得300秒以上預算。新image與必要pins／execution採用、正式publish及後續產品結果另記，不以參數測試冒完成。

公共設定沿用既有roles、keys、grants及accounting accreditation。為保留已簽Apple release的exact suite映射，舊verifier ID維持 `effdca10…`，新 `issue495-73a00e4e-release-verifier-v2` 採 `8f8caca0…`，共用原public key及workflow。最終config volume為 `value-investment-agent-denniswong-495-projection-v2-config-v4-5d14e73d`。12份檔案hash、display對root檔案hash、embedded reader及verifier suite跨檔綁定均直接核對；最終mixed-version restore仍須實測。原origin路徑、helper名稱重用、暫時daemon失聯、共享dict錯值及stale display trust hash的操作失敗／修正記錄均保留，沒有改產品金融值或source identity。

證據位於 `retained-original-recovery-20261201/` 的 `projection-v2-{operator,sources,producer,candidates,delivery-corrected-config,current-delivery}/`。兩案Microsoft release／authenticated API／artifact／workspace、全票Q01–Q14、最終restore、完整審閱及main仍未完成，PR保持Draft。先前原生Chrome已觀察真200% browser zoom，手機393×852可顯示；當次touch因原生視窗輸入定位失敗及當時可用瀏覽器未提供touch控制而UNRUN。這是先前嘗試紀錄，後續新driver結果如下，不改寫舊紀錄。

後續沿repository既有Playwright觸控方式，在正式Apple historical保存頁面完成390×844 Chromium行動觸控模擬：21個trusted touch事件、tap開啟TTM Revenue inspector（完整值383285000000、371days、四季公式）、tap關閉並回焦、原生browser-protocol水平swipe使表格scrollLeft由0至361、quarter↔TTM與同保存URL重載成功，沒有啟動workflow run。兩張截圖已直接視覺核對：完整精度、期間、公式／inputs可讀，頁面不橫向溢出。這補上touch操作證據，不冒實體手機或全cohort UI；原nativeChrome失敗紀錄保留。證據在 `ui-playwright-touch-q13/`。

同頁另以真browser network emulation加入1500ms latency，quarter請求在途後切TTM，舊請求 `net::ERR_ABORTED`、新TTM 200，取消後仍保原TTM artifact與cutoff。這證明取消／避免舊結果覆蓋，不聲稱已收到並丟棄quarter遲到200。整個driver後段因modal開啟後重查隱藏背景locator而FAIL，原FAIL及其範圍保留；只修觀測時序後單獨完成annual touch（FY2020完整值274515000000）、關閉回焦、瀏覽器back回原TTM，未重跑已過切頻。未作者addendum核上述限定證據通過。

另一次有界正式quarter頁面檢查涵蓋320／390／768／1440px與Light／Dark八組，實際document width均等viewport；三表局部scrollWidth均1840，容器分別260／330／452／610px。320px鍵盤ArrowRight使表格scrollLeft增加31，沒有整頁橫向溢出。各組截圖保存，四寬代表圖已直接視覺核對。這些操作補Q13適用子項，不替代Microsoft產品或全票審閱。

`ff2108627420d25e468f163013864e2dffefe2c5` 的CI run `46867915808` 已完成13項SUCCESS及1項適用SKIPPED。同head的63檔actual diff限定靜態審閱未見新增必要finding；reviewer曾撰寫部分原Service，故不聲稱whole-PR獨立PASS。該區回鏈既有未作者e038十檔與6d856六檔實質code review，並保留後續delta及最終產品審閱責任。Reference重現已另獲未作者限定PASS，未以測試或靜態結論替代正式產品。

## Q01–Q14 證據與剩餘範圍

下表對照原固定驗收，不把candidate、reference、unit boundary或UI抽查合併冒稱全產品完成。精確來源、命令與review身分沿上方各切片。

| 驗收 | 已有最強證據 | 尚待完成或確認 |
| --- | --- | --- |
| Q01 | 三案正式產品975格；MSFT current原candidate325格；四案各八季coverage固定 | MSFT current正式release→API/artifact/workspace |
| Q02 | 原件reference全1300重現；Apple歷史196 DAG nodes／56 crosschecks獨立Decimal，MSFT兩案固定325各獨審 | 全產品輸出與上述預期的終端核對 |
| Q03 | 固定direct/derived選樣、衝突、precision、修訂／dimension／unit／cash-basis boundary；40項既有synthetic boundary cases（含正向與負向）與ff210實際CI／test hashes已回鏈獨審 | 固定支持路徑的最終綜合判定；不新增假設變異 |
| Q04 | 四案20個TTM reference windows；Apple歷史完整圖與missing傳遞；既有gap／overlap／duplicate negatives的exact CI回鏈 | MSFT終端結果 |
| Q05 | Apple真53週／371days、MSFT非十二月年結；79/106日季度與348/384日TTM拒絕focused6PASS及獨審；dated年度准入與CI已回鏈 | 最終綜合判定，展示支援不擴張估值資格 |
| Q06 | 全cohort原文instant／cash boundaries reference、三案終端DAG及cash-boundary negatives已回鏈 | MSFT current終端輸出 |
| Q07 | 固定25行policy；EPS／weighted shares／margin明確unsupported synthetic boundaries及其exact CI執行回鏈已獨審 | 最終綜合判定，不新增聚合公式 |
| Q08 | 四案cutoff／basis／availability reference、candidate PIT及amendment／look-ahead／revision negatives執行已回鏈 | 最終全cohort綜合判定 |
| Q09 | 1300 reference完整lineage；Apple終端完整payload、MSFT candidate proofs | MSFT API/artifact的完整provenance核對 |
| Q10 | 已審Core auth/org/thread/artifact boundary、source拒絕、storage corruption／caps；原no-auth401及scope拒絕 | 指定owner負例已回鏈；最終綜合判定保留其實際支援範圍 |
| Q11 | Apple兩案三頻、inspector、quick switch、保存重載、完整artifact equality及離線saved GET；1500ms真網路延遲下取消舊quarter／新TTM成功，annual touch/history獨審 | MSFT current workspace；不冒稱已收到quarter遲到200 |
| Q12 | 同原件reference重播不變、lossless V2、Apple immutable serving、受控PG restore | 最終完整發布集合重啟／mixed-version restore |
| Q13 | 原生Chrome真200%與鍵盤focus；trusted touch、annual touch/history；新320/390/768/1440×light/dark八組實測與窄pane局部scroll | 適用操作的最終綜合審閱，不以單片覆蓋全cohort |
| Q14 | 四案年度Service500格獨審（490有值＋10missing FX），Apple三頻artifact；ff210 CI13成功＋1skip | MSFT current年度Core/workspace、最終受影響回歸／獨審／CI及main |

## 固定預期

2026-12-02 已從原固定保存位置逐份核對132個申報response bodies及2個catalog的SHA-256／length，涵蓋33個accessions及34個case-filing bindings。其capture profile為 `issue495-quarterly-golden-source-capture-v1`，與正式293c capture各保lineage。一次正常離線 `reproduce_fiscal_statement_sources.py --verify` 退出0、11.551秒，`differences=[]`：800個季度格、500個TTM格、500個年度reference、2061個原始observations、784個季度及490個TTM basis rows均重播相符，fixtures逐檔hash未變，未SEC recapture、未導入production金融計算器。這是reference驗證，不冒Microsoft正式產品1300格已通。證據位於 `retained-original-recovery-20261201/reference1300-verification/`。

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

這完成固定 build 的原始來源驗證與 replay 關卡。#521 展示准入、季度與 TTM 推導、release/read、core/artifact、workspace、Q01–Q14 及 main 交付仍待完成。新的 prepare/publish 作業依其實際 source executable、policy 與 resource identity 判定受影響的重驗範圍，不將舊 artifacts 改標新版本。Serving build 改變不自動觸發重驗或取消既有已發布結果的顯示資格。

## 修正與未解關卡

第一輪 source runtime 漏配既有 immutable-parser overlay，正式驗證明確拒絕。修正設定後使用新 tuple，原失敗紀錄保留，沒有放寬 parser guard。

[#524](https://github.com/sosodennis/value-investment-agent/issues/524) 的 operation deadline、SQL、索引、節流、提交及取消清理已完成限定獨立審閱與真 PostgreSQL 回歸。[#525](https://github.com/sosodennis/value-investment-agent/issues/525) 的完整 CLI report JSON 輸出已修正，正向測試涵蓋 Path、時間與保存的 evidence，並以本次正式 Apple CLI 重跑。兩票均待全功能及 main 驗證，不在切片整合時結案。

[#521](https://github.com/sosodennis/value-investment-agent/issues/521) 的原始 DQC blocking finding 保持拒絕。可信 source-bound witness、獨立 accounting classification、分權簽署 decision、期限及撤銷檢查尚未完成。[#522](https://github.com/sosodennis/value-investment-agent/issues/522) 的新 cache 資源已建立，但年度與 fiscal runtime pins 在同一服務共存，以及 #494 四案的正式 read/replay，仍須完成。

## 檢查範圍

`293c068c` 整合後的 golden/source/CLI 聚焦測試為 195 passed、1 個需要 PostgreSQL 的 skip，exit 0。CLI 修正作者另以 owned PostgreSQL 執行 116 項相關測試，全數通過。獨立 CLI reviewer 執行非空三命令輸出與 deadline 回歸，2 passed、1 PostgreSQL skip，並額外核對 strict DTO 拒絕不完整 payload。

前一個 adapter 版本 `1d608959` 的 [CI](https://github.com/sosodennis/value-investment-agent/actions/runs/45513797328)、[本版本 CI](https://github.com/sosodennis/value-investment-agent/actions/runs/45517088588) 及首份驗收 metadata 的 [CI](https://github.com/sosodennis/value-investment-agent/actions/runs/45517972808) 均已通過。Ruff、mypy、兩個 architecture guards 及 52 個保護檔案的逐位元組核對已有本切片證據，不能代替 browser 驗收。
