from research import *
import ast, zipfile
def main():
 runner=ROOT/'success/author_once.py'
 tree=ast.parse(runner.read_text()); constants={}
 for node in tree.body:
  if isinstance(node,ast.Assign):
   for t in node.targets:
    if isinstance(t,ast.Name) and t.id in ['EXPECTED','QUERIES']:constants[t.id]=ast.literal_eval(node.value)
 expected=json.loads((ROOT/'success/expected.json').read_text())
 assert set(constants['EXPECTED'])==set(expected)
 for n,spec in expected.items():
  assert constants['EXPECTED'][n]==spec['sha256']==sha(ROOT/'success'/n)
  assert constants['QUERIES']==spec['queries']
 records=json.loads((ROOT/'evidence/run-summary.json').read_text())
 audit=json.loads((ROOT/'evidence/final-audit.json').read_text())
 lines=['# 旧Eq完全prefix研究：実行結果','',
 '## 結論',
 '両旧EqモデルでFO包み17件が閉鎖。発行側限定モデルでもC用5件が閉鎖。prefix_all_earlierおよびprefix_order_exactの直接機械証明は未完。完全prefixは数学prefix定理.mdの外部数学定理としてのみ結論する。新機械refinement、全課題機械解決、実装証明とは主張しない。','',
 '## 正確な実行数と予算',
 f"証明試行は正確に{len(records)}回、逐次、各45秒上限、N1/M650m。停止処理で最大約0.04秒加算。証明器壁時計合計{audit['prover_wall_seconds']:.3f}秒。timeoutは{audit['timeouts']}件。版・ヘルプ取得および構文／ハッシュ検査は試行数外。",'',
 '|試行|秒|終了|状態|','|---|---:|---:|---|']
 for r in records:
  ver=[n for n,mode,s in r['statuses'] if s.startswith('verified')]
  state='45秒timeout、完成proofなし' if r['timeout'] else f"verified {len(ver)}件"
  if r['label']=='08-linked-induction-I':state+='、honest_threeと全被覆／順序は未完'
  if r['label'].startswith(('05-','06-')):state+='、未選択の全被覆／順序は未完'
  lines.append(f"|{r['label']}|{r['elapsed_seconds']:.3f}|{r['returncode']}|{state}|")
 lines += ['', '## 閉鎖した成果',
 '- 第02／04：発行側限定のissued_unique、issued_nonzero、issued_outgoing_unique、issued_edge_order、issued_predecessorの5件。sourcesも受理側補題も存在しない。規則・restrictionは元モデルと一致。',
 '- 第09／10：旧13補題の順序を維持し、issued_predecessor、prefix_predecessor、one_issued_per_time、one_installed_per_timeを追加した各17件。16件はall-traces、honest_threeはexists-trace。全17件を同一実行で選択・閉鎖、proofにsorry/admitなし。発行前駆は8手、直前prefixは2手。',
 '- 成功モデルはsuccess/linked-closed17.spthy、success/succ-closed17.spthy。対応proofはruns/09-linked-clean/proof.spthy、runs/10-succ-clean/proof.spthy。',
 '', '## 未完・不採用',
 '- prefix_all_earlier：受理辺に対応するIssuedより早いすべてのIssuedが、同じ全成分／内容で先にInstalled。未閉鎖。',
 '- prefix_order_exact：対応する発行時刻と受理時刻の厳密順序の同値。未閉鎖。',
 '- 第01／03はs/bound18でtimeout。第07はI/bound12でtimeout。第08はI/bound12で全被覆112手・順序203手がanalysis incomplete。反例の完成出力はない。不成立の判定ではない。',
 '- 第05／06の未選択2件はanalysis incompleteであり、不成立でも探索完了でもない。第08のhonest_three未完は他実行の到達性成功を覆すものではない。第08は全体成功として不採用。',
 '- 未完2件にreuseを付けず、成功モデルから完全除去。タイムアウトや不完全proofからのpartial採用なし。boundは証明探索深さであり、有限セッション安全性検査ではない。',
 '', '## 依存と原本保全',
 '- 全モデルの最初のlemma前のprefixが元モデルとバイト一致。Init/Publish/Install、builtins、Eq/Once restriction、観測actionを保持。新restriction・ghost・新ガードなし。旧13補題の式／属性／順序を保持。',
 '- source2件は成功実行で両方選択・閉鎖した。sources単独選択の結果を独立性根拠に使っていない。source群の前処理相互利用可能性を隠さず、依存は保守的包みとして記録。動的最小依存グラフやsource個別非依存は未検査。',
 '- evidence/dependencies.jsonに先行reuseとsources群を記録。全依存が同一成功実行でclosed。発行Cの独立性は別のsourcesなし発行側限定モデルで確認。',
 '- 指定6原本および2バイナリを前後SHA256照合し全件一致。原稿・スキルにはアクセス／変更なし。本人author-eq-collection-20261106.zipは未読・未変更。',
 '- 全作成物は指定proof配下。evidenceにmanifest、版、diff、規則保全、依存、最終監査。runsにcmd、stdout/stderr、UTC/JST、入力／proof hash、終了状態を保存。第01〜06はtraces JSON出力を要求しておらず、それを捏造補充していない。',
 '', '## 数学的限定結論',
 '発行F1〜F5と整形式から有限発行鎖C、さらにC+A+P+Uから内容一致の完全prefixを外部数学証明した。全被覆と順序はこの数学定理の帰結。Tamarinの直接prefix証明・リストrefinement・モデル間全項同型ではない。詳細は数学prefix定理.md。',
 '', '## 本人用収集',
 'success/author_once.pyを1回呼ぶと固定hashの2モデルを逐次実行し新規ZIPへ収集する。期待17query／hashはコード内固定、バイナリhashも前後収集、既存上書き禁止。実行案内はsuccess/実行案内.md。runnerはAST構文と固定値一致を検査したが追加の証明実行は行っていない（10回上限保持）。本人環境の結果は未確認。',
 '', '## 成果物',
 '- OMS-P3-FullPrefix-evidence.zip：全記録、モデル、proof、数学定理、runner。',
 '- author-fullprefix-two-models.zip：本人向け成功2モデル・固定期待値・runner・案内。',
 '']
 (ROOT/'結果.md').write_text('\n'.join(lines))
 # Record complete package input hashes, excluding archives and caches.
 files=[p for p in ROOT.rglob('*') if p.is_file() and p.suffix!='.zip' and '__pycache__' not in p.parts and p.name!='artifact-hashes.json']
 dump(ROOT/'evidence/artifact-hashes.json',{str(p.relative_to(ROOT)):sha(p) for p in files})
 with zipfile.ZipFile(ROOT/'author-fullprefix-two-models.zip','x',zipfile.ZIP_DEFLATED) as z:
  for p in sorted((ROOT/'success').iterdir()):
   if p.is_file():z.write(p,'author-fullprefix/'+p.name)
 with zipfile.ZipFile(ROOT/'OMS-P3-FullPrefix-evidence.zip','x',zipfile.ZIP_DEFLATED) as z:
  for p in sorted(ROOT.rglob('*')):
   if p.is_file() and p.suffix!='.zip' and '__pycache__' not in p.parts:z.write(p,'proof/'+str(p.relative_to(ROOT)))
 for n in ['author-fullprefix-two-models.zip','OMS-P3-FullPrefix-evidence.zip']:
  p=ROOT/n
  with zipfile.ZipFile(p) as z:assert z.testzip() is None
  print(n,p.stat().st_size,sha(p))
 print('Run count:',len(records),'Runner AST/constants: OK; no additional prover invocation')
if __name__=='__main__':main()
