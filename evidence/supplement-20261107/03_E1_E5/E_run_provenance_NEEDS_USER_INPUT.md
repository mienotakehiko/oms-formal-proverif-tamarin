# E1-E5 新規実装実験 — 実行来歴メモ（記入用）

- 実行日（日本時間）：** 2026.11.6 **
- 実行OS / Ubuntu distro名：** Ubuntu-24.04 **
- 新規結果CSV：`~/oms-impl-check/m6/m6_results.csv`
- 実験スクリプト：`~/oms-impl-check/m6/run_m6.sh`
- E1-E4のケースログ：`~/oms-impl-check/m6-work/log_E*.txt`
- E5：`m6_results.csv` の`E5`行が記録。通常、独立した`log_E5.txt`は生成されない。
- `model-signing` 固定バージョン（主実験）：`1.1.1`（実行環境でのバージョン確認：** model-signing==1.1.1 **）
- E4c / E4dの`MS_MAIN`実行バイナリの所在・コミット・SHA-256（実行時の記録がある場合のみ）：** 4a233e054b40008675b1dab045e5dd44aae3c2ba8093f56251435ee8ffbd11c0 **
**
E4c/E4dのMS_MAIN実行ファイル：
/home/author/oms-impl-check/venv-main/bin/model_signing

Git commit：
1cb0e75f5794120c431c528d943a6a253b05c3b6

SHA-256：
（sha256sumで取得した64桁の値）

確認方法：
venv-mainのdirect_url.jsonおよびsha256sum
**

- 専用の仮想環境：使用したが**その本体は共有しない**
- 私有鍵・CA秘密鍵・署名bundle・`m6-work`全体：**共有対象外**

## 元の実行コマンド（当初の案内に基づく再構成；実際の履歴があれば記入）

```bash
bash "$HOME/oms-impl-check/m6/run_m6.sh" "$HOME/oms-impl-check/m6-work" \
  | tee "$HOME/oms-impl-check/m6-console.log"
```

- 当日の環境変数 `MS_MAIN`：** 当日の環境変数MS_MAIN：実行時の環境変数値は未保存。実行マニュアルでは /home/author/oms-impl-check/venv-main/bin/model_signing を指定。E4c/E4dの実測結果は取得済みだが、当日の設定値そのものは未確認。**
- 他の環境差：** なし **

上記は再現コマンドの例であり、過去のシェル履歴を自動復元したものではありません。
