# 独立静的監査反映追補 / Independent static audit addendum

日付：2026-11-06。原記録のreport/status、dependencies、版ログ、モデル、proof、command、時間値は改変しない。本追補とREADME・派生対応表だけで解釈を補う。

## 日本語

独立監査原文は`audit/direct-proof-independent-audit.md`。保存成果物の静的整合性監査は完了し、その範囲で確定的blocking issueは検出されていない。fresh/linkedとsuccの最終06/07は各21/21 verified（20 all-traces＋1 exists-trace）。本人環境の再現、独立prover再実行、各solveの機械的再検査、公式クリーンソースからのbuild再現を実施した意味ではない。

1. **Git情報の取得元訂正。** 原本`report.md:43`の「Tamarin版出力が示すGit revision」は「最終proof末尾の生成情報が示す」と読む。`evidence/tamarin-version.txt`はPATH上のMaudeが見つからず失敗しており、正常な環境確認の根拠ではない。最終06/07は明示`--with-maude`を使用し、stderrに正常なMaude 3.5.1検査を記録する。revision `82780bbaf3328a45f624ddb41e51bf75425f851c (with uncommited changes)`は最終proof末尾にある。原ログの失敗を消さず、最終runの失敗とも混同しない。
2. **sourcesの帰納null。** `dependencies.json`の`key_secret`/`signature_origin`の`induction_hypothesis: null`は、`finalize.py`が明示`use_induction`属性だけを検出することに由来する。実proofではsources2件ともinduction。nullを「帰納なし」と解釈しない。sources包み・reuse・hideの情報は保守的利用可能性一覧であり、直接・間接依存をすべて確定した最小動的DAGではない。hideは間接依存まで除去しない。Gはinduction、Oはsimplifyを根に持つ。
3. **探索深さ。** 保存helpの`Bound the depth of the proofs`と独立監査に基づき、`--bound=24`は証明探索深さ境界であり、24更新／遷移／sessionの有界trace性質への弱化ではない。長さに一律上限のない有限トレース上のモデル性質として解釈する。同hash実体のhelp由来・ソース差分やbuild再現性まで独立認定したわけではない。
4. **歴史資料と最新結果。** 旧17とissuer-onlyの時点では全prefixは外部数学に依拠しG/O直接機械化が未完だった。その歴史的記録は保持する。最新direct21は別の記録成功であり、全prefixを「現在も外部数学のみ」と記すのは不正確。新restriction・実装refinement・クラッシュ耐性・フォーク・鍵侵害・全発行の将来導入を主張しない。初期候補には既存proof本文を含むものがあり、クリーン入力からの主張は最終06/07に限定する。
5. **ツール来歴追補。** 親担当の`audit/tool-provenance-addendum.json`は保存アーカイブhashとdownload manifestの一致、実行バイナリとアーカイブmemberの一致を記録する。dirty表示をsandbox独自改変の証拠とはせず、一方pristine source buildやソース差分監査済みとも言わない。バイナリ自体は配布しない。

## English

The independent static audit is complete and reports no definite blocking issue within its scope. It is not an independent prover rerun, proof-kernel replay or pristine source-build certification. The raw historical report, dependency metadata and failed standalone version log remain unchanged.

- Read the raw report's Git-provenance sentence as referring to the final proof footers. The standalone version command failed because Maude was missing from PATH; final runs explicitly selected Maude and recorded normal checks.
- Null sources `induction_hypothesis` fields arise from explicit-attribute parsing, not absence of induction in the proofs. The dependency file is conservative availability metadata, not a minimal dynamic proof DAG. G uses induction; O uses simplify with previously established results.
- The saved CLI help describes a proof-search depth bound. `--bound=24` does not restrict traces to 24 updates, transitions or sessions. Same-hash help provenance, source differences and build reproducibility are not independently certified.
- The old 17-lemma / issuer-only history and external mathematical argument remain historical evidence. Latest clean-input final 06/07 ALL-21 closures are a separate result, not a retrospective alteration of old attempts. Neither establishes implementation/crash refinement or eventual installation of every issued suffix.
