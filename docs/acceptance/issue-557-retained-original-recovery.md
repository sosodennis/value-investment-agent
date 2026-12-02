# #557 固定原件恢復紀錄

2026-12-01，Refs #495、#557。本紀錄只涵蓋原件定位、保存與 retained-validation owner 的局部驗證，不代表季度／TTM 正式交付完成。

## 原件與來源基準

已從原 `293c068cc8cca6a4329b13a21f88ce93c1b47326` fiscal runtime 讀回固定 Apple 八個 validation、32 個 receipt 及其 32 個 response body。Validation canonical bytes、artifact refs、receipt dependencies、body SHA-256 與長度全部相符。Response bodies 合計 63,389,272 bytes，沒有 SEC provider call。讀取時核對的 content root 為 `/var/lib/fundamental/content`。

原容器 ID 為 `168605661ad003a45d05a6a33be5b8ce87d6d1c49b159d61e38d0dbac4e1fb7a`，image 為 `sha256:c4acfec35c905d43ceba333beb3a1dc07c1e4cd6b206a3726d4aa3ff87b31c8a`，volume 為 `value-investment-agent-denniswong-495-fiscal_fundamental-service-data`，與原 [runtime tuple](issue-495-runtime.json) 相符。此次沒有停止、重建或原地 migration 原 runtime。

獨立審閱者另以純檔案讀取核對全部 72 個物件，共 73,082,486 bytes，全部符合固定 hashes。Owner read 報告 SHA-256 為 `09b028cb2c7903a59604ed7f640c92501c0fc48df87ba7e71aa2050f852e3b73`。

產品要求是正確申報、accession、期間、會計內容與獨立數值預期。某次 capture 的 hash 同時界定該次證據身分，重播不得替換。`293c` exact-byte 選擇也已由本輪驗收封包固定；它不是要求產品永遠只能使用該版本。若需更換 capture，須保留兩組 lineage、核對來源差異並重新驗證受影響階段。本次已找回原 bytes，沒有採用 `007d` 替代，沒有更改 golden 或凍結選擇。

## 先前缺件判斷的界線

目前產品 runtime 與原 fiscal runtime 是不同資料集合。產品庫存在同 ID、不同內容的 32 個 receipt，不含八個原 validation；不能把產品庫讀不到當成原 runtime 遺失，也不能覆寫合併兩組 capture。

先前一個恢復檢查腳本把 `DATA_ROOT` 當成 content root，並截短一個 digest。該結果不能證明原件遺失。已檢查的 annual 與 c7 備份也屬其他 runtime，只含固定集合中的六個共用 body，沒有這組 validation 或 receipt。

交接摘要曾記 FY2026 Q1 的一條 `content_objects` 登記由舊 owner 讀取時補登。缺少補登前 SQL snapshot 與操作紀錄，原因和頻率仍為 unknown。本次 owner read 前後沒有新增登記。原版本 `PostgresContentStore.get` 本來會執行 `INSERT ON CONFLICT DO NOTHING`，因此本次不把 owner read 稱為無 metadata 寫入能力的唯讀 API。沒有證據支持原件遭刪除或特定 GC／restore 缺陷，後續取得直接紀錄時再追 owning boundary。

## 完整保留備份

沿原 `293c` 的 `fundamental_service.persistence_recovery export` 成功建立 V1 備份，exit 0。原 source volume 唯讀掛載，目的地在 host filesystem；備份操作設 300 秒上限，沒有重新 capture 或改寫原來源。使用 host 目的地，避免在僅餘約 2 GiB 的 Docker VM 中複製整組原件。

| 項目 | 結果 |
| --- | --- |
| Protocol | `fundamental-persistence-backup-v1` |
| Manifest SHA-256 | `afef0004103aad0a21445bb6fd69fc713cad1b20c5d24e400c470e0f434d13f9` |
| Metadata | 19 tables，1,775 rows |
| Content | 984 objects，1,389,257,063 bytes |
| 固定來源覆蓋 | 72／72 objects 從備份逐 hash、長度讀回相符 |

備份與原始 SEC bodies 保留於合法私有 retained storage，不隨公開文件再分發。V1 manifest 保留原 protocol 與 source revision。後續使用原 owner 恢復至新的空隔離庫，再執行官方 migration；不能直接改標為 V2 或覆寫目前產品庫。

## 程式與剩餘驗收

`validate-retained` 以既有 validation ref 重用 capture owner，執行 current parser，另發綁定原 lineage 的 validation identity。未作者審閱已對該 owner 與其行為測試給 PASS。此次聚焦測試為 143 passed、1 skipped；skip 因未配置 PostgreSQL acceptance storage。八個改動檔案的 Ruff lint、format check，以及四個 source 檔案的 mypy 1.19.1 均通過。

原 R39／R43、007d capture、舊 timeout 與缺件檢查各保留原身分和判定。新隔離庫的正式 owner read、current parser validation、classification／admission／epoch、candidate v5、signed release、authenticated API／artifact／workspace，以及完整 cohort、Q01–Q14、restore、CI、獨審與 main 仍須完成。保存成功只解除本次「找不到原 bytes」的前提，不解除整票 blocker。
