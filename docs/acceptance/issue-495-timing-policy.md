# #495 驗收時間預算 v2 與 HTTP 30 秒更新

使用者於 2026-11-30 核定，將 [#495 季度與 TTM](https://github.com/sosodennis/value-investment-agent/issues/495) 交付鏈的可接受執行時間加倍。政策 ID 為 `issue-495-timing-v2`。本政策取代先前對本票時間預算「不得延長」的限制。

核定完成，程式、部署與驗收 driver 的採用尚待驗證。本文件不表示新門檻已在執行中的 runtime 生效，也不表示 #495 已通過驗收。

## Release publish 300 秒更新

使用者於 2026-12-02 核定 `issue-495-publish300-v1`：本票 fiscal release publish 的單次 work budget 由 120 秒改為 300 秒，外層 transport 為 315 秒。此項覆蓋下方 v2 的 publish 數值；HTTP 30 秒 v3、display／activation 120 秒及其餘操作預算保持。

入口建立一次 absolute deadline，publication verification、readonly canary、簽署、提交及輸出均消耗同一剩餘預算。既有 release runner 已接受最高 300 秒；採用須記錄實際 argv、work／transport、image、source revision、candidate／decision、order identity、elapsed 與結果。不得在內層重設預算或沿用硬編碼 120 秒。

此核定允許沿既有 owner、相同 candidate／decision 與原有效 order 執行一次新 publish，先核對 partial artifacts 與冪等性，不重跑未受影響的來源或 display，不延長 credential／grant 有效期。原 publish 120 秒及 readonly canary 120 秒 FAIL 保留；300 秒不保證成功，也不授權無限重試。UI／saved GET 仍讀已發布 immutable snapshot。正式產品、完整 cohort、Q01–Q14、restore、獨立審閱、CI 與 main 仍須實際通過。

使用者先核定條件式 `issue-495-publish360-v1`，其後在主chat直接回覆「360」，核准在原300秒首因unknown的情況下，下一次明確publish採work360／transport375。此直接選擇解除是否適用的待決，不將原300秒FAIL改判逾時。CLI上限由300改360，實際受保護order必須為publish才可取得300秒以上預算；activation原上限與實際120秒預算保持。360後不自動繼續加時或循環重試。其他拒絕按實際原因處理，單一absolute deadline、取消／提交、expiry、容量與所有金融／來源／權限契約保持。程式接受不表示新image／owner已採用或發布成功；實際操作記錄見[驗收紀錄](issue-495-acceptance.md)。

## HTTP 30 秒更新 v3

使用者於 2026-11-30 追加核定，將 authenticated Fundamental Service fiscal HTTP read 的正式可接受預算改為 30 秒。政策 ID 為 `issue-495-http30-v3`。本節只取代 v2 表中的下列三項；v2 的其他數值及限制保持。

| 呼叫邊界 | v2 | HTTP 30 秒更新 |
| --- | ---: | ---: |
| 直接 Service fiscal read 的 signed absolute deadline 與部署 `FUNDAMENTAL_SERVICE_MAX_REQUEST_MS` | 10000 毫秒 | 30000 毫秒 |
| 直接 Service HTTP driver 的 transport timeout | 12 秒 | 35 秒 |
| Core 部署 `FUNDAMENTAL_SERVICE_TIMEOUT_SECONDS` | 20 秒 | 35 秒 |

35 秒的外層等待為 30 秒 Service 工作與回應接收保留餘量，不授予額外的有效計算時間。Core statement route 的整體 absolute deadline 維持 60 秒，外部 API/artifact driver 維持 70 秒。Core 繼續向下傳原 route deadline；Service 沿原 owner 取 signed deadline 與本機 30000 毫秒 cap 的較早者，transport 沿原 owner 取剩餘 route 時間與 35 秒的較小者。不得在巢狀工作或重試重新取得預算。

這是 #495 隔離部署及驗收 driver 的設定採用。既有 Service 與 Core 的共享預設不改。Owning code 已能解析正整數 request cap 及正數 caller timeout，必須記錄實際部署值、signed deadline、argv、route、image、source revision、request/command identity 及 elapsed，才能證明新操作採用成功。文件更新不代表 runtime 已生效。

本次不改 source/candidate 1800 秒、registry 60 秒、source producer 120 秒、display/publish/activate 各 120 秒，亦不改 SEC retry、TTL/grants/expiry、容量、年度及 restore 預算。原完整 bytes/hash/current/whole/epoch、來源與金融契約、取消及逾期提交、same-transaction/CAS 與權限邊界全部保留。

執行中操作保留原預算與 signed bytes；本政策只適用尚未啟動的新操作。舊 HTTP 5 秒／10 秒 FAIL、部署準備 FAIL 與原 verdict 保留，不追溯 PASS。增加等待不證明原逾時已修，也不授權無限重試。正式季度與 TTM、325 格切片、全部四案 1300 fiscal／500 annual、Q01–Q14、API/artifact/workspace、restore、獨立審閱、CI/main 仍須實際成功。

## v2 核定預算

下列數值是每次操作的預算，不是整票工期、可重試次數或各子步驟可重新取得的時間。

| #495 操作或呼叫邊界 | 原預算 | v2 預算 |
| --- | ---: | ---: |
| Fiscal source CLI 的 discovery、validation、retained read、candidate preparation 與 candidate read | 900 秒 | 1800 秒 |
| Fiscal registry operator | 30 秒 | 60 秒 |
| Fiscal source producer operator | 60 秒 | 120 秒 |
| Display decision、release publish、activation，各自一次操作 | 60 秒 | 120 秒 |
| Authenticated Fundamental Service fiscal HTTP read | 5000 毫秒 | 10000 毫秒 |
| 直接 Service HTTP 驗收 driver 的 transport timeout | 6 秒 | 12 秒 |
| Core 呼叫 Fundamental Service 的 caller timeout | 10 秒 | 20 秒 |
| Core statement route 的整體 deadline | 30 秒 | 60 秒 |
| Application API 與 saved artifact 外部驗收 driver 的 transport timeout | 35 秒 | 70 秒 |

Source CLI 若採用原先 60 秒的短操作範例，對應為 120 秒；正式 source 與 candidate 驗收的原 900 秒預算對應為 1800 秒。相同邊界只加倍一次。Transport timeout 只限制外層等待，不能延長 signed request 或內層操作的 deadline。

本政策限定 #495 的驗收鏈。SEC 節流、retry 間隔與次數、簽章及 token TTL、grant、trust root、command 與 witness 的有效期限、資源容量、年度獨立流程及 backup/restore 預算各沿原契約。它們不因這次時間決定自動加倍。

## 採用與判定

新操作從入口建立一次 absolute deadline。巢狀工作、metadata、lock wait、body read、hash、publication、提交及輸出共用同一剩餘預算。到期後的拒絕、取消與提交邊界仍須成立。外層 driver 等待較久不會讓到期結果取得有效資格。

採用時必須核對 owning code 的參數上限、實際 CLI argv、Service `FUNDAMENTAL_SERVICE_MAX_REQUEST_MS`、Core `FUNDAMENTAL_SERVICE_TIMEOUT_SECONDS`、route deadline 與 driver timeout。不能只更新文件或外層 timeout，就宣稱已採用 v2。共享設定若影響其他 caller，仍須檢查該影響。

每份新驗收紀錄須保存政策 ID、實際採用值、implementation commit、image 與 runtime tuple、操作開始及結束時間、elapsed、request/command ID 和結果。若某邊界仍沿舊值，記錄該事實，不標成完整 v2 驗收。缺少 elapsed 或正式功能證據時，維持未驗證。

執行中的操作保留啟動時已記錄的預算。新政策不修改既有 process、signed bytes 或 receipt，也不要求為改政策而中斷或重跑。後續新操作採用已落實並記錄的 v2 設定。

舊 HTTP 5000 毫秒、publish 60 秒及其他失敗保留原 FAIL、source identity 與錯誤。即使舊 elapsed 落在新預算內，也不能追溯改為 PASS。新操作的實際成功才是新證據，時間上限放寬本身不能取代缺失的成功結果。

來源准入、Decimal、真實期間、PIT、provenance、完整 bytes/hash、current/whole read、epoch、freshness、權限、same-transaction 與 CAS 檢查全部保留。固定 cohort、年度回歸、Q01–Q14、authenticated API/artifact、workspace、獨立審閱、CI 與 main 交付沿原驗收條件。時間加倍不會解除 [#524](https://github.com/sosodennis/value-investment-agent/issues/524) 的提交期限責任或 [#554](https://github.com/sosodennis/value-investment-agent/issues/554) 的容量責任。

## 原值依據

原值依據為 `f486fb2f97d2934c2185cd67be49bd12625e63c4` 的實作與正式驗收入口。本政策的文件提交獨立於該實作，不更改其既有證據。

- [Fiscal source CLI](https://github.com/sosodennis/value-investment-agent/blob/f486fb2f97d2934c2185cd67be49bd12625e63c4/fundamental-service/src/fundamental_service/fiscal_source_runner.py) 的原預設及上限均為 900 秒，因此 1800 秒採用需要 owning code 更新。
- [Registry](https://github.com/sosodennis/value-investment-agent/blob/f486fb2f97d2934c2185cd67be49bd12625e63c4/fundamental-service/src/fundamental_service/fiscal_registry_runner.py)、[source producer](https://github.com/sosodennis/value-investment-agent/blob/f486fb2f97d2934c2185cd67be49bd12625e63c4/fundamental-service/src/fundamental_service/fiscal_source_producer_runner.py)、[display](https://github.com/sosodennis/value-investment-agent/blob/f486fb2f97d2934c2185cd67be49bd12625e63c4/fundamental-service/src/fundamental_service/fiscal_display_runner.py) 與 [release](https://github.com/sosodennis/value-investment-agent/blob/f486fb2f97d2934c2185cd67be49bd12625e63c4/fundamental-service/src/fundamental_service/fiscal_release_runner.py) 保留各自入口與同一 absolute deadline 的責任。
- [Service operations](https://github.com/sosodennis/value-investment-agent/blob/f486fb2f97d2934c2185cd67be49bd12625e63c4/fundamental-service/src/fundamental_service/operations.py)、[Core client](https://github.com/sosodennis/value-investment-agent/blob/f486fb2f97d2934c2185cd67be49bd12625e63c4/finance-agent-core/src/agents/fundamental/infrastructure/fundamental_service_client.py) 與 [statement route](https://github.com/sosodennis/value-investment-agent/blob/f486fb2f97d2934c2185cd67be49bd12625e63c4/finance-agent-core/src/agents/fundamental/composition/statement_routes.py) 分別擁有 Service request cap、caller timeout 與 route deadline。
- 既有驗收入口 `content-reviewed-formal-f486fb2f/scripts/http_read.py` 使用 signed deadline 5000 毫秒及 transport timeout 6 秒。`core-app-cd462-resume/read-http.py` 使用外部 transport timeout 35 秒。這些是 retained acceptance evidence 中的 driver，後續採用須保留新舊版本身分。
