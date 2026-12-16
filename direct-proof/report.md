# P3 G→O直接機械化報告

## 判定
**成功。fresh/linkedとpublic succを別々に、G（全先行発行辺の全4成分一致導入）およびO（発行順と導入順の厳密一致）をTamarinで直接閉鎖した。**
未完ではなく、反例ではない。終了コード0だけで判定せず、同一ALL選択実行の21/21 verified、全proofの存在、sorry/admit不在、整形式検査成功を確認した。

|対象|最終実行|旧安全性|同内容3更新exists|B|S|G|O|秒|
|---|---|---:|---|---|---|---|---|---:|
|fresh/linked|06-linked-final-clean|16/16|closed|4手|9手|17手|12手|4.586|
|public succ|07-succ-final-clean|16/16|closed|3手|9手|17手|12手|3.177|

両最終入力は既存proof本文を含まないクリーンモデル。旧17件の文面・順序・属性をそのまま保持し、新規4補題を後置した。各最終実行で20件のall-tracesと1件のexists-traceをすべて閉鎖した。

## 何を変えたか
旧650MB・45秒試行の延長ではない。規則を変えず、論証をB（zero始点発行に先行発行なし）とS（接続二発行w<vに対し、先行発行u<vはu<wまたはu=w）へ分解した。存在前駆last補題は導入していない。

- B/Sでは、受理側と存在前駆の先行reuseをhide_lemmaで遮断し、発行側に探索を限定した。sources2件は旧どおり保持。
- GではB/Sを再利用し、hwm_key_originとinstalled_predecessorの広域再利用を遮断。issued_predecessorとprefix_predecessorは残し、厳密短縮トレースに対する帰納で閉鎖した。
- Gは第02・03で各20/20閉鎖後、初めてreuseを付けてO候補を作成した。第04・05と最終第06・07ではGを含む全21件を同一実行で再閉鎖した。
- OではGと旧一意性を利用できる一方、不要な前駆存在/B/Sの広域reuseを遮断した。未閉鎖補題のreuseはない。

## 主張の正確な意味
GはInstalled(p,a,b,c)@iと一致発行Issued(p,a,b,c)@uに対し、同鍵の任意発行Issued(p,x,y,d)@v（v<u）が、同じp,x,y,dで時刻k<iにInstalledされること。A=authenticated_predecessorも同一実行でclosedなので、一致発行の存在条件は別途保証される。

Oは全4成分一致する二組の発行・導入に対して、i<j iff u<v。未導入suffixの完了や、全発行の将来導入を要求しない。新restriction、ghost、入力内容制限、規則ガードを追加していない。同内容'shared'の3更新existsも保持した。

## 全試行記録
|試行|壁時計秒|verified/全選択|判定|
|---|---:|---:|---|
|01-linked-BS|5.236|19/19|成功・全閉鎖|
|02-linked-G-BS|8.358|20/20|成功・全閉鎖|
|03-succ-G-BS|3.381|20/20|成功・全閉鎖|
|04-linked-GO|8.752|21/21|成功・全閉鎖|
|05-succ-GO|3.382|21/21|成功・全閉鎖|
|06-linked-final-clean|4.586|21/21|成功・全閉鎖|
|07-succ-final-clean|3.177|21/21|成功・全閉鎖|

証明試行は正確に7回（上限10回）、失敗0回、時間切れ0回、完成反例0件。証明器壁時計合計36.872秒。入力固定から報告生成まで179.821秒。早期成功したため20分まで引き延ばしていない。すべて逐次、+RTS -N1 -M600m -RTS、各60秒未満。外部監督は59秒で専用process groupへTERM、必要時のみ同groupへKILLの設計だが、今回は停止処理を使用しなかった。pkillなし。他タスクの停止なし。600MBはheap上限であり総RSSを意味せず、RSSピークは未計測。

## 保全・版固定・依存
最初のlemma以前を原本とバイト一致検査。規則・action・builtins・Eq/Once不変。指定既存モデル・数学prefix定理・結果・静的設計・success/models/runsとバイナリの前後SHA256一致を確認した。原稿編集なし。規則hash・最終モデル/proof hashはstatus.jsonとevidence/rule-and-proof-audit.jsonに保存。

Tamarin 1.12.0、Maude 3.5.1。バイナリの実体スナップショット、版出力、SHA256をbinaries/とevidence/に保存。Tamarin版出力が示すGit revisionは82780bbaf3328a45f624ddb41e51bf75425f851c（with uncommited changes）であり、クリーンな公式ビルドとは表現しない。

evidence/dependencies.jsonは各補題の先行reuse候補、hide、sources包み、帰納属性を記録する保守的依存一覧。動的最小依存を主張しない。sourcesのkey_secret/signature_originは前処理の同一閉鎖包みとして扱い、内部非循環性を捏造しない。G/Oをsourcesに入れておらず、先行補題が後続G/Oをreuseすることはない。すべての採用依存は同じ全選択実行でclosed。

## 保存内容と非公開境界
- inputs/：旧2入力。
- models/：全候補。success/：全閉鎖入力と全proof。
- runs/：7試行の入力、全proof、stdout/stderr、traces.json、コマンド、UTC開始・所要秒・終了コード・判定・hash。
- binaries/：使用した既存バイナリの固定コピー。
- evidence/：既存資料保全、規則・補題保持、依存、版・hash監査。
- report.md、status.json：本人向け判定。

証拠ZIP、共有URL、リポジトリ公開・push、原稿修正、著者への再実行依頼は一切行っていない。本人へ返すのは依頼された本報告とstatus.jsonのみ。数学prefix定理は比較資料であり、機械閉鎖の代用にしていない。実装適合、クラッシュ耐性、フォーク、鍵漏洩、fresh/succ全項同型の保証は対象外。
