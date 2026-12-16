# P2　ProVerifと追加Tamarinモデルの対応

## 結論

両者は「同じ信頼CAが、期待するAliceと攻撃者Malloryをそれぞれ認証する場合、チェーン確認に加えて期待IDとの一致を要求するか」という同じ抽象ポリシーを比較する。**同一モデルの等価性・bisimulationや全X.509実装へのrefinementを証明したものではない。** 従来Tamarinの固定鍵補題と追加ID比較モデルを区別する。

| 要素 | ProVerif | 追加Tamarin | 対応と差 |
|---|---|---|---|
| CA | processで生成した非公開ca | Setupで生成した非公開ca | honest CA、誤発行・侵害なし |
| Alice鍵 | Publisherごとのfresh ephemeral key | Setupの単一Alice鍵を複数Publishで再利用 | **鍵寿命が異なる**。異なる鍵管理方式まで同一視しない |
| Alice署名 | cert(alice,pk(ek),ca)＋sign(h(w),ek) | sign(<alice,pk(sk)>,ca)＋sign(h(w),sk) | 証明書を理想的なCAのID・鍵結合として扱う。X.509構文なし |
| Mallory証明書 | attacker入力のpkeyへMallory cert | attacker入力kへMallory cert | 同じCAが別主体も認証する条件 |
| pinned | checkcert後にid=alice、鍵で署名検証 | CA署名が<alice,k>、kで署名検証 | 期待IDの一致と対象署名を同じ鍵に結合 |
| chain-only | idを比較しない | CA署名のidをaliceへ限定しない | chainだけでは期待主体と結合しない |
| 認証対応 | AcceptPinned/Unpinned(alice,d) ⇒ Signed(alice,d) | 同じevent引数、署名event先行時刻を明示 | 非injective correspondence。署名回数の一意対応ではない |
| 正常系 | pinned受理の到達性 | pinned/unpinned受理の到達性 | すべて拒否するだけの空虚な成立を避ける |
| 結果 | pinned true、unpinned false | pinned verified、chain-only falsified | **抽象方針に関する相補的確認**。完全な同一モデルcross-checkではない |

## 根拠

- `OMS-Reproduction-20261104/baseline/models/proverif/oms_p2_identity.pv`：24〜27行、29〜51行。
- `OMS-Reproduction-20261104/extensions/oms_p2_certificate_identity.spthy`：8〜35行、37〜44行。
- `OMS-Reproduction-20261104/runs/extension-p2-certificate/record.json`：全4補題、終了0、timeoutなし。
- 追加Tamarinで署名先行条件を明示しているが、ProVerif correspondenceも受理までに発生するeventを対象としており、単に最終状態の存在比較ではない。

## 本文更新時の英文案

> An additional Tamarin theory compares expected-certificate-identity checking with chain-only checking under an honest CA. The pinned policy satisfies its non-injective signing correspondence, whereas the chain-only policy admits a counterexample; accepting executions are reachable. This corroborates the same abstract policy distinction as the ProVerif model, but does not establish equivalence of the two encodings. In particular, ProVerif generates a fresh Alice key for each publishing process, whereas the added Tamarin theory reuses one uncompromised Alice key. Neither theory implements X.509 parsing, certificate-time validation, revocation or the complete OIDC and Fulcio protocols. The original fixed-key authenticity lemma remains a separate result.

## 維持する制限

同じCAがMalloryを認証できることは、MalloryにAliceのIDを誤発行することではない。publisher専用の信頼根や独立したID検査がある配備すべてへの反例ではない。ID文字列一致の抽象結果から実SAN正規化・名前構文・Unicode・issuer比較の全実装を証明したことにはしない。
