# OMS 新添付・読取り専用監査報告（2026-11-07）

## 結論
**22 runs・19入力モデルの保存証拠は旧公開基準と整合し、順序付き195判定行は全件一致。ただし「195件の証明成功」ではない。Eの新規実行、B1のクリーンOS独立性、署名真正性の第三者認定は未実証。**

対象原本・旧公開基準・旧inputsを読取り、添付コードは一切実行せず、独自Pythonでハッシュ・JSON/CSV・テキストを照合した。ネットワーク・prover・model_signing/OpenSSL等の実験CLIは未使用。秘密鍵・bundleを再配布せず、報告には必要な公開的ハッシュ、ファイル名、補題名と行番号のみ収録する。
- 新原本: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107`
- 比較権威: `[review-workspace]/OMS-AuthorRevision-20261107/github-reproduction`（特に `sources/` と `case-run-model-index.csv`）
- 旧受領証拠の比較: `[review-workspace]/OMS-AuthorRevision-20261107/inputs/`。新添付と旧受領証拠の同一性は「新規実行」を意味しない。
- 集計単位: run＝選定CSVの1レコード、モデル＝異なる版固定入力パス、判定行＝各run stdoutのサマリ行。モデル内の異なる補題だけの数ではない。

## 1. SHA256SUMS 全件
| 対象 | 記載件数 | 一致 | 不一致 | 記載先欠落 | 未記載（自身除外） |
|---|---:|---:|---:|---:|---|
| `SHA256SUMS` | 203 | 203 | 0 | 0 | なし |
| `旧公開/SHA256SUMS` | 5329 | 5329 | 0 | 0 | inventory.json |
| `旧公開/archive-evidence/embedded-manifests/sources/OMS-Completion-20261104/formal/SHA256SUMS` | 107 | 0 | 0 | 107 | なし |
| `旧公開/archive-evidence/pre-author-replay-20261106/SHA256SUMS` | 3300 | 0 | 0 | 3300 | inventory.json |
| `旧公開/archive-evidence/private-handoff-root/SHA256SUMS` | 3273 | 2 | 0 | 3271 | inventory.json |
新添付は204ファイル＝封印対象203＋SHA256SUMS自身。重複パス・不正形式・範囲外参照・未記載ファイルは0。旧公開rootは5331ファイルで5329対象が一致、SHA256SUMS自身とinventory.jsonは対象外。
旧archive内の3マニフェストも全行を解析・照合したが、置き場所を基準にした参照は移設済み旧資料なので欠落する。これを現行封印失敗としない。根拠: `[review-workspace]/OMS-AuthorRevision-20261107/github-reproduction/archive-evidence/README.md` L1–11。明示的に元の相対rootへ読み替えた参考比較は次のとおり（JSONに全件収録）。
- `archive-evidence/embedded-manifests/sources/OMS-Completion-20261104/formal/SHA256SUMS` → `[review-workspace]/OMS-AuthorRevision-20261107/github-reproduction/sources/OMS-Completion-20261104/formal`: {'match': 107}。
- `archive-evidence/pre-author-replay-20261106/SHA256SUMS` → `[review-workspace]/OMS-AuthorRevision-20261107/github-reproduction`: {'match': 3295, 'mismatch': 5}。
- `archive-evidence/private-handoff-root/SHA256SUMS` → `[review-workspace]/OMS-AuthorRevision-20261107/github-reproduction`: {'mismatch': 2, 'match': 3248, 'missing': 23}。
ハッシュ一致は現在受領したバイト列の整合性であり、歴史的な作成時刻や真正性・署名有効性の認証ではない。

## 2. 22 runs／19モデル／195判定
旧公開indexから独自に再選定した22行は、新selected_22_cases.csvと全列・順序が一致。旧拡張45件のうち、historical timeout 15、exit 251が4、version-only 2、preflight 2を除外した22件である。**選定済22件のtimeout=0という結果を全45件へ拡張してはならない。**
| 検査 | 確定値 |
|---|---:|
| run数 | 22 |
| 異なる入力モデル | 19 |
| 旧・新判定行 | 195 / 195 |
| 順序一致run | 22 / 22 |
| 入力hash一致run | 22 / 22 |
| 真正入力引数数=1・固定元パス対応 | 22 / 22 |
| argv=command・time wrapper対応 | 22 / 22 |
| パス置換後の旧command引数対応 | 22 / 22 |
| record exit 0 / timeout false | 22 / 22 |
| resources.txt Exit status 0 | 22 / 22 |
| 新stdout/stderrのwarning/parse error検出 | 0 |
| proof.spthy | 20 / 20 |
| 要求されたtraces.json | 16 / 16 |
19モデルそれぞれについて、新入力実体・旧sources実体・models-used-index記載値・record.model_sha256の4者を照合した。全一致。独自照合JSONのformal.modelsに19個の完全SHA-256、formal.runsに記録と元/新stdoutの行番号を保存。
recordには文字通りのinputshaキーはない。入力ハッシュ欄は`model_sha256`であり、tool_sha256と取り違えない。実行コマンドのバイナリ/入力/出力パスだけを明示的に写像し、--prove対象、heuristic、bound、RTS等の引数順を保持して照合した。保存tool_sha256はTamarin20件・PV2件ともv2固定値と一致するが、バイナリ現物は本環境に0件で独立再ハッシュ不能。
保存recordの`mode=execute`、開始UTC、resourcesと成果物は実行の自己記録として整合する。`recorded_result_not_reestablished=true`はrunnerが実行後も更新しない固定フィールドであり（`[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/01_extension22/run.py` L59–88）、新規実行の独立証明にも「実行していない」断定にも使わない。

### 判定内訳
| 判定カテゴリ | 行数 | 解釈 |
|---|---:|---|
| verified | 140 | Tamarinの保存判定。全モデル・実装の包括保証ではない |
| falsified | 4 | 反例。成功証明へ変換しない |
| analysis incomplete | 42 | 未完。exit 0でも証明済みではない |
| true | 5 | PV queryの真 |
| false | 4 | PV queryの偽。Tamarin falsifiedとは別集計 |
合計195行。比較は `(lemma/query, quantifier, verdict category)` のrun内順序一致。探索手順数や時間は比較基準から除外し、raw_verdictもJSONに残した。stdout全文のバイト一致はPVの2件のみ、残り20件は差があるが上記判定列は一致。

### run別確定値
| run | 行数 | verified | falsified | incomplete | PV true/false | 順序一致 |
|---|---:|---:|---:|---:|---|---|
| linked-target-honest_three | 6 | 1 | 0 | 5 | 0/0 | 一致 |
| linked-target-issued_unique | 6 | 1 | 0 | 5 | 0/0 | 一致 |
| p1_manifest_two | 6 | 0 | 0 | 0 | 3/3 | 一致 |
| p1_unique_names | 3 | 0 | 0 | 0 | 2/1 | 一致 |
| p3-target-honest_three | 5 | 1 | 0 | 4 | 0/0 | 一致 |
| p3-target-state_origin | 5 | 1 | 0 | 4 | 0/0 | 一致 |
| p3_chain_no_highwater | 3 | 2 | 1 | 0 | 0/0 | 一致 |
| toctou_reopen | 3 | 2 | 1 | 0 | 0/0 | 一致 |
| toctou_snapshot | 3 | 3 | 0 | 0 | 0/0 | 一致 |
| 02-source-only | 9 | 1 | 0 | 8 | 0/0 | 一致 |
| 05-linked-auth | 10 | 5 | 0 | 5 | 0/0 | 一致 |
| 08-policy-disabled | 3 | 1 | 2 | 0 | 0/0 | 一致 |
| 02-linked-issuer | 5 | 5 | 0 | 0 | 0/0 | 一致 |
| 04-succ-issuer | 5 | 5 | 0 | 0 | 0/0 | 一致 |
| 05-linked-fo | 19 | 17 | 0 | 2 | 0/0 | 一致 |
| 06-succ-fo | 19 | 17 | 0 | 2 | 0/0 | 一致 |
| 08-linked-induction-I | 19 | 16 | 0 | 3 | 0/0 | 一致 |
| 09-linked-clean | 17 | 17 | 0 | 0 | 0/0 | 一致 |
| 10-succ-clean | 17 | 17 | 0 | 0 | 0/0 | 一致 |
| 01-linked-issuer-last | 6 | 6 | 0 | 0 | 0/0 | 一致 |
| 04-linked-full-adj | 20 | 16 | 0 | 4 | 0/0 | 一致 |
| 05-succ-issuer-last | 6 | 6 | 0 | 0 | 0/0 | 一致 |

### 未完・sorry・admit
新19入力モデル、22 runのstdout/stderr、20 proof.spthyを単語境界で走査。入力モデル自体のsorry/admit/admittedは0。出力proof内では**sorry 214箇所、10ファイル、未完補題42個**。admit/admittedは0。20 proofすべてで補題集合がstdout集合と一致し、sorryを含む補題集合がそのrunのanalysis incomplete集合と一致した。214は分岐上の未解決箇所数で、未完判定42行と単位が異なる。生成proofの存在だけで閉じた証明とみなさない。
| proof.spthy のrun | sorry箇所 | 最初の該当行 |
|---|---:|---|
| 02-source-only | 8 | `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/01_extension22/runs/02-source-only/proof.spthy` L139 |
| 04-linked-full-adj | 91 | `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/01_extension22/runs/04-linked-full-adj/proof.spthy` L685 |
| 05-linked-auth | 5 | `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/01_extension22/runs/05-linked-auth/proof.spthy` L306 |
| 05-linked-fo | 2 | `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/01_extension22/runs/05-linked-fo/proof.spthy` L705 |
| 06-succ-fo | 2 | `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/01_extension22/runs/06-succ-fo/proof.spthy` L697 |
| 08-linked-induction-I | 88 | `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/01_extension22/runs/08-linked-induction-I/proof.spthy` L678 |
| linked-target-honest_three | 5 | `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/01_extension22/runs/linked-target-honest_three/proof.spthy` L87 |
| linked-target-issued_unique | 5 | `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/01_extension22/runs/linked-target-issued_unique/proof.spthy` L102 |
| p3-target-honest_three | 4 | `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/01_extension22/runs/p3-target-honest_three/proof.spthy` L172 |
| p3-target-state_origin | 4 | `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/01_extension22/runs/p3-target-state_origin/proof.spthy` L99 |
全214行のパス・行番号、bound hit有無、補題別対応はJSONに保存。正当な探索打切りや未選択補題のsorryを、不正な前提導入と一律断定しない。未完を保った履歴一致と限定する。

## 3. v1/v2の誤認原因、191/195の根拠
- v1: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/02_audits/scripts/OMS_B35_corrected_195_audit.py` L98–100。argv全体から末尾`.spthy/.pv`だけで抽出するので、真の入力と`--output=.../proof.spthy`の2項目を拾い、len!=1でmodel_file_missingにする。実際の入力欠落を確認したものではない。Tamarin20件が該当し、PV2件にはこの出力引数がない。保存v1報告の失敗20件・成功2件と一致。
- v2: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/02_audits/scripts/OMS_B35_corrected_195_audit_v2.py` L100–116。argv[1:]から`-`開始オプションを除き、相対入力はfreshdir基準でresolve、固定repo源・record hashを検査する。添付状態では絶対パスが移設済みなので、今回は実行せず、明示写像したモデルコピーと旧sourcesを再ハッシュした。
- cwd: helperのrun.py起動cwdはrepo（`[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/02_audits/scripts/OMS_B35_formal_replay.py` L84–94）、実proverはrun出力dir（`[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/01_extension22/run.py` L74–78）。v1/v2監査プロセス自身の過去cwdは未記録で、再構成コマンドは履歴そのものではない（`[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/02_audits/audit_execution_context.md` L7–26）。誤認は引数数2の時点で成立するためcwdが原因との推測は不要。
- 191の原因: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/02_audits/scripts/OMS_B35_formal_replay.py` L17–23 のTAM_REは`falsified`直後に任意の空白＋丸括弧しか許さず、実出力の`falsified - found trace (...)`を落とす。そのパターンをデータ照合用に独自再現すると191行、反例4行を含めると195行。添付scriptを実行したわけではない。
- 195への修正: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/02_audits/scripts/OMS_B35_corrected_195_audit.py` L23–41 およびv2 L25–47は残り全文を受け、startswithで反例カテゴリを保持する。v1のmodel_path誤認と、旧helperの4反例抽出漏れは**別々の不具合**である。
| 旧helperが落とす反例 | quantifier | 元新stdout引用 |
|---|---|---|
| p3_chain_no_highwater / no_revisit | all-traces | 新 `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/01_extension22/runs/p3_chain_no_highwater/stdout.log` L12; 旧 `[review-workspace]/OMS-AuthorRevision-20261107/github-reproduction/sources/OMS-Completion-20261104/formal/runs/p3_chain_no_highwater/stdout.log` L12 |
| toctou_reopen / checked_equals_consumed | all-traces | 新 `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/01_extension22/runs/toctou_reopen/stdout.log` L11; 旧 `[review-workspace]/OMS-AuthorRevision-20261107/github-reproduction/sources/OMS-Completion-20261104/formal/runs/toctou_reopen/stdout.log` L11 |
| 08-policy-disabled / no_reinstall | all-traces | 新 `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/01_extension22/runs/08-policy-disabled/stdout.log` L11; 旧 `[review-workspace]/OMS-AuthorRevision-20261107/github-reproduction/sources/OMS-Followup-20261104/p3/runs/08-policy-disabled/stdout.log` L11 |
| 08-policy-disabled / no_revisit | all-traces | 新 `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/01_extension22/runs/08-policy-disabled/stdout.log` L12; 旧 `[review-workspace]/OMS-AuthorRevision-20261107/github-reproduction/sources/OMS-Followup-20261104/p3/runs/08-policy-disabled/stdout.log` L12 |
保存v2のall_pass=trueは元提供環境での監査器報告であり、本監査の判定は「上記の受領証拠整合性の独立一致」。実行環境現物・工具署名までの再認定には拡大しない。

## 4. E（m6）原CSV・runner・ログ：新規実行と言えるか
**新規実行とは確定できない。** 14 CSV行（E1–E4の12検証＋E5のbundle別2観測）、expected/observed全14一致。E5ラベルが2回あるためユニークidは13。
- run_m6.shは旧baseline/m6版とバイト一致。SHA-256: `f011fb8cb973640e7dafc9daf41da85daa5a49584a3242ffdc24882d79fa28e7`。
- m6_results.csvは旧baseline/m6直下とrecorded-20261102版の両方とバイト一致。SHA-256: `f55e0294d7273d8641360686e57ef3c4539b5927d64cbe1e30e58438b82b13e7`。
- E1–E4の**12/12ログが旧recorded-20261102/logsと完全一致**。全12のaccept/rejectマーカーはCSVと一致、インフラ例外パターンなし。ログはいずれも短く、同一メッセージになり得るため、これだけで不正や流用とは断定しない。
- コンソールL1–14が12検証とE5二行を対応させ、L15に実行rootを記す。ただし実行ごとのUTC・実argv/環境・CLIバイナリ実体のhashを結ぶ記録ではない。E5独立log不在はrunner L121–128の設計どおりで、欠落エラーにしない。元bundleが非添付なのでE5の数値を再計算できない。
- Eメモは部分記入。L3–10に日付・OS・version・SHAらしき64桁、L13–16にbinaryパス・commitがあるがL19には「sha256sumで取得した64桁の値」のプレースホルダが残る。L35で当日のMS_MAIN値未保存・未確認を明記。記入済みSHAだけから当日使用バイナリの同一性を認定しない。
引用: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/03_E1_E5/E_run_provenance_NEEDS_USER_INPUT.md` L3–38; `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/03_E1_E5/m6-console.log` L1–15; `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/03_E1_E5/run_m6.sh` L103–129。新旧14ファイルのhash対応はJSONのE.comparisonsに全件保存。

## 5. loader JSON・旧との差・logs correspondence
要求SHA-256 `210d88a1aebbd20deae93682d40a8e07fb532b7d752922867c5866e435806bab` に完全一致。旧JSONは `790bdd2cbeb625b9008aca433759aa0c40b23acbc09ab3bc2099243621924cbc` で異なる。スクリプト本体は旧版と完全一致。
JSON差分は37 leafパスで、Python文字列1件とcommand中の絶対パス36件のみ。ラベル、順序、exit、tokenizers version、ids、対象バイトhash、guard outcomeは不変。環境/パス差の記録であり、新しい安全性効果の証明ではない。差分の値を無差別転記せず、JSONに差分パスを記録。
15 records＝10 subprocess commands＋3 load observations＋2 guards。コマンド10件にstdout/stderrの20ファイルが全対応。verifyは5件で、exit 1が2件（unlisted-strict、listed-modified）、exit 0が3件（unlisted-permissive、excluded-default、listed-baseline）。subprocess全体ではexit0は8件。2つのexit1は期待された拒否であり異常終了への読み替えはしない。
| label | 保存exit | stdout/stderr | verifyマーカー |
|---|---:|---|---|
| keygen | 0 | 2/2対応 | 検証判定なし |
| public | 0 | 2/2対応 | 検証判定なし |
| unlisted-sign | 0 | 2/2対応 | 検証判定なし |
| unlisted-strict | 1 | 2/2対応 | 失敗（想定拒否） |
| unlisted-permissive | 0 | 2/2対応 | 成功 |
| excluded-sign | 0 | 2/2対応 | 検証判定なし |
| excluded-default | 0 | 2/2対応 | 成功 |
| listed-sign | 0 | 2/2対応 | 検証判定なし |
| listed-baseline | 0 | 2/2対応 | 成功 |
| listed-modified | 1 | 2/2対応 | 失敗（想定拒否） |
旧ログとのバイト一致は19/20。相違するpublic.stderr.logは新0 bytes、旧は「read EC key / writing EC key」の2行。ログメッセージからexitを独立証明はできない。keygen/signの空ログにはその限界がある。
コンソールL1–3には語彙index穴の警告が3行あるため「警告なし」としない。L4以降のJSONはloader-results.jsonと構造一致。3ロードidsは[2], [2], [1]、guard2件はblocked-before-load。これらは同一プロセス内のAPI観測としてJSON記録のみで、独立CLIログがないことはscript L38–45と整合する。
引用: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/04_loader/loader-results.json` L33–88、`[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/04_loader/loader-results.json` L91–189、`[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/04_loader/loader_experiment.py` L15–45。公開鍵・私有鍵・署名bundle・tokenizer実体は本添付で暗号再検証していない。安定ファイル・whole-file・Tokenizers限定で、推論・custom code・shards・symlink・TOCTOUの保証ではない。

## 6. filesystem before/after とsource照合可能範囲
source-hashes-before.jsonとafter.jsonは**24/24項目、オブジェクトもバイト列も一致**。比較JSONのequal=true/entry_count=24と一致する。24件は23個のmodel_signing .py＋1個の旧loader_experiment.py。
ただし23個のmodel_signing本体は新添付・旧公開sourcesにないため再ハッシュ不能。照合可能な1件（loader_experiment.py）は新04_loader本体と旧sources本体の双方に一致。したがって「24ソースの実体が監査済み」ではなく「24 fingerprintの前後一致、実体照合1/24」と書く。
results.jsonはcompleted、10 cases、parser guards 11、records 64。64の内訳はsubprocess21（全exit0）、API returned12、API expected exception26、authenticated-manifest5。API例外のprocess_exit_code=nullを非ゼロCLI失敗と混同しない。
4変異ケース（overwrite/atomic-replace/symlink-target-content/symlink-retarget）についてJSON内を再計算し、path loader=[2]、before=after=B、早期snapshot=[1]かつconsumed_sha=A、late bind拒否、path再verify拒否、3イベント時刻順を確認した。安定制御とshards/negative controlの記録は製品一般保証ではない。shards auto-config TypeErrorは正常なintegrity拒否でなく実装エラーとして残す。
新runnerは旧公開adapters/filesystem_runner.pyと同一。新results.jsonは旧受領inputs/results/results.json.txtと完全同一で、旧公開sourcesのrun-005結果とは異なる。今回の添付に追加されたからといって新しい実行・独立な再現の件数に加えない。
対象23 .pyの実体、実行environment・外出しlogs・fixture/bundleはこの05_filesystemフォルダには揃っていない。results内にstdout/stderr等の埋込み記録はあるが、外部ログのバイト同一性や署名を再検証したわけではない。
引用: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/05_filesystem/source-hashes-before.json` L2–25; `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/05_filesystem/source-hashes-after.json` L2–25; `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/05_filesystem/results.json` L19–83; `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/05_filesystem/results.json` L343–358; `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/05_filesystem/results.json` L1436–1449; `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/05_filesystem/filesystem_runner.py` L242–250。未実施は並行敵対スケジュール、全OS/loader/FS、directory/mount race、hardlink/network FS/keyless、資源枯渇等で、コードL499–502にも限定がある。

## 7. B1 / E NEEDS_USER_INPUT メモ
- **B1: 記入済み**。登録名、OS、導入日、導入方法、移行範囲、署名・記入日がL20–45にある。ファイル名NEEDS_USER_INPUTだけで空欄と判定しない。新規OS独立性は作業者申告で、L27は未使用環境証拠「特になし」。環境取得UTCはOS導入日ではない（L16）。
- **E: 部分記入**。L19のSHAプレースホルダとL35のMS_MAIN当日値未保存が残る。commit/SHA申告、バージョンの同時記録、当日の環境変数を別々に扱う。
引用: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/06_B1_cold_environment/B1_cold_reproduction_memo_NEEDS_USER_INPUT.md` L16–45; `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/03_E1_E5/E_run_provenance_NEEDS_USER_INPUT.md` L3–38。

## 8. 足りないもの／主張の上限
- これは提供バイト列・保存記録の独立整合性照合であり、新規prover実行・実装CLI実験・暗号署名の再検証ではない。第三者crypto認定ではない。
- recordにある絶対パスの過去時点の実在・プロセスの真正・バイナリの現物ハッシュは本添付だけでは立証不能。保存tool_sha256は既定値との文字列一致に限定。Maudeの新規現物ハッシュは未検証。
- 195一致はlemma/query名・quantifier・verdictカテゴリの順序一致。時間・探索手順数・全stdoutバイト列一致・モデルと実装の精緻化証明を意味しない。
- 反例4、未完42、PV false4を証明成功として数えない。sorry214は未完42とは異なる集計単位。
- B1新規OS導入・コールド独立性およびE新規実行は申告を超えて独立実証できない。
- filesystem before/afterは24登録パスだけを対象とする自己記録。同時改変が戻された可能性、未登録ファイル、環境全体・外部副作用を排除しない。
- 秘密鍵・署名bundle・元モデル/作業領域が非添付のため実暗号検証、E5 bundleのtlogEntries再集計、loaderの実消費バイトの再確認は実施不能。秘密原本の提供は求めない。
- 必要な追加証拠は、秘密を含まない同時取得のrun ID/UTC/実argv/環境版/実CLI hashと結果の対応、B1の当時の新規distro導入記録、23対象sourceの配布可能な版固定本体または検証可能な公開配布物との対応。過去のMS_MAINが未保存なら「不明」のままにし、現在の値で補わない。
- 秘密鍵や私有bundleをこの報告のために公開しない。必要なら所有者環境での認可済み検証と、非秘密の結果・対象hashだけを提出する。
- 文中引用に使える表現: 「保存された22実行・19入力モデルを旧公開基準と照合し、全195判定行の順序とカテゴリが一致した。うち反例4、未完42を含み、これらを証明成功としない。新たな検証器実行や第三者暗号認証ではない。」

## 9. 引用すべきファイル・行番号一覧
- 対象選定: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/01_extension22/selected_22_cases.csv` L1–23
- 19入力モデルの封印ハッシュ: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/SHA256SUMS` L1–19
- モデル対応と記録参照: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/01_extension22/models-used-index.json` L1–134
- v1誤認コード: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/02_audits/scripts/OMS_B35_corrected_195_audit.py` L93–100
- v2除外修正・cwd基準・ハッシュ照合: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/02_audits/scripts/OMS_B35_corrected_195_audit_v2.py` L89–129
- 191行に落ちる旧正規表現: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/02_audits/scripts/OMS_B35_formal_replay.py` L17–23
- 195行用の反例保持: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/02_audits/scripts/OMS_B35_corrected_195_audit.py` L23–41
- v1の20誤検知対応: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/02_audits/v1_false_positive_model_paths.csv` L1–21
- v2保存報告の総数: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/02_audits/v2/B35_audit_v2.json` L1–16
- cwd記録欠落と再構成コマンド: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/02_audits/audit_execution_context.md` L7–30
- 実proverのcwdと不変のrecordフラグ: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/01_extension22/run.py` L59–88
- E新規実行申告・残る未記入と環境値不明: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/03_E1_E5/E_run_provenance_NEEDS_USER_INPUT.md` L3–38
- Eコンソール・E5二行: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/03_E1_E5/m6-console.log` L1–15
- E元CSV: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/03_E1_E5/m6_results.csv` L1–15
- E元runnerのログ判定: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/03_E1_E5/run_m6.sh` L15–30
- E4c/dとE5実装: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/03_E1_E5/run_m6.sh` L103–129
- loader観測値: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/04_loader/loader-results.json` L1–190
- loaderログ出力・exit記録: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/04_loader/loader_experiment.py` L15–20
- loader安定ファイル限定・guard: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/04_loader/loader_experiment.py` L32–45
- loader語彙警告: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/04_loader/loader-console.log` L1–3
- filesystem fingerprint対象: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/05_filesystem/source-hashes-before.json` L1–26
- filesystem fingerprint後: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/05_filesystem/source-hashes-after.json` L1–26
- filesystem予測と観測例: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/05_filesystem/results.json` L19–83
- filesystem件数・未実施範囲: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/05_filesystem/results.json` L1436–1449
- filesystem fingerprint生成対象: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/05_filesystem/filesystem_runner.py` L242–250
- filesystem記録と限定: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/05_filesystem/filesystem_runner.py` L492–505
- B1作業者記入: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/06_B1_cold_environment/B1_cold_reproduction_memo_NEEDS_USER_INPUT.md` L16–45
- 旧archiveマニフェストの非権威性: `[review-workspace]/OMS-AuthorRevision-20261107/github-reproduction/archive-evidence/README.md` L1–11
- 収集のみ・実行なし: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/COLLECTION_STATUS.json` L2–8
- 既存スキャンの限定: `[review-workspace]/OMS-SupplementRevision-20261107/received/OMS-evidence-review-20261107/CONTENT_SCAN.json` L1–5
各runの全195行について旧・新の対応行番号は機械可読JSONのformal.runs[].old_verdicts/new_verdictsに、反例4行はhelper_v0_omittedに保存。


## 原本保全
受領ファイルは変更せず保持。全203封印対象一致。詳細JSONは読みやすさのため過去アーカイブの全行一覧と内部作業領域の保全記録を除いた抜粋であり、形式・実装・来歴の個別照合は保持しています。
