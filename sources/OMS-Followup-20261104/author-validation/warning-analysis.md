# TUF root警告の限定調査

## 結論
本人bundle署名の検査失敗ではなく、TUF root metadata v14に付いた、鍵ID `22f4caec…e6f52b06` の署名1本が暗号的に不一致だった。
ローカル記録rootと実コードを使い、ネットワークなしで同じ警告を再現した。他の4本の有効署名がthreshold=3を満たすため、TUF全体の受入と両立する。「警告は無害確定」とはしない。

## 発生元・例外
`tuf/api/_payload.py:407–427` はroot roleの各認可鍵を検査し、`UnverifiedSignatureError` を捕捉して `logger.info("Key %s failed to verify %s", keyid, delegated_role)` を出す。見かけ上の警告行だがログレベルはINFO。
`securesystemslib/signer/_key.py:541–565` で暗号ライブラリの `InvalidSignature` が `UnverifiedSignatureError` に包まれる。
v14の該当鍵には署名が実在し、署名欠落ではない。方式はecdsa-sha2-nistp256。本人certificate、OIDC issuer、Rekor checkpointの鍵を直接検査した際のメッセージではない。

## 保存rootの暗号検査
|root版|認可鍵数|threshold|有効署名数|該当鍵|受入|
|---|---:|---:|---:|---|---|
|13|5|3|5|有効|可|
|14|5|3|4|InvalidSignature|可|
|15|5|3|5|有効|可|
|16|5|3|5|有効|可|

`tuf/api/_payload.py:301–307,451–458` は有効署名本数>=thresholdで成功、不足ならUnsignedMetadataError。全鍵の一致は要求しない。
v14 SHA-256: `c8c41ec13f06ccabf5b48541ee2550098b4c7b5349e1d180390c29a7d5c2642c`。
現行v16 SHA-256: `27aea7e372aa7864065174f0661784fcf8b0e28b1dbfebeada31a0f1fb19167f`。
v14の署名不一致が発生した経緯（署名対象の取り違え、作成側の問題等）は本資料から確定できない。鍵侵害や悪意の証拠とも断定しない。

## root更新・2行の理由
`sigstore/_internal/tuf.py:103–124` は埋込みrootをUpdaterのbootstrapに渡す。
`tuf/ngclient/updater.py:134–143` はbootstrapを優先するため、保存済みcurrent rootがv16でも、埋込みv13から再びroot更新を検査する経路になる。
`trusted_metadata_set.py:187–197,468–479` は新rootについて旧rootによる認可署名検査と新root自身による署名検査の両方を行う。
v13→14の両方で同じ不一致が記録され、警告2行になる。v13→14→15→16を埋込みbootstrapからオフライン再生すると、同じ鍵の警告は正確に2行、最終v16の受入は成功した。v16だけの初期化では警告0行。
保存した13→14、14→15、15→16の全更新が旧・新thresholdを満たした。root認可鍵集合はこの範囲では変化していないため、「鍵の入替えが原因」とは言えない。ここでrotationはroot版の逐次更新経路を指す。
中間v13/v14は調査時点で期限切れだが、実装は中間rootの期限切れを許容し最終rootをtimestamp更新時に検査する。v16のexpiresは2027-04-22T19:27:31Z。今回の再生はroot更新の限定検査であり、timestamp等の最新性の新たなオンライン検査ではない。

## 本人検証成功との整合
前回S1はrc=0かつVerification succeeded。今回確認したのは、その手前のTUF root更新の1鍵失敗がthresholdを満たす限り致命例外にならないという実装と実測。本人署名を新規生成する必要はなく、追加本人操作も不要。
公開サービスにおけるv14署名の作成経緯の確定には別の提供元調査が必要だが、この警告だけを根拠に本人bundleの検証失敗へ読み替える理由は見つからない。

## bundleの二つのindex
本人bundleに記録されたentry.logIndex=3687665728、inclusionProof.logIndex=3565761466、proof.treeSize=3565761499。
`sigstore/models.py:139–164` はRekor v1レスポンスのentry["logIndex"]とentry["verification"]["inclusionProof"]["logIndex"]を別々に取り込む。
entry.logIndexは `models.py:185–192` のSET署名検証用canonical payloadに入る。proof.logIndexは `_internal/merkle.py:94–125` でMerkle経路計算に使う。`sigstore_models/rekor/v1/__init__.py:19–32` はproof側についてlogIndex<treeSizeを検査する。
すなわち異なるフィールドと異なる検証用途であり、同一値への書換えはしない。元API応答は添付されていないため、このbundleの作成過程を直接復元したわけではない。global index / shard index等のサービス全仕様や数値差の理由は、ローカルコードだけから推測しない。

## 実行・保全
ネットワーク0回、新規署名・OIDC・公開操作0回。本人メール・秘密値の出力なし。既存trust素材の保存ハッシュ一致を確認。既存runner・メモ・JSON・raw bundle等は変更しない。
初回補助検査のみenvelope_type引数不足でrc=1。実装を読み修正し、最終検査は成功。判定のログ・コード抜粋・ハッシュ・実行環境は同名JSON/logs/sourceに保存。

## 安全な最小パッケージ一覧
以下の5ファイルだけを明示指定する。ワイルドカードでディレクトリ全体を収集しない。個人ID保持のraw bundle/extracted/controls、元ZIP、home/cache/config、expected-policy.jsonは含めない。
- warning-analysis.md（日本語結論）
- warning-analysis.json（鍵別・版別判定、ハッシュ、index数値、実行環境）
- warning-analysis.logs.txt（TUF鍵検査の公開鍵IDのみのログ）
- warning-analysis.source.txt（根拠コード抜粋と行番号）
- warning-analysis.py（ローカル読取専用調査runner）

この最小組は説明・検査結果の共有用。runnerの再実行には元ローカル環境が必要で、単体で本人bundle検証を再現する配布物ではない。
