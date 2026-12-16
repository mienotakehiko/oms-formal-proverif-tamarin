# Sigstore実サービス検証の手順

## ご本人の操作が必要な理由

署名時に、ご本人または許可されたCIのOIDC認証が必要です。こちらからご本人になりすましてログインすることはできません。**準備・スクリプト・結果の再検証は助手側、ブラウザーでのログインと実行許可は著者側**という分担です。巨大なモデルのダウンロードや推論は不要です。

## 最初の注意：公開される情報

本番サービスへの署名は、証明書内のID（メールアドレス等）と署名情報が公開ログに残る操作です。テスト用のステージングでも機密情報を使用しないでください。職場のIDを使う場合は所属組織の許可を確認してください。公開してよいアカウントだけを使います。署名操作は取り消せるローカル試験と同一ではありません。

公式説明：
- https://docs.sigstore.dev/about/overview/
- https://blog.sigstore.dev/privacy-in-sigstore-57cac15af0d0/
- 対象版の使い方：https://github.com/sigstore/model-transparency/tree/v1.1.1

**パスワード、OIDCトークン、ログインURL、認証コード、秘密鍵はチャットへ送らないでください。** 署名中の画面録画・端末出力の丸ごと転送も不要です。添付スクリプトは認証対話をログ保存しません。

## ステップ1　環境を作る

このフォルダーを展開し、`sigstore_author_run.py`のある場所で端末を開きます。Python 3.11または3.12の利用を想定しています。以下は利用OSに合う方だけ実行します。既存研究環境へ上書きインストールしません。

### Windows（PowerShell、Python 3.12がある場合）

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install "model-signing==1.1.1" "sigstore==4.0.0"
.\.venv\Scripts\python.exe sigstore_author_run.py prepare
```

### macOS／Linux（Python 3.12がある場合）

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install "model-signing==1.1.1" "sigstore==4.0.0"
.venv/bin/python sigstore_author_run.py prepare
```

Python 3.12が見つからない場合は、この段階で止めてOSとPython版だけを知らせてください。失敗を避けるために既存環境を削除する必要はありません。

prepareは小さな無害ファイル、依存版一覧、CLIヘルプ、SHA-256を保存します。署名・公開はまだ行いません。同名フォルダーがある場合は上書きせず停止します。model-signingとSigstoreライブラリーは助手側の版に固定し、推移依存は実際に解決された版を記録します。依存全体が既存環境と同一であることまでは仮定しません。

## ステップ2　署名し、ブラウザーで認証する

公開ログへの記録を理解し、許可できる場合だけ実行します。

Windows：
```powershell
.\.venv\Scripts\python.exe sigstore_author_run.py sign --consent-public-log
```

macOS／Linux：
```bash
.venv/bin/python sigstore_author_run.py sign --consent-public-log
```

ブラウザーが開いたら利用可能なIDプロバイダーを選び、ご本人がログインしてください。Google／GitHub／Microsoftのプロバイダーが対象版公式READMEに記載されています。**Yahoo! JAPANのメールアドレスを、そのままSigstoreのプロバイダーとして指定するものではありません。** 認証したアカウントの証明書IDが、論文の連絡先メールと異なっていても構いません。実験主体として正確に記録します。

認証URLを助手へ送る必要はありません。`model.sig`生成まで進めば、次へ進みます。認証に失敗した場合は、秘密情報を伏せたエラーの種類だけを知らせてください。何度も署名し直す必要はありません。

ステージングを先に使う場合は、ステップ1のprepareに`--staging --work author-sigstore-staging`を指定し、その後全コマンドに同じ`--work author-sigstore-staging`を加えます。これは実サービスですが、本番結果とは別の実験です。ステージングを本番実証として扱いません。

## ステップ3　期待するIDとissuerを指定して検証する

下記の`＜認証したアカウントの期待ID＞`を実値へ置き換えます。パスワードではありません。これは証明書から無条件に取り込むのではなく、**本来署名してほしい主体を指定する検証方針**です。

Googleの場合のissuerは`https://accounts.google.com`、GitHubの対話ログインは`https://github.com/login/oauth`、Microsoftは`https://login.microsoftonline.com`です。GitHub Actionsは別のissuer・workflow URIとなります。この手順は対話ログインを対象としています。

WindowsのGoogle利用例：
```powershell
.\.venv\Scripts\python.exe sigstore_author_run.py verify --identity "＜認証したアカウントの期待ID＞" --issuer "https://accounts.google.com"
```

macOS／LinuxのGoogle利用例：
```bash
.venv/bin/python sigstore_author_run.py verify --identity "＜認証したアカウントの期待ID＞" --issuer "https://accounts.google.com"
```

スクリプトが順に実行する検証：

| ID | 操作 | 予測 |
|---|---|---|
| S1 | 正しいID・issuer・未変更ファイル | 受理 |
| S2 | 別の期待ID | 拒否 |
| S3 | 別のissuer | 拒否 |
| S4 | 署名対象の無害なテキストを変更 | 拒否 |
| S5 | バンドルからログ証拠を取り除いた複製 | 拒否。構造解析段階の拒否か、検証時の拒否かは原ログで分類 |

S1が失敗した場合は、その場で止まります。通信障害や信頼ルート更新の失敗を安全性の成立に数えません。署名時・検証時の壁時計は通信と起動を含み、純粋な暗号処理の性能値ではありません。

## ステップ4　提出用の証拠だけをまとめる

Windows：
```powershell
.\.venv\Scripts\python.exe sigstore_author_run.py collect
```

macOS／Linux：
```bash
.venv/bin/python sigstore_author_run.py collect
```

作られる`author-sigstore-run-evidence.zip`の中身を確認して、このチャットに添付してください。含めるものは小さな試験ファイル、公開署名バンドル、版情報、認証後の検証ログです。証明書IDは含まれます。`.venv`やブラウザー情報を丸ごと圧縮しないでください。

## ステップ5　助手側で行うこと

受領後、署名主体・対象版・依存版・バンドルとファイルのSHA-256、全検証ログを照合します。公開バンドルを用いる再検証は本人の秘密情報なしで進められます。S2～S5は非ゼロ終了だけで成立とせず、拒否理由まで分類します。その後、本文・要旨の「Sigstore未実施」を実施した範囲にだけ置換します。

## このキット自体の検査範囲

助手側では固定版1.1.1のCLIオプション、スクリプトの構文、prepare／help／公開同意なしでの停止を検査しています。本人OIDC認証を伴う署名とS1～S5の実サービス実行は、未実行です。全Sigstoreプロトコル、ログ監視、侵害検知時間、運用可用性を実証したものではありません。
