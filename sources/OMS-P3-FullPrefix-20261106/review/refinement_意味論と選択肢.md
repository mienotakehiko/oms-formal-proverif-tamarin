# 機械refinement：独立目標と最小意味論

## 1. 現在必要な切り分け

旧Eq fresh/succの直接安全性閉鎖は指定の結果・静的追補に保存証拠として報告されている。従って「normalizedの安全性を旧Eqへ移すため、まずrefinementが必要」という作業依存は不要になった。これはrefinementが証明済みになったことではなく、**別モデル間の対応そのものを保証する独立目標**へ位置付けが変わったという意味。

階層を混ぜない。

1. FO bundle ⇒ 有限リストprefixの論理core：抽象イベント数学。
2. 規則由来C/R0と旧Eq直接補題を結合：当該モデルのprefix帰結。
3. 旧Eq Eとnormalized Nの許容全有限実行の対応：元MSRのsimulation／逆方向lifting。
4. fresh版と公開succ版の全項対応：3とも別。入力可能性が異なり自動には成立しない。
5. 実装／OS／ディスクとの対応：本資料には未指定。

1を証明支援系で検査しても3の機械refinementとは呼ばない。今回1–3の新規機械証明は一切ない。

## 2. 元MSRを名乗るために必要な最小意味論

以下は将来の形式化の設計判断。単なる有限ラベル列の証明では不足する。

| 層 | 固定・形式化するもの | 残す証明義務 |
|---|---|---|
| 項 | public/fresh/msgのsort、pair/fst/snd、sign/verify/pk/true、zero、等式理論 | 商の合同性、又は正規化の停止・一意性・等号反映。任意複合cを保持 |
| 名前 | fresh供給、既使用集合、同じ割当て又は全体α改名 | 全元fresh選択のlifting、未発行名の推測禁止を保持 |
| 状態 | 線形fact多重集合、persistent fact集合、空初期状態 | 消費/生成の多重度、Key追加の起源一意性、Pub/Hwm不変条件 |
| 環境 | Out/In、攻撃者知識・導出規則、公開構成子 | 任意入力の両方向対応。成功する署名入力だけを先に仮定しない |
| 規則 | 版固定E/NのInit/Publish/Installと環境規則 | 各ground instance modulo E_sigの遷移対応。自己製のリスト更新との同一視を避ける |
| 許容性 | Eq restriction、Once、有限実行全体 | 生の書換え列と許容実行を区別。制約で削られる列も説明 |
| 観測 | 時点ごとのactionラベル、Eq/KeyBornのみ消去するπ | 共通actionの全成分・同時性・厳密順を保持。空ラベルの扱いと時点写像を定義 |
| 関係R | 共通Pub/Hwm・環境状態の一致、NだけKey | 初期対応、前向きsimulation、逆向きlifting、restriction保持 |
| 元ソース接続 | 入力hash、規則抽出、builtins・環境展開の版 | 手入力した意味論と実際の.spthyが同じという接続を監査・証明 |

公式規則資料は空初期多重集合、Frの一意性、In/Outと攻撃者規則、persistentとlinearの区別を示す。公式項資料はsigningとrevealing-signingを区別する。これらを勝手に削減した意味論は、削減の正当化がない限り元モデルの意味論とは呼べない。[規則](https://tamarin-prover.com/manual/master/book/005_protocol-specification-rules.html)／[項](https://tamarin-prover.com/manual/master/book/004_cryptographic-messages.html)

Eq/Onceは過去イベントと現在のEqで判定できる形だが、他の将来要求を含むrestrictionまでprefix閉性を一般化しない。有限許容実行からのliftingか、restrictionを組み込んだ履歴付き遷移系かを選び、定義を一つに固定する。

## 3. 実際に狙う定理

初期状態がRで関係し、対応する環境活動を含む各有限ステップ列の帰納でRを保持する。最終的に

`{π_E(τ) | τ∈AllowedFinite(E)} = {π_N(υ) | υ∈AllowedFinite(N)}`

を、全項の恒等写像（又は一貫したα改名）とともに示す。片方向なら明確に包含と記す。E→NのInstallは鍵起源Kとverify逆像補題Vが中心、N→EはKey起源と署名方程式が中心。鍵秘密や認証Aを対応の前提へ混ぜない。共通の攻撃者知識も同じと主張するなら状態関係に含めて帰納する。

元手証明の「観測集合一致」はこのπについての主張であり、Tamarinのdiffによるobservational equivalenceとは同じ名称で扱わない。公式はtrace propertiesとdiffによるobservational equivalenceを別枠として説明する。[性質仕様](https://tamarin-prover.com/manual/master/book/007_property-specification.html)

## 4. 将来の実行可能なツール経路（今回は未導入・未起動）

| 選択肢 | 適用方法 | 追加で必要な仕事 | 今回の評価 |
|---|---|---|---|
| Isabelle/HOL | 項・fact・actionをdatatype、遷移と有限実行を帰納関係、Rを述語として定義し帰納証明 | 元規則接続、等式商又は正規形、攻撃者意味論、全liftingを自ら形式化 | 第一候補。今回の手帰納と対応付けやすいという設計上の推薦 |
| Lean 4 | inductiveで構文と遷移、Listで有限実行、商又は正規形、simulationを定理化 | 同上。商上関数のwell-definednessやsortを省かない | 既存Lean資産・担当者がいる場合の候補 |

Isabelle公式tutorialはdatatype、リスト帰納、帰納定義、security protocol検証例を扱う。Lean公式はinductiveからrecursorが得られること、商からの関数には関係を尊重する証明が必要であることを説明する。これらは実装手段の確認であり、Tamarinモデルを自動importしてrefinementまで完成させる既成ツールが見つかったという証拠ではない。[Isabelle公式](https://isabelle.in.tum.de/doc/tutorial.pdf)／[Lean inductive](https://lean-lang.org/doc/reference/latest/The-Type-System/Inductive-Types/)／[Lean quotient](https://lean-lang.org/doc/reference/latest/The-Type-System/Quotients/)

両候補とも新規インストール、構文検査、試行ビルドを行っていない。公式/latest/masterは可変であり、実作業時には版・ライブラリ・入力hashを再固定する。成功率・所要時間・自動化率は未測定。Tamarinのtrace lemma追加だけでモデル間の全意味論対応を証明したことにしない。今回は許可のないprover/バイナリ確認も行っていない。

## 5. 完了判定を段階化

将来1だけを完成した場合は「FO-to-prefix core機械検査」と報告する。2は「元モデルの安全性帰結」、3まで証明し、元規則接続と環境・全項・fresh・restrictions・観測の義務を満たして初めて「元MSR間の機械refinement」と報告する。5の実装耐久性は別契約のまま残す。
