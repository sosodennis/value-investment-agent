# 固定 e45 semantic-parent regression

`e45-observed-semantic-parents.json.gz` 保存原 source metadata 的 manifest、verification、mappings，及七種實際父 artifact 各一份 exact body／ArtifactRecord。body 解壓後的 SHA256 必須等於原 content hash；沒有補造缺少的 body。

來源為 #561 唯讀 capture `source-annual-current-metadata.json` 與 `source-frontier-first-batch.json`，兩者 SHA256 記在 fixture。正式 first512 frontier 的437 content rows只代表396個不同hash，因此 missing 為116個；本有界 specimen保留其中九個semantic hashes及其七種parent機制，並非全部closure。

`recorded_membership` 來自原 content report，供分類單元測試作固定 expected。它不證明目前 runtime 的金融 membership；正式 transfer 必須先執行公開 `verify_statement_release_membership`，使用當次實際回傳。固定 test 不替代原 source fullbytes/metadata inventory、target transfer、authenticated read 或125／500 gate。
