# OMS主要改訂：査読用・非公開再現パッケージ

作成日：2026-11-06。担当範囲は再現資料のみ。原稿tex・図・他担当ディレクトリは編集していない。正式公開、リポジトリ作成、push、DOI登録は行っていない。

**この資料は保存済み証拠の監査と、条件を明示した再実行のためのもの。「全結果を一コマンドで再現」するものではない。** 今回実行したのは静的確認、Python構文検査、`--help`、記録からの集計、生成器の文字列照合、dry-run、証明書の読取り検査のみ。証明器・CLI実験・ローダー実験・署名・認証は再実行していない。

## 最初に見るもの

|ファイル|役割|
|---|---|
|`claim-model-query-log-observation-limits.csv`|元13主張＋最新Direct 2行、モデル、全補題/query、ログ、実装観測、保証限界、欠落条件|
|`case-run-model-index.csv`|保存された532個の`record.json`と入力モデル・stdout/stderr・判定・時刻の対応。版取得も含むため532実験とは呼ばない|
|`implementation-case-index.csv`|CLIのE系列、初期ローダー、最終filesystem fixture、著者検証S系列と小型raw記録の対応|
|`qa/aggregate.json`|487基準runのstdout→記録→CSV照合、47群の測定再計算、33生成モデル照合|
|`qa/security-scan.json`|秘密情報スキャン、構文検査、検査限界|
|`inventory.json`、`SHA256SUMS`|最終ファイル一覧・サイズ・SHA-256。自身は循環ハッシュのため対象外|
|`provenance/copy-ledger.json`|元ファイルと収録先の両ハッシュ、byte-identicalかメール伏字版か|
|`provenance/fixture-decisions.json`|各公開鍵・試験証明書の個別判断。個人ID入りbundleは非収録|

## 構成と証拠の正本

`sources/`は由来別に保存。`OMS-Reproduction-20261104/`に基準14形式モデル、2拡張、33生成モデル、全487runのrecord/resources/stdout/stderr、依存一覧、CLI・ローダー記録を収録。`OMS-Completion-20261104/`に追加形式モデル・原記録とfilesystemのrun-001〜005の小型記録・安全なfixture（秘密鍵・symlinkを除く）。最終fixtureの正本はrun-005であり、前4回を最終成功の追加反復として数えない。

`OMS-Followup-20261104/`にP3の経緯と著者Sigstoreの伏字化済み独立検証記録。`OMS-P3-FullPrefix-20261106/`と`OMS-P3-PrefixClosure-20261106/`には成功だけでなく未完・timeout・heap不足を含む全試行の原記録を保持。数MBのstderrも切り詰めていない。引用先の`OMS-P3-Bridge-20261106/mapping/厳密証明.md`と補助式も追加収録した。

現行`claim-evidence-index.csv`および`supporting-evidence`も静的確認して収録。ただしsupporting側の図・PDF・texは対象外。原稿上の既存表現を自動更新していない。新対応CSVは今回読んだ根拠に対する案内である。

### 正しい件数・測定

- 基準runは487個、うち形式query結果を持たないCLI driverが1個。CSVは1,289クエリ行。これらを足して研究結果数にしない。
- 測定は47群×10回。初回14本、反復140回、scaling330回、拡張2回、CLI1回が487に対応する。
- `measurements.csv`のmedian、Q1、Q3、最大個別RSSを保存rawから再計算する。四分位は`statistics.quantiles(n=4, method='exclusive')`。RSSは各呼出しのGNU time `Maximum resident set size (kbytes)`。起動・証明器起動時間を含み、署名検証・モデルhash・推論時間ではない。
- 旧4.6秒/104 MBを新記録で裏付けたとはしない。時間値・試行数は原本から変更しない。
- 旧`bench.py`と旧results、Makefile、CIレシピは`historical-not-authoritative/`へ隔離した。累積`RUSAGE_CHILDREN.ru_maxrss`を用いる旧benchを今回の測定経路として使わない。

## 1. 依存不要の保存証拠QA

展開した`reproduction`を作業ディレクトリとして、Python 3.12系で以下を実行する。標準ライブラリのみ。証明器も認証も不要。

```sh
python3 -B qa.py --out /tmp/oms-review-qa/aggregate.json
python3 -B security_scan.py --out /tmp/oms-review-qa/security-scan.json
sha256sum -c SHA256SUMS
```

QAの出力は新しい場所へ書く。元の`qa/`や`sources/`を書き換えてから配布ハッシュと比較しない。モデル生成器の`gen(k,mode)`は文字列生成だけを行い、33本が保存済みgeneratedと一致することを確認する。

## 2. リロケート可能な形式実行入口

`run.py`は保存済み**1コマンド**を読み、新しい環境のツールと新しい出力先へ割り当てる。既定はdry-runであり、何も証明しない。元`run_evidence.py`などの絶対パスをそのまま実行しない。

```sh
python3 -B run.py --help
python3 -B run.py --record sources/OMS-Reproduction-20261104/runs/repeat-tm-oms_p1_inductive-r1/record.json
```

ツールを自分で導入して版確認後、必要な試行だけ明示的に再実行する例：

```sh
python3 -B run.py --record sources/OMS-P3-FullPrefix-20261106/proof/runs/09-linked-clean/record.json --tamarin /absolute/path/tamarin-prover --maude /absolute/path/maude --out /tmp/oms-new-linked --execute
```

これは**手順例であり今回の実行記録ではない**。`--out`は未作成であること。新しいstdout/stderr/record/resourcesに書き、既存記録へ追記しない。元のlimit/RTS/heuristic/bound/選択queryを保つ。TamarinはMaudeのパスを明示する。元コマンドで出力proofを要求していない場合は勝手に完成proofを補わない。

必要版は保存証拠ではProVerif 2.05、Tamarin 1.12.0、Maude 3.5.1。取得URL・アーカイブhashは`sources/OMS-Reproduction-20261104/tool-manifest.json`、実際の版出力とバイナリhashは各元記録を参照。バイナリ・venvは非同梱。記録のTamarin版表示の`with uncommitted changes`も隠さない。自分のバイナリhashを比較し差異を記録する。

新入口は元root `/home/user/workspace/`を収録`sources/`へ**実行計画内だけで**写像。原ログのcommand文字列は保存史料として変更しない。モデルが収録されていない場合はrun内`input.spthy`を候補にし、解決不能の絶対引数はエラー。CLI・認証コマンドは自動再生しない。初回全件再実行やtimeout失敗探索の無条件延長は推奨しない。

limit欄を省略したFollowup/P3は収録`p3/runner.py`の`wait(timeout=90)`を根拠に90秒、FullPrefix/PrefixClosureは各`proof/research.py`の45秒を根拠に割り当てる。元記録へ新しい欄を捏造追加しない。

## 3. ローカル実装実験

共通前提：Linux/POSIX、GNU time、OpenSSL、Python 3.12系。`model-signing==1.1.1`と`sigstore==4.0.0`、ローダー側`tokenizers==0.22.1`。詳細の依存freezeは基準`logs/*requirements.txt`とfilesystem各runの`logs/`にある。今回この依存導入・再実行はしていない。

### E系列と初期ローダー

- 基準`baseline/m6/run_m6.sh`は**空の隔離作業コピー**へコピーして使う。結果CSVをスクリプト隣へ書くため`sources/`内では起動しない。`model_signing`を1.1.1環境のPATHへ設定する。
- E4c/E4dだけは`MS_MAIN`にコミット`1cb0e75f5794120c431c528d943a6a253b05c3b6`の別環境CLIを指定。安定版の`--certificate_chain`と開発版の`--certificate-chain`等の差を混同しない。未指定時は2件skipであり完全再現ではない。
- E系列は12受理/拒否行とE5の2構造観測行。旧グループ区分を14攻撃へ言い換えない。鍵・証明書はスクリプトがローカルに再生成する。新証明書の期限は実行時から設定され、署名バイトやhashは昔と一致しない。
- 初期`loader_experiment.py`は空の隔離ディレクトリへコピーし、`MODEL_SIGNING_CLI`を1.1.1のCLIに設定してTokenizers環境で実行する設計。出力用private作業・logsを新規作成するので再利用しない。ローカル一時秘密鍵は利用者側だけに置き、配布しない。

### filesystem最終fixture

元`filesystem/runner.py`は固定root assertionとPython site-packages位置を持つため、そのまま移設可能ではない。`adapters/filesystem_runner.py`はその制約だけを環境変数と空の作業コピーへ変更した版。全置換とdiff、両hashは`provenance/adapter-transformations.json`等に記録。安全性実験アルゴリズム・ケースは変更していないが、**今回の確認は構文/--helpのみで動的互換性は未確認**。

1. adapterを新規空の作業ディレクトリへコピーする。そこが唯一の書込みrootになる。
2. `OMS_RECORDED_SOURCE`を基準収録ディレクトリ（`loader_experiment.py`がある場所）の絶対位置にする。
3. `OMS_AUDIT_ENV`を`bin/python`と`bin/model_signing`がある1.1.1環境へ、`OMS_LOADER_PYTHON`をTokenizers環境のPythonへ、`OMS_MODEL_SIGNING_SOURCE`を実際の`model_signing`packageディレクトリへ設定する。
4. audit環境のPythonで作業コピーを`-B filesystem_runner.py --run-id run-001`として起動。workerもこのコピーを使う。既存runは上書きしない。run-005の既存結果をこの新runで置換しない。

これはtokenizer単一必要ファイル、限定POSIX名前文法、whole-file SHA256、決定的scheduleの実行試作品。一般ローダー、並行攻撃schedule、mount/親dir race、任意shards、クラッシュ耐久性の証明ではない。生成された秘密鍵のある作業ディレクトリをそのままアーカイブしない。

## 4. 機密のため不足するSigstore fixtureと手動認証

著者bundle、個人ID入りcertificate、expected-policy、原認証アーカイブ、メール認証データ、token、HOME/XDG/cacheは**非収録**。upstreamのメール入り公開bundleも今回は保守的に除外した。暗号署名対象bundleを伏字化して「有効な原fixture」と偽っていない。

- `author-validation/runs/`とsummary等は個人メール伏字版の検証記録として保持。フィールドの時刻・rc・測定値は変更していない。S1の受理、S2のID拒否、S3のissuer拒否、S4のdigest拒否、S5の構造parse拒否、S6のMerkle包含証明改変拒否を区別する。
- この配布物だけからS1〜S6を暗号的に再検証することはできない。権利者が同意したbundle、対応モデル、実際のexpected identity/issuer、trust素材の別管理が必要。
- **既存の許可済みbundleをverifyするだけなら新しいOIDCログインは不要**。ただしtrust取得の通信・現在のサービス条件は別途必要になり得る。完全offline成功を今回確認したとはしない。
- **新たな署名セッションを再現する場合だけ**、著者/許可したCIのOIDC操作と認証が必要。パスワード/tokenをチャットや配布物に入れない。収録した旧author kitは参照用で、自動実行入口ではない。
- 元summaryの「追加測定不要」は当時の私有fixtureを使った検証評価であり、今回の制限付き配布物がfixture完備である意味ではない。trust-root警告の原因も未確定のまま。

## 5. 最新Direct 21補題と過去資料の分離

最終状態：**独立静的監査・bound意味監査とも完了、各監査範囲内でblockingなし。本人環境での再現と独立prover再実行は未実施。** 「監査中／監査待ち」とする旧説明は現在の状態ではない。

追加の`direct-proof/`には`OMS-P3-Direct-20261106`の安全なテキスト資料を収録した。final-cleanを含む候補モデル、successの全入力と全proof、7試行のinput/proof/stdout/stderr/traces/command/record、evidence、report/status、元scriptsを保持。`binaries/`とcacheは除外し、版出力・バイナリhashメタデータのみを収録する。元scriptsは固定パスを持つ参照資料であり、そのまま起動しない。

最新記録はfresh/linkedとsuccのfinal-clean各21/21（20 all-traces＋1 exists-trace）のALL選択成功。G=`prefix_all_earlier`、O=`prefix_order_exact`も含む。7runのstdoutとrecord、input/proofのhash、完成proofの未閉鎖マーカー不在を静的照合した。これは旧17補題や発行側限定6補題の成功とは別の成果である。**独立静的監査は完了し、監査範囲内のblocking issueは検出なし。本人環境の再現・独立prover再実行は未実施**。監査原文は`direct-proof/audit/direct-proof-independent-audit.md`、説明追補は`direct-proof/AUDIT-ADDENDUM.md`に収録。静的統合を新しい証明実行とは数えない。

```sh
python3 -B direct_runner.py --help
python3 -B direct_runner.py
# 必要環境を準備した後だけ、空の新規出力へ両モデルを逐次実行：
python3 -B direct_runner.py --tamarin /absolute/path/tamarin-prover --maude /absolute/path/maude --out /tmp/oms-direct-new --execute
```

新runnerはproof本文のないfinal-clean入力のSHA-256をコード内固定値と`direct-proof/input-pins.json`の両方で検査し、全21補題へ`--prove`を指定する。既存proofを入力にしない。`--heuristic=s --bound=24 +RTS -N1 -M600m -RTS`と59秒監督を保持。新結果は元記録と分離し、全21のverified、proof存在、未閉鎖マーカー不在を検査する。今回の確認は構文・help・dry-run・移設のみであり、証明器を起動していない。

`--bound=24`は記録された証明探索深さの設定であり、24更新・24遷移・24sessionまでのtrace制限ではない。独立静的監査は保存helpの`Bound the depth of the proofs`、最終全称proofと追加trace制約不在を確認した。同一hash実体由来のhelp取得、公式クリーンソースbuild・健全性の独立監査を認定したものではない。heap 600mは総RSSでなく、Directの原記録にRSSピークはない。

版と依存JSONの読み方：Git revisionの根拠は**最終06/07のproof末尾の生成情報**であり、単独`evidence/tamarin-version.txt`ではない。単独版ログはPATH上のMaude不在で失敗している一方、最終runは明示`--with-maude`で正常。元`report.md`の「版出力が示す」はこの追補で読み替え、原文は改変しない。`dependencies.json`のsources2件の`induction_hypothesis: null`は明示`use_induction`属性のみを見るparse由来で、実際のproofはinduction。nullを「帰納なし」とせず、この一覧を最小動的DAGとして図示しない。Gは帰納、OはG等を使うsimplifyである。

ツール来歴の補足：親の静的確認では、保存`tools/tamarin.tar.gz`のSHA-256 `201be06f469e47cff554df6ca93db8366fc2c69d70c61fcbd1370a1074b469c6`が保存download manifestと一致し、そのtar内`tamarin-prover`とlive実体のSHA-256 `9d3fcbaa65aeea244cff5b8074338d129427161cc8b02e5aee72d30ee072acc9`も完全一致した。dirty表示は配布アーカイブ内のバイナリにも元から含まれるため、sandbox独自改造の証拠として扱わない。一方、ソースがcleanであること・ソース差分・build再現性を認定したものではない。親JSONを`provenance/tool-provenance-addendum.json`へバイト同一で収録し、コピーhashを`qa/audit-addendum-check.json`に記録。バイナリ／tar自体は非配布、再実験なし。

図の入力：親担当`plot_analysis_cost.py`は`reproduction/sources/OMS-Reproduction-20261104/measurements.csv`を優先参照することを静的確認した。図・原稿・そのスクリプトは変更・実行していない。論文本体7.4の編集は親担当の範囲であり、このパッケージの実行保証とは別。

主張CSVの`P3-GO-HISTORICAL`は過去の未完を保持し、`P3-GO-LATEST21-LINKED`/`SUCC`を別行にした。元のclaim indexとsupporting資料は時点付きの史料として未変更。古いreport/status内の未完表現を現在の最新状態と混同しない。

## 6. 過去の証明資料と保証境界

linked/succの旧17補題はFullPrefixの成功2実行の記録に対応し、当時の全被覆/厳密順序の未完試行と分ける。PrefixClosureの8試行は発行側6補題の成功2件、未完・heap不足等を含む歴史的探索記録。外部数学定理も保持するが、最新Directの機械閉鎖の代用にはしない。クラッシュ実験は設計のみ。任意長listの定理を任意filesystem、TOCTOU、全実装へ拡大しない。`exists-trace verified`とPVの正常系`not event false`は安全性違反と区別する。非ゼロ終了やtimeoutを安全な拒否と扱わない。

## 7. 配布・監査

秘密鍵、認証token、個人メール認証素材、venv、バイナリ、private作業dir、購入PDFは非同梱。ローカル資料5ファイル（公開鍵2＋公開試験証明書3）とfilesystem公開鍵5ファイルを個別検査して収録。証明書の現在の期限や実在IDを信頼根拠に使わない。

元記録の絶対パスや`private.pem`という**ファイル名**がログに残ることはあるが、鍵バイトは含めない。伏字化コピーは`copy-ledger.json`に両hashと理由を記録。スキャンは既知パターン、magic、base64内のメール等の検査であり、あらゆる秘匿形式の不存在や再配布権を証明しない。

このZIPは依頼者向け非公開納品。査読者に渡す際はジャーナルの非公開補助資料経路を利用し、著者ID入りfixtureは同意・匿名性・利用許諾を別途確認する。DOIや公開URLは未取得であり、到達可能な外部公開資料ができたと偽らない。第三者資料の権利・ライセンスは元表示を保持し、全体へ新しい一括ライセンスを付していない。
