# 全被覆の直接証明候補：イベント式と非循環帰納DAG

日付：2026-11-06。**静的設計・手論証のみ。以下の補題案はすべて未実行で、パーサー検査・Tamarin/Maude実行・機械閉鎖は行っていない。** 指定した十原本を読み取り、変更しない。既存結果の記述と新規候補を混同しない。

## 1. 固定する意味と範囲

対象は `proof/success/linked-closed17.spthy` と `succ-closed17.spthy` の現規則・Eq/Onceを満たす有限許容トレース。以下の行参照は両モデルで共通。Init/Publish/Installは6–18行、既存FO17は19–54行。

- 等号は既存の署名・pair等式理論上。内容 `c,d,f` は無型の任意項のまま。freshな内容・有限ラベル・IDを含まない内容への制限を加えない。導出不能な未公開名を入力可能と仮定もしない。
- 各式は同じ鍵 `p` について量化する。現モデルはOnceと単一線形Pub/Hwmにより一鍵・一状態。複数端末・同鍵複製Hwm・鍵交替へは一般化しない。
- Issued/Signed、Installed/Eq/Born/Used、Init/Born等の同時性を保つ。異種actionの同時性を禁止しない。同じ種類の一時点一出現R0は現規則構文に依拠する。`one_*_per_time` の成分一致式だけでは、一般action多重集合で同じaction二出現を排除できない。
- 以下の「隣接」は**端点が接続する二発行**を意味する。時間隣接と先に定義して「間に別発行なし」を示す同語反復ではない。禁止するのは同鍵の別Issuedだけで、間のInstall・攻撃者ステップ等は禁止しない。
- 未導入suffixを許す。全Issuedの最終導入、公平性、最新性、進行性、クラッシュ耐久性を要求しない。Initなし、発行なし、導入なしも含む。

## 2. 新規補助式（すべて未実行）

### B：zero始点発行は同鍵の最初の発行

```text
lemma issued_root_first [reuse]:
 "All p b c a d f #u #v.
    Issued(p,'zero',b,c)@u & Issued(p,a,d,f)@v
    ==> (#u<#v | #u=#v)"
```

### J：接続二発行の間に同鍵の別発行なし

```text
lemma issued_connected_no_gap [reuse,use_induction]:
 "All p x a d b c z w f #v #u #t.
    Issued(p,x,a,d)@v & Issued(p,a,b,c)@u &
    Issued(p,z,w,f)@t & #v<#u
    ==> not (#v<#t & #t<#u)"
```

これは「発行間に他の発行を許さない」という新restrictionではない。旧規則の全許容トレースに対する証明目標。`#v<#u` は既存 `issued_edge_order` から得られるが、適用前提を見せるため残す。

### S：Jを帰納分割向けに表した式

```text
lemma issued_before_connected_split [reuse]:
 "All p x a d b c z w f #v #u #t.
    Issued(p,x,a,d)@v & Issued(p,a,b,c)@u &
    Issued(p,z,w,f)@t & #v<#u & #t<#u
    ==> (#t<#v | #t=#v)"
```

SはJと時点の全順序から直ちに出る。JとSを両方独立に探索する必要はない。Sを採用すればJはその系として文書化できる。同時刻 `t=v` を消してはいけない。その場合 `one_issued_per_time` によって `z=x,w=a,f=d` となる。

## 3. B/Jは発行鎖からなぜ出るか

### 3.1 既存外部定理Cを使う数学的導出

原本 `数学prefix定理.md` 11–17行のCは、時刻順の全発行列が

`e_r=(p,x_{r-1},x_r,c_r)@u_r,  u_1<…<u_m, x_0=zero`

で、全頂点が相異なることを述べる。zero始点辺はe₁のみなのでB。接続する `e_r=(p,x,a,d)` と `e_s=(p,a,b,c)` では、頂点相異性より `s=r+1`。任意の同鍵Issuedは列のどこかのe_hであり、`u_r<u_h<u_{r+1}` なら `r<h<r+1` となって矛盾。従ってJ。この論証は受理・prefix・A/P/Uを使わない。

ただしCを外部数学定理としてこのままproverへ仮定すれば、**直接機械証明にはならない**。直接化の候補では次の発行側規則帰納を機械補助補題へ落とす義務がある。

### 3.2 発行側だけの規則帰納案

帰納対象は有限トレースの長さ（補助的にPublish回数n）。メタレベルの発行不変条件Ipub(n)：

1. Init前にPubなし。Init後は唯一 `Pub(sk,x_n)`。n=0ならx₀=zero。
2. 発行イベント列はe₁,…,e_nで、各回は直前Pubの値を始点にし、新しい終点をPubへ返す。
3. x₀,…,x_nは相異なる。linkedでは既存Fr規則、succでは自由構成子の反復深さを**別々に**用いる。
4. n>0なら現在のPubの生成元は第n発行。以後そのPubを次のPublishが消費するまで、同鍵Publishは起こらない。一つしかないPubを消費しない別Publishは存在しないため。

Initで基底。Install/攻撃者ステップはPubを変更せず、任意内容を保持して保存。Publishが唯一のPubを消費・再生成してn→n+1。3によりzeroに戻らずB。接続発行の後者が前者以外で生成されたPubを使うと、3に反して同じ始点aを再生成することになる。従って後者は前者生成のPubを消費する次のPublishであり、4からJ。

**機械化上の未解決点**：Ipubは状態factと生成消費起源を用いるメタ不変条件であり、ここに書いただけでイベントFO補題B/Jの自動探索が閉じるとは限らない。新たな補助action・ghostが必要と判明した場合は別scopeとして全元トレースliftingと消去を先に証明する。現在の提案は規則・action・restrictionを変更しない。発行限定でB/Sを閉じることが最初の技術的関門である。

## 4. 主目標G：導入位置までの全既発行被覆

```text
lemma prefix_all_earlier [use_induction]:
 "All p a b c x y d #i #u #t.
    Installed(p,a,b,c)@i & Issued(p,a,b,c)@u &
    Issued(p,x,y,d)@t & #t<#u
    ==> (Ex #j. Installed(p,x,y,d)@j & #j<#i)"
```

各導入の対応発行uはAで存在し先行する。この式はそのuより前の全Issuedだけを覆い、u以後の未導入suffixは要求しない。鍵・両端点・内容を全成分一致で保持する。`Issued@t` が現在導入iより後のステップというケースは、Aのu<iとt<uにより前提から排除されるので、追加の同期仮定は不要。

### 帰納ステップ（手論証、未実行）

有限トレース長について帰納する。既存Installedを対象とする場合はその発生までの短いprefixに帰納仮説を適用。新しいInstalled(p,a,b,c)@iだけを考える。Eq/Onceの全称restrictionはprefixへ継承される。

1. `a=zero`：Bから同鍵Issuedでt<uは存在しない。目標は空虚に成立。
2. `a≠zero`：既存 `issued_predecessor` F4により `Issued(p,z,a,e)@v` かつv<u。
3. 既存 `prefix_predecessor` Q（49–50行）をその発行と現在導入に適用し、`Installed(p,z,a,e)@k`、k<iを得る。Qは全被覆Gを前提としない既存成功補題。今回は新たに依存閉包を機械検査していない。
4. Sでt<vまたはt=v。t=vなら `one_issued_per_time` により全成分が一致し、kが要求するj。
5. t<vならk<iで終わる短いトレースへ帰納仮説Gを適用し、対象Issued@tの導入j<kを得る。従ってj<i。ここで短いトレースにIssued@vが含まれることも必要である。第k導入にAを適用すると同じ全成分の発行v′<kがあり、既存 `issued_unique` F1（同じ終点a）からv′=v。従ってt<v<kとなり、帰納仮説の全イベントが短いトレースに含まれる。このA＋F1の依存を省略しない。

降下尺度はInstalled時刻k<i、又はそのInstalledまでのトレース長。証明目標に限って帰納仮説を使う。**Gを通常のreuse済み補題として自身へ戻さない。** Tamarinの実際の帰納仮説生成・制約探索への適合は未検査。この論証は直接化の設計であって、新しい機械proofではない。

## 5. 順序目標O：G成功後の非帰納候補

```text
lemma prefix_order_exact:
 "All p a b c d e f #i #j #u #v.
    Installed(p,a,b,c)@i & Installed(p,d,e,f)@j &
    Issued(p,a,b,c)@u & Issued(p,d,e,f)@v
    ==> ((#i<#j ==> #u<#v) & (#u<#v ==> #i<#j))"
```

GとU、同時刻成分一致、時点全順序から導く。u<vならGを第j導入へ適用し、第iと同じ辺の導入h<jを得る。Uでh=i。逆にi<jでv<uならGを第i導入へ適用し、第jと同じ辺の導入h<i、Uでh=jとなり矛盾。v=uなら発行成分一致とUによりi=jで矛盾。従ってu<v。同じ辺・同じ時刻では両厳密不等号とも偽で整合する。Gの直接閉鎖まではOの機械閉鎖も主張しない。

## 6. 帰納DAGと機械証拠の境界

```text
現規則構文 + Once + 既存項理論
 ├─ R0・一鍵・唯一Pub                         [静的構造]
 └─ 発行帰納 Ipub                            [手設計]
      ├─ C                                  [既存外部手定理]
      └─ B + J ─→ S                         [新規機械化候補、未実行]

既存FO17 ─→ F1 + F4 + Q + A + U + 同時刻成分一致 [既存成功報告]
B + S + F4 + Q + A + F1 + 同時刻成分一致
 └─ G（短いtrace/先行Installedへの帰納）       [新規候補、未実行]
G + U + 同時刻成分一致 ─→ O                  [新規候補、未実行]

別の既存完成経路：F1…F5 + R0 → C； C + A + P + U → PFX → G/O
                                           [外部組合せ手証明]
```

Qは `prefix_predecessor` という名前でも、直接前駆一辺だけの受理被覆であり、全被覆Gを既に証明したという意味ではない。FO17全体の最小動的依存をこのDAGが再構成したとは言わない。sources群は既存報告どおり保守的依存包みのまま扱う。

## 7. 禁止する近道・設計の採否

全被覆自体をrestrictionにする、同じcだけに制限する、発行後ただちに導入するschedulerに制限する、k=mを要求する、future fresh入力を許してsuccとfreshを同一視する、といった近道は不採用。B/Sを独立に示せればGへの降下は数学的に明確だが、探索性能や閉鎖可能性の予測値はない。

**採用判断**：主担当向けの次回直接化候補としてB/S＋既存Qによる帰納を採用可。ただし今回は実行禁止であるため、本人へモデル・runner・追加計算依頼を渡さない。既存ハイブリッド成果の完成をこの候補の成否に依存させない。

## 参照原本

`proof/数学prefix定理.md` 7–35行、`proof/結果.md` 4・23–45行、`review/完全prefix_独立監査.md` 11–47・65行、Bridge `mapping/厳密証明.md` 72–153行。絶対パスとSHA-256は `原本ハッシュ.csv`。既存raw proofは今回読取対象に追加しておらず、既存機械成功は指定結果報告への依拠である。
