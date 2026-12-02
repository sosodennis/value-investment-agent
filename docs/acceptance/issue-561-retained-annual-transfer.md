# 轉入固定四案的保留年度 release

此工具沿用 #561 的 transfer owner，以必要的 `--case` 選擇 #494 已發布的固定四案。它保留原 `31b2483d064e5aee8b3ea6bc79e391eeec6ae7a5` verification、parser、mapping、capture 與 artifact 身分，不重簽、不執行 parser、不向 SEC 請求資料。

| `--case` | 固定原 manifest digest |
| --- | --- |
| `aapl-historical` | `600620653102d3457969e6ccb9ea6d7befada3e885939037270faa6fc4c0f8b0` |
| `aapl-current` | `e45b21ec5ec2cf37dc3dbff2d09b98d2cb4958c5084372933fc425b16ef6b5fc` |
| `msft-historical` | `754215bbc008595f6e190abdc05c859c20b90a56cc24eb695cc804d7ba0e7647` |
| `msft-current` | `f29edbcfa650ec2bf6a0b348c31fee4cfc4d0c7dafd46b2934679addec6dca34` |

每次只轉入所選 case。未知 case 或來源回傳另一個 manifest 都拒絕，不支援任意 release 導入。新增 selector 不代表三案已完成新 runtime 驗收。

先由部署 owner 核對來源及目標身分、內容根目錄與既有角色。來源連線必須是原受保護的 SELECT-only 角色，工具會用公開 owner 檢查其有效權限。目標使用原 Service writer 連線，不新增角色。兩個 content root 必須不同。

`--trust-roots` 必須指向目標部署已核准的 public trust roots。目標尚未准入原年度 verifier／mapping evaluator 時，先由部署 owner 核對原年度與既有 fiscal roots 的無衝突聯集；工具不從來源資料推導信任、不新增 key，也不跳過目標 trust 檢查。

以受保護環境注入 `FUNDAMENTAL_ANNUAL_TRANSFER_SOURCE_DATABASE_URL` 與 `FUNDAMENTAL_SERVICE_DATABASE_URL`，不要把連線密碼放在 argv 或 receipt。設定既有 `FUNDAMENTAL_SEC_USER_AGENT` 以建構原 retained receipt reader 的 policy，並設定既有的 `FUNDAMENTAL_SERVICE_CONTENT_READER_GID`，使新內容沿用目標 reader 權限。從 repository 根目錄執行：

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core python \
  fundamental-service/scripts/transfer_retained_annual_release.py \
  --case aapl-current \
  --source-content-root /protected/source/content \
  --target-content-root /protected/target/content \
  --source-readonly-role existing_source_reader \
  --source-identity original-annual-31b \
  --target-identity fiscal-293c \
  --trust-roots /protected/deployment/public-data-trust-roots.json \
  --deadline-at 2026-12-02T18:00:00+00:00
```

每次使用尚未到期的 single absolute deadline，向下套用同一 metadata operation budget。最後的 candidate pair commit 亦使用既有 transaction deadline guard。stdout 的 JSON receipt 是完成 transfer 的證據，不是新 authenticated annual read 或 500 gate 的 PASS。

工具先驗原 signed pair 與年度 membership，再收齊 snapshot/history components、facts、mappings、原 artifact metadata、registered content media/length 與遞迴 dependency bytes。原完整 payload 衝突一律拒絕，包含 fact digest 未涵蓋的 PIT annotations。每個 content 重新核對 full bytes/hash；容量沿用 recovery 的 100,000 objects、8 GiB bytes、1,000,000 rows、256 MiB metadata、8 MiB row 上限。每個 hash frontier 至多 512 hashes、4,096 metadata rows、2 MiB metadata。缺少登記的 dependency 不猜 artifact id 或 media type。`ArtifactRecordV1.dependency_hashes` 亦包含 semantic identities，因此缺件判定保留到已登記 bytes 完整收齊後。top-level refs、snapshot/source bodies、facts 的 source hash 與所有 artifact content hash 仍強制要求 bytes；其餘只准下列原 owner 已驗證的 semantic 邊。所有原 dependency fields 原樣保留。

| 父 artifact | semantic identity 的來源與核對 |
| --- | --- |
| mapping approval | 原 signed review 的 `mapping_digest`，與原完整 canonical mapping payload 重算一致。 |
| mapping decision／batch | 原 retained policy certificate 及已驗年度 profile；typed payload、原 content identity、source revision 與 profile 必須一致。 |
| parser action result | 原 typed embedded request 的 `request.digest`，依公開 owner 計算；result 的 artifact identity、canonical bytes 與 exact request/report dependencies 必須一致。 |
| release input | 原 signed manifest digest 與 typed annual signing policy 的重算 digest；request 的 manifest、reviews、profile、source revision、verifier/workflow 與原 pair 核對。 |
| release content report | 原 typed content request 的重算 digest、signed manifest digest；snapshot、fact、artifact 與 regulatory checks 必須符合原來源 membership 回傳與固定 refs。 |
| release decision | 原來源 membership 公開回傳的 regulatory evidence digests，並核 passed decision 的 exact body、input 與原身分。 |

任何父 artifact 無法以這些明確 binding 解釋的 missing dependency 仍拒絕，不將全部 missing hashes 當 allowlist。這些分類只用於固定四案年度 transfer，不新增通用 digest registry。

所有不可變依賴先經公開 publication owner 寫入並讀回。target membership 通過後，最後才由公開 candidate owner 在同一 transaction 提交原 manifest／verification。中斷可留下未引用的 immutable dependencies；使用同一輸入可冪等續作。工具不 activate、不改 active pointer、authority、history origin、epoch 或 heads，不使用 full-backup restore。

## 變更與證據適用範圍

| 實際變更 | owner／binding | 必要重驗與可沿用證據 |
| --- | --- | --- |
| `metadata.py` 有界 hash 查詢 | metadata read owner，新 Service package bytes | 驗 source inventory、完整 closure、缺件／hash／metadata bounds；原 content bytes、refs、signed pair 與原 parser execution 可沿用，不能宣稱整包 runtime unchanged。 |
| candidate transaction 採既有 commit guard | metadata publication owner | 驗到期拒絕、pair rollback、immutable conflict 與正常提交。未改原 signature payload、CAS 或 fiscal observation 驗證。 |
| 薄 operator 接線 | `fundamental-service/scripts/transfer_retained_annual_release.py` | 驗同輸入 retry、完整 payload 衝突、target readback 與 membership。它不是新 source parser／mapping／display policy。 |

`fiscal_preparation_executable_digest`、`display_executable_digest`、年度六檔 executable 與 retained mapping certificate 的 executing file 集合皆未包含 `metadata.py`。本次改動不因整包版本更新而要求原 parser 全重跑；Transfer 操作仍須驗原來源與目標的 membership。正常已發布結果讀取依 `published-statement-serving-v1` 核對保存 payload 自身及存取邊界，不逐次重驗來源。四案仍須實際 authenticated annual read、固定 500 格與適用 #495 其餘 gate。原 PASS／FAIL 保留原身分與適用範圍。

mapping parser report 的 `taxonomy_cache_hash` 是原 cache tree digest，亦可能沒有獨立 content registration。工具以 typed report、exact JSON/body identity及exact source/tree dependencies確認此邊，再將固定 signed taxonomy refs 的完整 archive bytes交給既有 `require_original_taxonomy`／`TaxonomyArchiveChecks`重算tree；source content hash仍必須有bytes。不能僅因report宣告tree digest便放行。
