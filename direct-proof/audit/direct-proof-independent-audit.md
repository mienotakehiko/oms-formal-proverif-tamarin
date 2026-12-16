# P3直接証明・独立静的監査

監査日：2026-11-06。対象：`OMS-P3-Direct-20261106`。比較原本：`OMS-P3-FullPrefix-20261106/proof/success/{linked-closed17,succ-closed17}.spthy`。

## 0. 親への最優先結論

**証明結果の採用を止める確定的な欠陥は、今回の静的監査では見つからなかった。最終06/07はそれぞれ21/21 verified（20 all-traces＋1 exists-trace）で、G/Oの記述は依頼された全成分先行被覆・厳密順序に一致する。`--bound=24` を「24更新／24遷移までの有界トレース検証」と解釈する根拠はなく、既存ヘルプは証明深さ境界と明記する。Gはall-tracesのトレース帰納、OはG等を用いるall-tracesの簡約証明である。**

ただし、これは**保存成果物の静的整合性の独立監査**であり、独立な再実行成功・証明カーネルによる再検査・公式クリーンビルドとの一致を認定したものではない。新規prover実行はゼロ。`--help`／`--version`も新規実行せず、保存済み出力を読んだ。Tamarin/Maudeや対象作成スクリプトを起動／importしていない。原稿・対象モデル・既存証拠は変更していない。

### 原稿で避けるべき、採用時の停止条件

次の言い換えをするなら、**その表現は採用不可**。現成果物そのものにこれらの誤りがあると判定する趣旨ではない。

1. 「21件すべてが安全性定理」：実際は安全性16件＋存在性1件＋追加all-traces 4件。
2. 「G単独がすべての導入の発行元存在まで保証」：一致発行の存在は旧A=`authenticated_predecessor`で補う。
3. 「全発行が必ず将来導入される」「未導入suffixを禁止」：G/Oはそれを述べない。
4. 「24ステップ以内の実行に限定」または逆に「21件全部を帰納で証明」：前者は探索境界との混同、後者はO等がsimplifyである点を無視する。
5. 「実装全体・クラッシュ耐性・フォーク・鍵侵害・複数受信者・fresh/succの全項同型まで証明」：このモデルと証跡では支えられない。
6. 「公式クリーンビルドによる独立再現確認済み」：出力はローカル変更ありのビルドであり、今回再実行していない。

## 1. 証拠と監査方法

以下では `D=/home/user/workspace/OMS-P3-Direct-20261106`、`F=/home/user/workspace/OMS-P3-FullPrefix-20261106/proof/success` とする。

- `D/report.md`、`D/status.json`、`D/evidence/dependencies.json`を読解。
- `D/models/{linked-final-clean,succ-final-clean}.spthy`全体、最終06/07の`proof.spthy`全体・stdout・stderr・record・コマンドを読解。
- `success/`の7証明ファイルを静的走査。最終入力／証明をmodels・runs・success間でバイト照合。旧17件はFの指定2原本そのものと照合。
- Pythonによる読取専用検査で、SHA256、補題名・順序・属性・量化種別、旧17宣言保持、未閉鎖語、依存利用可能性を再計算。Unicode化・空白・表示上の括弧等を除いた宣言トークン列も全21件で入力／出力一致を確認。これは構文上の同一性補助検査で、Tamarinパーサの代用や証明検査ではない。
- `traces.json`は両方とも`graphs`配下に`honest_three`の1グラフ（28ノード）を持つことを確認。これはG/Oの全称証明書ではなく存在性の実行グラフ。G/Oの判断はproof本文とsummaryを根拠とした。
- 対象作成コード`research.py`・`finalize.py`も読解のみ。既存生成者の自己判定をそのまま独立判定として転記していない。

## 2. 閉鎖・版固定・旧成果保持

|検査|linked／最終06|succ／最終07|
|---|---|---|
|stdoutのverifiedと入力補題の名前・順序|21/21一致|21/21一致|
|量化種別|20 all-traces、1 exists-trace|20 all-traces、1 exists-trace|
|旧安全性16件・同内容3更新存在性|全件verified|全件verified|
|追加B / S / G / Oの手数|4 / 9 / 17 / 12|3 / 9 / 17 / 12|
|最終入力に既存proof本文|なし|なし|
|proofにsorry / admit / admitted / oops / unproven|なし|なし|
|全21宣言の名前・属性・量化・式トークン|入力と出力が一致|入力と出力が一致|
|整形式検査成功記述|あり（proof:892）|あり（proof:881）|
|旧17宣言の文面・順序・属性|完全保持|完全保持|
|最初のlemmaより前の規則等|旧原本とバイト一致|旧原本とバイト一致|
|models入力＝runs入力＝success入力|バイト一致|バイト一致|
|runs証明＝success証明|バイト一致|バイト一致|
|model/proofハッシュとstatus|一致|一致|

旧原本は最終`end`の直前まで、丸ごと新最終入力の接頭部となっている。したがって、規則3件、action、signing、succ宣言（succ版のみ）、Eq/Once制約、旧17件の削除・弱化・属性変更はない。追加は末尾4補題のみであり、新restriction・ghost state・内容ガードはない。`Publish`の`In(c)`は維持され、`shared`は存在性テストの内容指定であって全トレースへの入力内容制限ではない。

証拠位置：両最終モデル:1–63、旧両原本:1–56、最終両stdout:10–30、最終両stderr:1–12。最終stderrは明示されたMaude実体の3.5.1版・導入検査OK、derivation checks完了、sources飽和完了を記録し、警告・timeout・heap exhaustionを示さない。recordは両方returncode=0、timeout=false。ただし終了コード単独では閉鎖と判定していない。

### 再計算SHA256

|対象|SHA256|
|---|---|
|linked model|`1fe0ff5f4389c03ba9badb5214ab1e36ede91de89c9fe99cea6f706bca99c404`|
|linked proof|`e559078c6108ff4c7bcbc56418ce23030268137425026ee265a4c0b70b81c5ed`|
|succ model|`3015a3d1c17f79e58b81ea2a47bb797cde140906192ccd2afe25373590c1e2e4`|
|succ proof|`ccb325a5468f02bda00701855dd0a3b37b556edf06d20f868d0265022a0ffc72`|
|linked 最初のlemma以前|`008ce694a848ff8de5614e80acc173e99498da00013a4e5b13ba07ab5465f2b1`|
|succ 最初のlemma以前|`c4c8b4eea45210f5a7d7552ae714dff3c4d5517f583216bd399c61b244269288`|

バイナリも現実体と`D/binaries/`の保存実体の両方を再ハッシュし、`evidence/binaries.json`と一致：Tamarin `9d3fcbaa65aeea244cff5b8074338d129427161cc8b02e5aee72d30ee072acc9`、Maude `9dd4044e693944aae97ad72086bc70275fa34bf635f9b377a5b2100bf3ed8655`。これにより現時点の同一実体保存は確認できるが、実行当時の真正性を暗号学的に独立認証したわけではない。

`success/`にある7証明ファイルの補題数は順に19,20,20,21,21,21,21で、sorry/admit/admitted/oopsなし。早期候補の`.spthy`には旧proof本文が含まれる例があるので、全7試行を「すべてクリーン入力から」とは言わない。最終06/07についてはクリーン入力であることを別途確認した。

## 3. sources / reuse / hideと循環性

公式manual「Lemma Annotations」では、sources補題は帰納・Raw sourcesで検証され、Refined sourcesを生成する。通常reuseは**構文上後続**の補題に使用される（sourcesは別扱い）。hideは当該補題への直接再利用を止めるもので、隠した定理に依存する別定理の利用まで消すものではない。[公式仕様](https://tamarin-prover.com/manual/master/book/007_property-specification.html)

前処理の説明も、Raw sources決定→sources補題を帰納で証明→Refined sources作成→非sources補題を検証、の順序を示す。したがって、同時に閉じたsourcesを単に「互いを無条件に仮定した循環」と判定する根拠はない。[公式前処理説明](https://tamarin-prover.com/manual/master/book/009_precomputation.html)

### 静的照合結果

- sourcesは旧来の`key_secret`、`signature_origin`の2件だけ。両方の最終proofは`induction`を持ち、最終summaryでverified。G/Oはsourcesではない。
- 全21件について、先行reuse集合からhideを引いた利用可能集合と`dependencies.json`の`eligible_preceding_reuse`、`hidden`を再計算照合し、不一致ゼロ。
- B=`issued_zero_first`、S=`issued_step_cut`はそれぞれ`reuse,use_induction`。B/Sのhideは発行側以外の補題等を直接利用から外す。Sは先行Bを利用可能。
- G=`prefix_all_earlier`は`reuse,use_induction`、hideは`hwm_key_origin`と`installed_predecessor`。A、`issued_predecessor`、`prefix_predecessor`、B/Sは利用可能。
- O=`prefix_order_exact`は非sources・非reuse・非use_induction。Gと旧一意性等は利用可能。hideにGは含まれず、B/S等の直接再利用は抑止される。
- G以前の補題は後続G/Oを通常reuseできない。Gは自分自身のreuseを前提にせず、自己参照は`induction`の短い接頭トレースに対する帰納仮説として現れる。G proofの`last(#i)`と`not last(#k)`を含む分岐も確認（linked:775–835、succ:764–824）。
- 最終Oの根は`induction`ではなく`simplify`（linked:857、succ:846）。「G/Oとも各々帰納証明」ではなく「Gを帰納で証明し、G等からOを全称証明」と記述すべき。
- 02/03の保存入力ではGは`use_induction`でreuseなし。04/05以降でreuse付与。最終06/07でもGとOを同じ全選択実行で閉じており、「未検証Gを仮定したままOだけを閉じた」という状況を示す証拠はない。

**依存JSONの留意点（軽微な記述不備）：** sources2件の`induction_hypothesis`がnullなのは、`finalize.py:30`が明示`use_induction`だけで設定するため。sourcesでは明示属性がなくても帰納が選ばれ、実際のproofにもinductionがある。従ってnullを「sourcesに帰納なし」と解釈してはならない。また`sources_bundle`は通常の直接依存辺でも最小動的依存でもない。このJSONを正確な証明DAGとして図示するのは不可。通常reuseの前向き利用可能性については整合している。

静的本文は動的に「どの補題が実際にどの簡約を成立させたか」の全履歴を明示しない。本監査はsources内部の最小依存DAGを復元したとは主張しない。ただし公式のRaw/Refined sources手続と最終2補題の閉鎖を踏まえ、未確認の内部循環を欠陥として捏造しない。

## 4. Gの式の意味：全先行辺・全4成分

両最終モデル:60–61の式は同一：

```text
All p a b c x y d #i #u #v.
  Installed(p,a,b,c)@i & Issued(p,a,b,c)@u &
  Issued(p,x,y,d)@v & #v<#u
  ==> (Ex #k. Installed(p,x,y,d)@k & #k<#i)
```

これは、任意の導入辺`(p,a,b,c)`とそれに一致する発行時刻uを固定すると、**同じ鍵pのすべての先行発行時刻v<u**に対して、その発行辺と**p,x,y,dの全4成分が一致する**導入がiより前にある、という被覆である。

- `x,y,d`は全称量化され、結論で新たな任意内容や異なる端点に置換されない。隣接一段だけでなく発行順上の全先行が対象。
- 結論は`k<i`。`k<v`や`k<u`や`k=v`は要求しない。これは発行時刻と導入時刻の同時性でもない。
- 式単独ではuの存在を主張しない。しかし旧A（モデル:33–34、最終両summary:17）がすべてのInstalledについて同一4成分のIssuedがiより前に存在すると保証する。A＋Gにより、各実導入に対応する発行より前の全発行被覆を得る。
- 同じpの発行列に関する保証であり、別鍵の発行まで導入する保証ではない。
- G proofは両版ともall-traces・inductionで、空トレース／非空トレース分岐を持つ（linked:758–835、succ:747–824）。無制限の更新列に対する有限接頭トレースの性質であり、固定長の列挙結果ではない。

Bはzero始点発行に同鍵の先行発行がないこと、Sは接続二発行w→vに対してvより前の発行uがw以前であること。S単独の式にはw<vという明示前提はないが、旧`issued_edge_order`が接続辺のw<vを与える。報告のSの説明はこの旧結果と合わせた意味で整合する。

## 5. Oの式の意味：対応する二組の厳密順序同値

両最終モデル:62–63は次を述べる：

```text
Installed(p,a,b,c)@i & Installed(p,d,e,f)@j &
Issued(p,a,b,c)@u & Issued(p,d,e,f)@v
==> ((i<j ==> u<v) & (u<v ==> i<j))
```

すなわち**実際に導入された同鍵の二辺について、対応発行の厳密順序と導入の厳密順序が一致する**。両方向の含意があるため、片方向の単調性だけではない。`<=`ではなく`<`である。各IssuedとInstalledはその組内で全4成分が一致し、二辺間の内容cとfは等しくても異なっていてもよい。

Oの式自体は一致発行の存在も、未導入辺の導入存在も生成しない。Aと発行一意性を組み合わせて導入辺の対応先を定める。旧`no_reinstall`等と同時刻の単一action構造は重複・同時刻ケースの解釈を支える。`one_issued_per_time`と`one_installed_per_time`は保持・閉鎖されているが**reuse属性はない**ので、Oがこれら2件を通常reuseしたとは言わない。

G＋A＋旧一意性等から、各有限時点で導入列は発行列の順序を保った接頭列と読める。ただし空接頭列を許し、全発行列との長さ一致・将来完了・公平性は含まない。

## 6. 未導入suffixの許容

**許容されている。** モデルに新しい完了性restrictionはなく、Gの前提には導入済み辺が必要、Oの前提には二つの導入済み辺が必要である。最後の導入に対応する発行より**後ろ**の発行にはGの`v<u`が成立しないため、導入義務を課さない。逆に、導入済み辺より前の発行を未導入にしておく「穴」はGで排除される。

静的な構成説明：Init後に公開内容でPublishを1回以上行い、Installせずに有限実行を止められる。Onceは1回のInitで満たされ、InstallがなければEq違反もない。非空導入接頭列が必要なら、保存`honest_three`の実行の後に公開内容のPublishを続け、Installせずに止める構成が可能である（PublishはPubとInのみを要求しHwmを消費しない）。これは規則からの手作業の実行可能性説明であり、**未導入suffix専用exists補題を新しく機械検証した結果ではない**。

全発行の将来導入を主張しない点は`report.md:25`と一致する。`status.json:1207`の「有限トレース」は「長さに一律上限のない任意の有限トレース」と明記した方が安全である。

## 7. `--bound=24`監査

### 直接の既存証拠

保存済みヘルプ2件：

- `/home/user/workspace/OMS-P3-Resolution-20261106/proof/tamarin-help.stdout:18`
- `/home/user/workspace/OMS-P3-Bridge-20261106/direct/evidence/help.txt:18`

両方に次の同じ説明がある：

```text
-b --bound[=INT]  Bound the depth of the proofs
```

最終06/07の`command.json`／`command.txt`には`--prove --heuristic=s --bound=24`があり、trace長や更新回数制約を足すフラグ・定義・追加restrictionはない。最終proofにもG/Oのall-tracesとGのinductionがそのまま残る。

公式manualは、全称証明を否定式の充足不能性に帰着する記号的探索とし、自動証明が成功した場合は役割インスタンス数・fresh値数に上限のない正しさの証明を返すと説明する。これは探索資源の境界と意味論上の実行長制限を区別する根拠となる。[公式Introduction](https://tamarin-prover.com/manual/master/book/001_introduction.html)

元のツール論文もunbounded symbolic analysisと、`all-traces verified`が全protocol tracesでの式の成立を意味することを説明する。[Meierほか・ツール論文、1・3頁](https://people.cispa.io/cas.cremers/downloads/papers/MSCB2013-Tamarin.pdf)

### 判定

**24は自動証明探索の証明深さ境界であり、24までのtrace bounded proofへ性質を弱めたものではない、と確認できる。** 閉じたGの帰納は任意長の有限トレースを対象とし、Oも全トレースのまま。探索境界に達した未解決枝を隠して成功扱いしたことを示すsorry／未証明枝は見当たらず、summaryもincompleteではなく全件verified。

手数41等が24を上回っていても反証ではない。summaryのstepsは証明全体の手数、boundは深さであり、別の量である。反対に、手数が24より小さいことだけを全称性の根拠にもしていない。

ただし保存ヘルプが最終実体と同一hashの実行から出たことまでは今回追跡していない。最終ビルドにはローカル変更があるため、修正箇所が探索境界や健全性に影響していないことのソース差分監査は残る。この留保をもって証明が有界／不健全と断定する証拠はない。

## 8. 留保・非阻害事項・未確認事項

### R1：ローカル変更ありのビルド（出所の留保）

最終proofの生成情報（linked:894–900、succ:883–889）はTamarin 1.12.0、Maude 3.5.1、Git revision `82780bbaf3328a45f624ddb41e51bf75425f851c (with uncommited changes)`。公式版とのソース差分は今回調べていない。報告はこの点を既に開示しており、成功自体を否定する根拠とはしない。「公式の未変更版」とは書けない。

### R2：単独版出力ログの失敗（記録精度）

`D/evidence/tamarin-version.txt:7–15`はPATH上の`maude`が見つからず、`Maude is not installed`で失敗している。このログ単独から正常な環境検査やGit revision取得成功を主張するのは不可。最終06/07では`--with-maude`がありstderr検査OK、Git情報は最終proof末尾に存在するので、最終証明失敗を意味しない。`report.md:43`の「Tamarin版出力が示すGit revision」は「最終proof末尾の生成情報が示す」に修正するのが正確。

### R3：依存一覧の帰納nullと直接／間接依存

第3節のとおりsourcesのnullは明示属性検出に由来する。hideは間接依存の除去ではない。動的最小依存DAG・sources内部非循環性を独立証明したとは言えないが、通常reuseに後方循環は見当たらない。

### R4：静的監査の保証限界

proofの末尾qedやsorry不在だけでは証明器の健全性を証明できない。今回は全proof読解・summary・入力同一性・宣言同一性・ハッシュを併せて判断したが、保存ログの真正性、各solveの機械的再検査、実行当時の全環境、総RSSピーク、モデルと実装の適合は独立確認していない。親の実行指示があるまで再実行しない。

## 9. 原稿採用向け推奨文言

> 単一初期化、非フォーク発行、クラッシュ／リセットおよび鍵侵害を含まない二つの記号モデルについて、既存17補題と規則を保持したまま、全先行発行の一致導入被覆Gおよび導入済み辺の発行順・導入順の厳密同値OをTamarinで検証した。最終クリーン入力の各実行では、20件のall-traces補題と同内容3更新のexists-trace補題1件がすべてverifiedとなり、保存証明にsorry/admitはない。Gはトレース帰納で、OはG等の既証補題を用いて閉鎖された。探索設定のbound=24は証明探索深さの境界であり、更新数や実行長を24に制限するものではない。この結果は長さに一律上限のない有限トレース上の安全性であり、未導入suffixと導入の遅延を許容し、全発行の将来導入や実装の耐障害性を保証しない。

実行版の注記ではTamarin 1.12.0／Maude 3.5.1と上記ローカル変更ありrevisionおよび成果物hashを併記する。「独立再現済み」ではなく「独立静的監査で保存成果物の整合性確認」とする。

## 10. 最終判定

### 親による追加来歴照合（監査後追記）

親担当が保存 `tools/tamarin.tar.gz` のSHA256をdownload manifestと照合し一致、アーカイブ内 `tamarin-prover` と実行実体もSHA256一致を確認した。詳細は同梱 `tool-provenance-addendum.json`。従ってdirty表示をsandbox独自改変の証拠とはしない。一方、ソース差分やビルド再現性を監査したことにはならず、上記の「pristine source build未認定」は維持する。本独立担当自身によるprover再実行ではない。

- **確定的なblocking issue：検出なし（今回の静的監査範囲）。**
- **原稿採用：保証範囲を第9節程度に限定し、版の出所を開示すれば支持できる。**
- **要修正の記録表現：sourcesの帰納null解釈、Git情報の取得元、有限トレースと固定長有界検証の区別。**
- **未実施：prover新規実行、公式クリーン版再現、動的最小依存抽出、実装適合確認。**

補足：公式前処理ページの旧番号`008_precomputation.html`は取得失敗し、公式サイトの実在する`009_precomputation.html`を読んで確認した。最初の限定検索に結果なしの例もあり、結果なしを定理や機能の不存在の根拠には使っていない。
