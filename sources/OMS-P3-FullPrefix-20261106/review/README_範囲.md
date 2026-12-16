# 独立監査成果と正確な範囲

2026-11-06。出力は `OMS-P3-FullPrefix-20261106/review/` のみ。指定資料・旧Eq fresh採用モデルは読取のみ。原稿、スキル、既存proof/モデル/追補は変更しない。

## 成果

* `完全prefix_独立監査.md`：有限・C・R0の下でのPFX⇔A∧P∧Uの独立手証明。任意内容項、one key、同時イベント、未受理suffix、非空性、条件付き削除独立性を監査。
* `追補修正文案.md`：全既発行被覆という曖昧語、最小性、旧Eq閉鎖後の依存整理。参照原本は未変更。
* `refinement_意味論と選択肢.md`：論理coreと元MSRの機械対応を分離し、最小意味論とIsabelle/Leanの将来経路を整理。
* `クラッシュ実験設計.md`：author適用契約の必要入力を一つに集約。toy H-before-L契約、fsync/rename/snapshot、回復oracleと証拠設計。
* `許容状態.csv`、`fault注入表.csv`、`公式資料.csv`、`入力ハッシュ.csv`、`成果ハッシュ.sha256`。

## 検査区分

| 区分 | 今回の実施 |
|---|---|
| 指定資料の読取と数学的監査 | 実施 |
| Linux/QEMU/Tamarin/証明支援系公式資料の必要箇所確認 | 実施。公式資料CSVにURLと限定を記録 |
| 静的CSV構造・ファイル存在・hash保全確認 | 実施し検査記録に記載 |
| 旧Eq保存raw proofの全再監査 | 未実施。旧Eq結果と既存追補の報告に依拠 |
| Tamarin/Maude/runner/proof checkerの起動 | なし |
| 新証明支援系の導入・起動 | なし |
| 論理core又は元MSRの新規機械証明 | なし |
| toy状態列挙・file crash harness実行 | なし（設計のみ） |
| process kill／VM disk crash／電源断実験 | なし |

## 判断の要約

完全prefix手定理は明示条件の下で採用できる。ただし受理済み範囲に穴がない安全性であり、全発行が最終受理される保証ではない。{A,P,U}の削除独立性は抽象鎖クラスについての主張で、任意の固定Cや全論理式に対する絶対最小ではない。R0の同時刻値一致式だけではaction多重度を扱えず、現規則の構造条件が必要。

旧Eq直接認証の閉鎖報告により、normalized→旧Eq安全性移送のためのrefinementは不要となった。機械refinement自体は独立の未完目標。実装と保存層が未指定なため、クラッシュ耐性について実測・適合・全durabilityの結論はない。全課題解決とは報告しない。

主な公式根拠：[Tamarin](https://tamarin-prover.com/manual/master/book/007_property-specification.html)、[Linux fsync](https://man7.org/linux/man-pages/man2/fsync.2.html)、[Linux rename](https://man7.org/linux/man-pages/man2/rename.2.html)、[QEMU](https://www.qemu.org/docs/master/system/invocation.html)。法的評価は実施していない。POSIX公式サイト限定検索は結果なしで、POSIX全環境への耐久性一般化は行わない。
