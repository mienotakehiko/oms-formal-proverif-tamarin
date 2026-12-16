# OMS追補証拠取得マニュアル

**対象：E4c/E4dの当時の実行来歴と、`source-hashes-before.json` に記録された23個の `model_signing` Pythonソース**  
作成：2026-11-07  
環境：Windows PC / WSL2 / Ubuntu 24.04 / 既存の `~/oms-impl-check`。計測の再実行は行いません。

## 0. 今回の結論と限界

- 依頼の**1件目**：E4c/E4dの既存の結果CSV・`log_E4c.txt`/`log_E4d.txt`・`run_m6.sh`を採取できます。`run_m6.sh`は実コマンドの**構文**を与えますが、実行当日の環境変数`MS_MAIN`の**実値**や、その指すCLI実体の**当日ハッシュ**、厳密な**実行日時**を自動保存していません。現在の`printenv MS_MAIN`、現在のCLIハッシュ、`stat`の更新日時で埋めません。
- 依頼の**2件目**：23個の `model_signing` `.py` だけを、その**相対ディレクトリ構成を保って**収集します。各ファイルを当時の `source-hashes-before.json` に保存されたSHA-256と照合して一致した場合だけコピーします。不一致なら現在のソースで「履歴と一致」と宣言しません。
- 元配布ZIP `OMS-GitHub-Reproduction-20261106.zip` には、歴史的な `source-hashes-before.json` の**23ファイルのハッシュ**と `loader_experiment.py` の1ファイルのハッシュ、合計24ハッシュがありますが、23個の `.py` の**実体は含まれていません**。そのハッシュ一覧を参考CSVで同梱します。今回要求された `github-reproduction/docs/不足ソース一覧.csv` 本体はこのチャットに提供されていないため、PC上の正本との照合が必要です。
- SHA-256が一致した同一バイト列を本日取得できたとしても、**そのファイルが当日プロセスに実際に読み込まれたことを新たに証明するものではありません**。24ハッシュ一致と「実体照合1/24」の区別を維持します。

## 1. STEP 1：ツールをWSLに展開

1. この回答に添付した `OMS_E4_23source_追加提出キット_20261107.zip` をWindowsの「ダウンロード」フォルダに保存します。
2. Windows PowerShellで `wsl -d Ubuntu-24.04` と入力し、E系列を計測したUbuntuに入ります。既存distro名が異なるなら `wsl -l -v` で確認して置き換えます。
3. Ubuntuで以下を実行します。

```bash
mkdir -p "$HOME/oms-e4-src-tools"
unzip -n "/mnt/c/Users/Mieno Takehiko/Downloads/OMS_E4_23source_追加提出キット_20261107.zip" \
  -d "$HOME/oms-e4-src-tools"
ls -l "$HOME/oms-e4-src-tools"
```

期待する補助スクリプトは `oms_e4_evidence_inventory.py` と `oms_collect_23_sources.py` の2本です。`--check` は既存実験を変更しません。

## 2. STEP 2：E4c/E4dの既存記録の所在を確認

以下は **Ubuntu** で実行します。

```bash
ls -l "$HOME/oms-impl-check/m6/run_m6.sh"
ls -l "$HOME/oms-impl-check/m6/m6_results.csv"
ls -l "$HOME/oms-impl-check/m6-work/log_E4c.txt"
ls -l "$HOME/oms-impl-check/m6-work/log_E4d.txt"
ls -l "$HOME/oms-impl-check/m6-console.log"
```

最後のコンソールログが見つからなくても、必須の4ファイルがあれば一部の証拠は収集できます。Workdirが異なる場合は **探すだけ** で、元資料を生成し直さないでください。

```bash
find "$HOME/oms-impl-check" -maxdepth 5 -type f \
  \( -name 'log_E4c.txt' -o -name 'log_E4d.txt' -o -name 'm6_results.csv' \) -print
```

CSVに `E4c` = reject / `E4d` = accept があり、元ログに相応のメッセージがあることを確認します。

```bash
grep -n '^E4[cd],' "$HOME/oms-impl-check/m6/m6_results.csv"
cat "$HOME/oms-impl-check/m6-work/log_E4c.txt"
cat "$HOME/oms-impl-check/m6-work/log_E4d.txt"
```

ログに個人の実URIやパスが含まれる場合は、画面・提出用データとも取扱いに注意してください。

### `run_m6.sh`から復元できる「コマンドの構文」

元の実験スクリプトでは以下に相当する呼出しが定義されています（`$MS_MAIN`の当日の展開値は不明）。

```bash
"$MS_MAIN" verify certificate mm --signature mal.sig --certificate-chain ca.crt \
  --san-uri spiffe://org.example/alice
"$MS_MAIN" verify certificate model_v1 --signature alice.sig --certificate-chain ca.crt \
  --san-uri spiffe://org.example/alice
```

これらは**スクリプトに記述された呼出し形式**であって、当日の実行時にシェルが展開した絶対パスを記録した証拠ではありません。

## 3. STEP 3：メモ冒頭の64桁のハッシュの対象を調べる

依頼者が指す**メモ冒頭の64桁**が残っているなら、その値をそのまま控えます。ハッシュ値は32バイトのSHA-256を16進で64文字表示したものですが、**ハッシュ対象が何かは値の長さだけでは分かりません**。特に「CLI本体のハッシュ」と断定しないでください。

まず、既存ファイルの各ハッシュを比較します。

```bash
sha256sum \
  "$HOME/oms-impl-check/m6/run_m6.sh" \
  "$HOME/oms-impl-check/m6/m6_results.csv" \
  "$HOME/oms-impl-check/m6-work/log_E4c.txt" \
  "$HOME/oms-impl-check/m6-work/log_E4d.txt"
```

現在のCLI実体と比較する必要がある場合のみ次を実行します。ただし**この値は現在のファイルのハッシュ**です。

```bash
sha256sum "$HOME/oms-impl-check/venv-main/bin/model_signing"
```

該当するハッシュが見つからなければ、メモに「対象未同定」と記入します。現在のハッシュとの一致だけで当日の `MS_MAIN` 利用を断定しません。

補助スクリプトで行う場合（例：`--hash-hint`には**本当の64桁**を入力）：

```bash
python3 -B "$HOME/oms-e4-src-tools/oms_e4_evidence_inventory.py" \
  --m6 "$HOME/oms-impl-check/m6" \
  --work "$HOME/oms-impl-check/m6-work" \
  --console "$HOME/oms-impl-check/m6-console.log" \
  --cli-candidate "$HOME/oms-impl-check/venv-main/bin/model_signing" \
  --out "$HOME/OMS-E4-evidence-20261107" \
  --check
```

4個の必須ファイルが見つかったら、同じコマンドから `--check` を削除して選別コピーします。ハッシュを同定する場合は `--hash-hint 64桁` を追加します。`--cli-candidate` が存在しない場合は、その行ごと削除します。`--console` が存在しない場合はその行ごと削除します。

**収集の結果：** `~/OMS-E4-evidence-20261107/selected_evidence/` の既存CSV・2ログ・スクリプト、`E4_provenance_inventory.json`、`E4_provenance_memo.md`、`SHA256SUMS` が生成されます。CLIバイナリと秘密鍵はコピーしません。

## 4. STEP 4：実行日の証拠を探す（元記録だけ）

当日の日時・実行コマンド・当日の`MS_MAIN`実値を結び付けるためには、当時保存された `script` の実行トランスクリプト、日時入りシェルログ、プロセス記録、元の実験ランナーで保存された環境JSONなどが必要です。

```bash
find "$HOME/oms-impl-check" -maxdepth 5 -type f \
  \( -iname '*console*.log' -o -iname '*provenance*.json' \
     -o -iname '*environment*.json' -o -iname '*commands*.txt' \) -print
```

見つかった候補は**自分のPC内で中身を確認**し、該当部分だけを記録してください。`~/.bash_history` も存在すれば検索候補ですが、履歴に時刻が保存されていないことがあり、秘密情報も混在します。**履歴ファイル丸ごとの共有は禁止**です。ファイルの作成日時・更新日時は補助資料に過ぎず、当日実行日時の証明ではありません。

当日保存された証拠が見つからなければ、`E4_provenance_memo.md`の「未確認」を維持します。

## 5. STEP 5：23件の不足ソース一覧CSVを探す

指定された正本は `github-reproduction/docs/不足ソース一覧.csv` です。まずPC内で所在を確認します。

```bash
find "$HOME" -type f -name '不足ソース一覧.csv' -print 2>/dev/null
```

見つかった絶対パスを以降の `<CSVの実際のパス>` に置き換えます。今回のキットの `参考_元ZIP記載23ソース_SHA256.csv` は、歴史的配布ZIPのハッシュ一覧から作った**参照用**であり、指定CSVそのものではありません。

## 6. STEP 6：当時の `source-hashes-before.json` を確認

```bash
ls -l "$HOME/oms-impl-check/filesystem/run-001/source-hashes-before.json"
```

これが今回本人PCの新規run-001に由来する保存済みJSONです。元ZIPの古い別runのJSONで置換しないでください。

`model_signing`の23件だけを数えるには：

```bash
python3 - <<'PY'
import json
from pathlib import Path
p=Path.home()/ 'oms-impl-check/filesystem/run-001/source-hashes-before.json'
d=json.loads(p.read_text())
files=[x for x in d if '/model_signing/' in x.replace('\\','/') and x.endswith('.py')]
print('model_signing sources:',len(files))
print('all fingerprint records:',len(d))
for x in files:print('  model_signing/'+x.replace('\\','/').split('/model_signing/',1)[1])
PY
```

期待は `model_signing sources: 23`、全体 `24` です。違えば原因を確認し、無理に数を合わせません。

## 7. STEP 7：23ソースの実体があるパッケージ位置を調べる

元の `venv-release` を**インストールし直さず**使用します。場所を確認するために以下を実行します（出力はローカル調査用です）。

```bash
"$HOME/oms-impl-check/venv-release/bin/python" - <<'PY'
from importlib.util import find_spec
s=find_spec('model_signing')
print('model_signing package directory:')
print(s.submodule_search_locations[0] if s and s.submodule_search_locations else 'NOT_FOUND')
PY
```

表示が `/home/author/oms-impl-check/venv-release/lib/python3.14/site-packages/model_signing` なら、以下の `--package` をそのまま使用できます。異なる場合は実際の値に置き換えます。この確認は**現在残存する実体の場所**であって、当時の読込み先を証明するものではありません。

## 8. STEP 8：23件をコピーせず照合する

```bash
python3 -B "$HOME/oms-e4-src-tools/oms_collect_23_sources.py" \
  --hashes "$HOME/oms-impl-check/filesystem/run-001/source-hashes-before.json" \
  --package "$HOME/oms-impl-check/venv-release/lib/python3.14/site-packages/model_signing" \
  --csv "<CSVの実際のパス>"
```

正常なら `Expected files: 23 / MATCH: 23 / CSV list verified: True` と表示されます。1件でも `MISSING`、`SYMLINK_REJECTED`、`SHA256_MISMATCH` なら現物が不足・不一致です。**pip installをやり直してすり替えたり、ファイル内容を修正してハッシュを合わせたりしません。**

CSVが手元でどうしても見つからない場合は `--csv ...` 行を削除して照合できますが、表示は `CSV list verified: False` となります。これは23件のハッシュ照合と、指定CSVとの照合を区別するためです。

## 9. STEP 9：23件だけを選別収集する

前STEPが23/23一致した場合、以下の**完全なコマンド**を実行します。`<CSVの実際のパス>`はPC上の実際のCSVパスに置換してください。

```bash
python3 -B "$HOME/oms-e4-src-tools/oms_collect_23_sources.py" \
  --hashes "$HOME/oms-impl-check/filesystem/run-001/source-hashes-before.json" \
  --package "$HOME/oms-impl-check/venv-release/lib/python3.14/site-packages/model_signing" \
  --csv "<CSVの実際のパス>" \
  --collect \
  --out "$HOME/OMS-23sources-review-20261107"
```

出力先が存在すると拒否します。上書きせず、別名にしてください。出力は次の構造です。

```text
OMS-23sources-review-20261107/
  sources/model_signing/__init__.py
  sources/model_signing/_hashing/...
  sources/model_signing/_serialization/...
  sources/model_signing/_signing/...
  sources/model_signing/...
  verification.csv
  scope.json
  SHA256SUMS
```

コピー対象は23個の `.py` と監査メタデータのみです。`venv-release` の本体、サイトパッケージ全体、認証情報、秘密鍵は含めません。

## 10. STEP 10：機密・ライセンス・整合性の確認

まずそれぞれの提出準備フォルダのSHA-256を確認します。

```bash
(cd "$HOME/OMS-23sources-review-20261107" && sha256sum -c SHA256SUMS)
(cd "$HOME/OMS-E4-evidence-20261107" && sha256sum -c SHA256SUMS)
```

次に、**人間の目で**23ソースの中の秘密鍵・アクセスtoken・パスワード・個人URI・独自コード・第三者ライセンスを点検します。次の機械的な文字列探索は補助であり、機密排除の保証ではありません。

```bash
grep -RInE 'PRIVATE KEY|BEGIN .*KEY|api[_-]?key|access[_-]?token|secret|password' \
  "$HOME/OMS-23sources-review-20261107/sources" || true
```

GitHub公開ではなく、まず関係者だけへ提出するかどうかを判断してください。`source-hashes-before.json` などの元証拠は変更せず別に保管します。

## 11. STEP 11：安全確認後、別々のZIPを作成する

```bash
tar -C "$HOME" -czf "$HOME/OMS-E4-evidence-20261107.tar.gz" OMS-E4-evidence-20261107
tar -C "$HOME" -czf "$HOME/OMS-23sources-review-20261107.tar.gz" OMS-23sources-review-20261107
sha256sum "$HOME/OMS-E4-evidence-20261107.tar.gz" "$HOME/OMS-23sources-review-20261107.tar.gz"
```

この2つを要求者へ提出します。相手から指定された `github-reproduction/docs/不足ソース一覧.csv` は、**第三の添付**として、個人情報がないことを確認したうえで追加するのが望ましいです。CSV原本が見つからない場合は、欠落を申告します。

## 12. 提出時に添える技術的説明（サンプル）

> E4c/E4dについて、既存の `run_m6.sh`、`m6_results.csv`、`log_E4c.txt`、`log_E4d.txt` のSHA-256付き写しを提出する。前者は実行コマンドの構文を規定し、後者は当時保存された結果とメッセージを示す。一方、当日の`MS_MAIN`の実値・実行バイナリの当日ハッシュ・厳密な実行日時を直接結び付ける記録は、現時点で未確認である。現在の値による遡及的な補完は行っていない。メモ冒頭の64桁のハッシュ対象については、識別できた場合のみファイル種類と根拠を付記する。
>
> `source-hashes-before.json` に記録された23個の `model_signing` ソースについては、相対パスを保持して選別した実体と、保存されていた個別SHA-256との一致結果を提出する。一致はファイル内容の同一性を示すが、当日のプロセスがそれを読み込んだ直接証拠ではない。「24ハッシュ一致」と「実体照合1/24」の区別は維持し、追加照合が成立したファイルについてのみ別途「バイト列照合済み」と記録する。

---

### コマンドの安全な運用

- 元のOMS実験を**再実行しない**。既存の日時・結果・履歴を上書きしない。
- ファイルが見つからなければ「未保存／未確認」と記入する。
- 初回は必ず `--check` またはコピーしない照合から始める。
- 既存の仮想環境・Pythonバージョン・依存を変更しない。
- 出力は原則 `/home/author` に置き、Windows側の共有フォルダに原記録を直接保存しない。
