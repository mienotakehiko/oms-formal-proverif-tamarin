# 最終ケース対応表

最終実行：run-005。10ケース群、parser guard 11入力。checks_passedは予測一致を指す。

| case | 予測 | 観測 |
|---|---|---|
| stable | path verify succeeds; bound snapshot yields [1] | 署名検証成功、結合済みfrom_str=[1] |
| overwrite | verify A; mutate; from_file [2] despite equal pre/post hashes; early bound from_str [1]; late binding and reverify reject | from_file=[2]; early from_str=[1]; late binding=GuardRejected; reverify=Signature mismatch |
| atomic-replace | verify A; mutate; from_file [2] despite equal pre/post hashes; early bound from_str [1]; late binding and reverify reject | from_file=[2]; early from_str=[1]; late binding=GuardRejected; reverify=Signature mismatch |
| symlink-target-content | verify A; mutate; from_file [2] despite equal pre/post hashes; early bound from_str [1]; late binding and reverify reject | from_file=[2]; early from_str=[1]; late binding=GuardRejected; reverify=Signature mismatch |
| symlink-retarget | verify A; mutate; from_file [2] despite equal pre/post hashes; early bound from_str [1]; late binding and reverify reject | from_file=[2]; early from_str=[1]; late binding=GuardRejected; reverify=Signature mismatch |
| symlink-default-policy | sign refuses symlink without allow_symlinks | ValueError: Cannot use '/home/user/workspace/OMS-Completion-20261104/filesystem/run-005/fixtures/symlink-default/tokenizer.json' because it is a symlink. This behavior can be changed with `allow_symlinks`. |
| signature-tamper | InvalidSignature before snapshot/load | InvalidSignature:  |
| shards-auto-config-error | observed in run-003: float shard_size restoration fails, not an integrity rejection | TypeError: 'float' object cannot be interpreted as an integer |
| shards-minimal | signed offset digests bind A snapshot with full coverage; whole-file guard refuses shards; changed path loads [2] then verification fails | 251 bytes / 4区間；from_str=[1]、変更後from_file=[2]、変更後再検証不一致 |
| strict-parser-guards | authenticated local malformed metadata rejected by narrow guard | 11入力でGuardRejected |
