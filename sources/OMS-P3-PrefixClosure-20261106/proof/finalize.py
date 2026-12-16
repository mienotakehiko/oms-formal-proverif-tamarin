from research import *
import zipfile
records=[json.loads(p.read_text()) for p in sorted((ROOT/'runs').glob('*/record.json'))]
assert len(records)==8
manifest=json.loads((ROOT/'evidence/original-manifest.json').read_text())
checks=[dict(f,after_sha256=sha(f['path']),unchanged=sha(f['path'])==f['sha256']) for f in manifest['files']]
assert all(f['unchanged'] for f in checks)
pres=[]; deps={}
for p in sorted((ROOT/'models').glob('*.spthy')):
 k=p.name.split('-')[0]; s=p.read_text(); prefix,ls=split(s)
 base=OLD/f'success/{k}-closed17.spthy'; bp,bl=split(base.read_text())
 names=[n for n,t in ls]; oldnames=[n for n,t in bl]
 pres.append({'model':str(p.relative_to(ROOT)),'rules_restrictions_actions_byte_equal':prefix==bp,'all_old17_present':all(n in names for n in oldnames),'old17_order_preserved':[n for n in names if n in oldnames]==oldnames,'old17_text_equal':all(any(n==nn and t.strip()==tt.strip() for nn,tt in ls) for n,t in bl)})
 available=[]; dd=[]
 for n,t in ls:
  dd.append({'lemma':n,'available_prior_reuse':available.copy(),'hidden':re.findall(r'hide_lemma\s*=\s*(\w+)',t),'sources_group':[nn for nn,tt in ls if '[sources]' in tt]})
  if re.search(r'\[[^\]]*\breuse\b',t): available.append(n)
 deps[p.name]=dd
assert all(p['rules_restrictions_actions_byte_equal'] for p in pres)
adopted=[]
for r in records:
 if r['all_closed']:
  name=r['model']; (ROOT/'success'/name).write_bytes((ROOT/'models'/name).read_bytes())
  (ROOT/'success'/(name[:-6]+'-proof.spthy')).write_bytes((ROOT/'runs'/r['label']/'proof.spthy').read_bytes())
  adopted.append({'run':r['label'],'model':name,'queries':r['expected'],'sources':[],'all_prior_dependencies_closed_in_same_run':True,'minimal_dynamic_dependencies_claimed':False})
dump(ROOT/'evidence/dependencies.json',{'conservative_available_reuse_not_minimal_dynamic_graph':deps,'adopted':adopted,'no_incomplete_run_adopted':True,'warning':'第04の未閉鎖reuseを含む候補は全体不採用。探索時に未閉鎖補題を下流で利用し得たため、その下流を証拠として扱わない。'})
dump(ROOT/'evidence/rule-preservation.json',pres)
dump(ROOT/'evidence/run-summary.json',records)
dump(ROOT/'evidence/final-audit.json',{'end':stamp(),'source_checks':checks,'run_count':8,'prover_elapsed_seconds':sum(r['elapsed_seconds'] for r in records),'start_to_last_end_seconds':datetime.datetime.fromisoformat(records[-1]['end']['UTC']).timestamp()-datetime.datetime.fromisoformat(records[0]['start']['UTC']).timestamp(),'allqueries_every_run':all(r['queries']=='ALL' for r in records),'adopted_runs':[r['run'] for r in adopted],'counterexample_completed':False,'full_prefix_direct_closed':False,'order_direct_closed':False,'new_author_runner':False,'source_individual_independence_claimed':False})
rows=[]
for r in records:
 status='全6件閉鎖' if r['all_closed'] else ('45秒timeout、完成proofなし' if r['timeout'] else ('650MB heap exhausted、完成proofなし' if r['returncode']==251 else '16件verified、4件analysis incomplete、全体不採用'))
 rows.append(f"|{r['label']}|{r['elapsed_seconds']:.3f}|{r['returncode']}|{status}|")
text='''# 完全prefix直接機械化：継続実行結果

## 結論と証拠境界
新規closed：linked/succとも、発行側のみの6補題を同一実行で全選択・閉鎖。新しい issued_immediate_predecessor_last は各17手、adjacent_issue_no_between は各3手。残る4件は issued_unique / issued_nonzero / issued_outgoing_unique / issued_edge_order。sources、受理側補題、未閉鎖補題の再利用はこの成功包みに存在しない。Install規則を削除したモデルではなく、元の全規則とEq/Onceを保持し、証明補題集合だけを発行側に限定した。

unfinished：prefix_all_earlier / prefix_order_exact は両モデルとも新たな直接閉鎖なし。完全prefixを直接機械証明済みとは主張しない。従前の各17件閉鎖は既存証拠として保持し、この継続実行で再確立したとは記さない。反例：完成反例出力なし。探索未完・資源不足は不成立判定ではない。

## 正確な実行数
証明試行は正確に8回。全件ALL queries、逐次、各45秒上限、+RTS -N1 -M650m -RTS。同条件延長なし。第06は停止処理分を含め45秒を約0.079秒超過した。版取得・静的処理は証明試行数外。

|試行|秒|終了コード|結果|
|---|---:|---:|---|
'''+ '\n'.join(rows)+f'''

証明器壁時計合計 {sum(r['elapsed_seconds'] for r in records):.3f} 秒。初回開始から最終終了まで {datetime.datetime.fromisoformat(records[-1]['end']['UTC']).timestamp()-datetime.datetime.fromisoformat(records[0]['start']['UTC']).timestamp():.3f} 秒（10分以内）。各UTC/JST、全コマンド、入力・proof・binary SHA256はruns各record/cmdに保存。

## 成功成果
- success/linked-issuer-last.spthy と linked-issuer-last-proof.spthy（第01）。
- success/succ-issuer-last.spthy と succ-issuer-last-proof.spthy（第05）。
- 両方sorry/admitなし、6/6 verified、全先行reuseも同一実行でclosed。
- 発行補題の最小動的依存は主張しない。利用可能な先行reuseの保守的閉包をevidence/dependencies.jsonへ記録。

## 失敗の整理と禁止境界
第02/03/07/08はHeap exhausted（650MB上限）をstderrで確認。第06は45秒timeoutで完成proofなし。第04は16件verifiedだが、honest_three・隣接性・全被覆・順序がanalysis incompleteでsorryを含む。第04の未閉鎖隣接性にreuseがあり、探索上は下流へ利用され得た。これは要求する「未証明reuse禁止」を満たす採用成果ではないため、第04全体と全下流を不採用とする。未完補題からclosedを主張しない。失敗候補は再現記録としてのみmodels/runsに残し、successへ入れていない。

第01/05で閉じた強い存在前駆を完全モデルへ広域reuseすると、前駆存在の展開が増殖する構成になった。発行側単独成功は、同じ補題を別のreuse環境へ置いた全モデルの成功を意味しない。proof本文の移植、hide_lemmaの限定、zero境界候補もこの予算内で完全閉鎖に至らなかった。新しい本人用modelrunnerは作成・配布していない。本人へ反復実行を依頼しない。

## 数学との境界
完全prefixは既存「数学prefix定理.md」「mapping/厳密証明.md」による外部数学の結論としてのみ保持。今回の隣接性閉鎖はその一部を強化するが、全被覆・順序の直接機械化を代替しない。新規の機械refinement、fresh/succ全項同型、実装適合、クラッシュ耐性は主張しない。

## 保全と出力
指定入力（候補全6モデル、成功2モデル、結果、数学定理、実名globで確認した第08proof、mapping厳密手証明）および2バイナリの前後SHA256は全14件一致。規則・action・builtins・Eq/Onceは全候補で最初のlemma以前をバイト比較し保持。旧17のテキスト／順序／属性の保持状況はrule-preservation.jsonに個別記録（探索のhide属性変更候補はその差を隠さない）。原稿・スキル変更なし。本人17添付・本人収集物には触れていない。proverは逐次のみ、独立担当の追加起動なし。

全出力は /home/user/workspace/OMS-P3-PrefixClosure-20261106/proof/ 内のみ。evidenceにhash・diff・保全・依存・監査、runsに8回の全記録、successに全閉鎖2包み。ZIPはこれらをまとめた監査用であり、完全prefix成功モデルの配布ではない。同条件失敗の再延長は推奨しない。
'''
(ROOT/'結果.md').write_text(text)
dump(ROOT/'evidence/artifact-hashes.json',[{'path':str(p.relative_to(ROOT)),'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(ROOT.rglob('*')) if p.is_file() and p.suffix!='.zip' and p.name!='artifact-hashes.json'])
out=ROOT/'OMS-P3-PrefixClosure-evidence.zip'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(ROOT.rglob('*')):
  if p.is_file() and p!=out: z.write(p,p.relative_to(ROOT))
with zipfile.ZipFile(out) as z: assert z.testzip() is None
print(json.dumps({'zip':str(out),'sha256':sha(out),'bytes':out.stat().st_size,'sources_unchanged':len(checks),'runs':len(records),'adopted':len(adopted)},ensure_ascii=False))
