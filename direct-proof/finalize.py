from research import *
import shutil
def formula(b):return re.search(r'"(.*?)"',b,re.S).group(1)
def attrs(b):
 head=b[:b.index(':')]
 return [a.strip() for a in re.search(r'\[(.*?)\]',head,re.S).group(1).split(',')] if '[' in head else []
def no_comments(s):return re.sub(r'//[^\n]*','',re.sub(r'/\*.*?\*/','',s,flags=re.S))
records=[json.loads(p.read_text()) for p in sorted((R/'runs').glob('*/record.json'))]
assert len(records)==7 and all(r['all_closed'] for r in records)
source=json.loads((R/'evidence/source-manifest.json').read_text())
preservation=[dict(x,current_sha256=sha(x['path']),unchanged=sha(x['path'])==x['sha256']) for x in source]
assert all(x['unchanged'] for x in preservation)
dump(R/'evidence/source-preservation.json',preservation)
audits={};deps={}; finals={}
for k,label in [('linked','06-linked-final-clean'),('succ','07-succ-final-clean')]:
 rec=next(x for x in records if x['label']==label);p=pathlib.Path(rec['input']);text=p.read_text();src=(R/f'inputs/{k}-closed17.spthy').read_text()
 prefix=src[:src.index('lemma ')];assert prefix==text[:text.index('lemma ')]
 old=blocks(src);new=blocks(text);assert new[:17]==old
 assert len(new)==21 and len([s for s in rec['statuses'] if s[1]=='all-traces'])==20
 raw=no_comments(text);assert not re.search(r'\b(sorry|admit|solve|simplify|qed|SOLVED)\b',raw)
 pf=R/f'runs/{label}/proof.spthy';pt=pf.read_text();pbs=blocks(pt)
 assert len(pbs)==21 and 'All wellformedness checks were successful.' in pt
 assert not re.search(r'\b(sorry|admit)\b',no_comments(pt))
 assert all('verified' in s[2] for s in rec['statuses'])
 sources=[n for n,b in new if 'sources' in attrs(b)];prior=[]; entries=[]
 for n,b in new:
  at=attrs(b);hidden=[a.split('=',1)[1] for a in at if a.startswith('hide_lemma=')]
  eligible=[q for q in prior if q not in hidden]
  assert n not in eligible
  entries.append({'lemma':n,'status':'closed','sources_bundle':sources,'eligible_preceding_reuse':eligible,'hidden':hidden,'induction_hypothesis':'strict-shorter-trace' if 'use_induction' in at else None,'all_dependencies_closed_in_same_run':True})
  if 'reuse' in at:prior.append(n)
 deps[k]={'kind':'conservative availability, not dynamic-minimal dependency graph','source_note':'key_secret/signature_originはsources前処理の同一閉鎖包み。両方を同一ALL実行で確認。sources群内部の最小非循環依存は主張しない。G/Oはsourcesではなく、後続補題から先行補題へのreuseなし。','entries':entries}
 audits[k]={'rules_actions_builtins_restrictions_unchanged':True,'rule_prefix_sha256':hashlib.sha256(prefix.encode()).hexdigest(),'original_17_text_order_attributes_unchanged':True,'original_16_safety_closed':True,'honest_three_same_content_closed':True,'clean_input_contains_no_proof_script':True,'all_21_closed_in_one_run':True,'all_wellformedness_checks_successful':True,'proof_markers_absent':['sorry','admit'],'proof_sha256':sha(pf),'model_sha256':sha(p),'g_formula':formula(new[-2][1]),'o_formula':formula(new[-1][1]),'uninstalled_suffix_excluded':False}
 finals[k]={'status':'success','G':'closed','O':'closed','run':label,'queries':21,'old_safety':16,'same_content_three_updates_exists':'closed','model_sha256':sha(p),'proof_sha256':sha(pf),'rule_prefix_sha256':audits[k]['rule_prefix_sha256'],'elapsed_seconds':rec['elapsed_seconds'],'G_steps':17,'O_steps':12,'command':rec['command']}
dump(R/'evidence/rule-and-proof-audit.json',audits);dump(R/'evidence/dependencies.json',deps)
(R/'binaries').mkdir(exist_ok=True)
for tool in [T,M]:
 dest=R/'binaries'/tool.name;shutil.copy2(tool,dest);assert sha(dest)==sha(tool)
dump(R/'evidence/binaries.json',[{'source':str(p),'snapshot':'binaries/'+p.name,'sha256':sha(p)} for p in [T,M]])
cfg=json.loads((R/'evidence/config.json').read_text());elapsed=time.time()-cfg['start_epoch'];wall=sum(x['elapsed_seconds'] for x in records)
assert len(records)<=10 and elapsed<1200 and all(x['elapsed_seconds']<60 for x in records)
status={'schema_version':1,'task':'OMS-P3-Direct-20261106','status':'success','classification':{'success':True,'unfinished':False,'counterexample':False},'models':finals,'trials_total':7,'trials_success':7,'trials_failed':0,'timeouts':0,'proof_wall_seconds_total':wall,'elapsed_since_input_freeze_seconds':elapsed,'budget':{'maximum_trials':10,'maximum_trial_seconds':60,'maximum_heap_mb':600,'rts':['-N1','-M600m'],'sequential':True},'G_before_O_confirmed':True,'old_inputs_and_binaries_unchanged':True,'manuscript_modified':False,'uninstalled_suffix_allowed':True,'evidence_published':False,'author_rerun_requested':False,'dependencies_file':'evidence/dependencies.json','audit_file':'evidence/rule-and-proof-audit.json','runs':records,'limitations':['限定モデルの有限トレースにおけるG/O。実装適合・クラッシュ/reset・フォーク・鍵侵害・fresh/succ全項同型は主張しない。','依存は保守的利用可能性一覧。動的最小依存グラフではない。sources2件は同一実行の閉鎖包みとして扱う。','600MBはGHC heap上限でありOSプロセス全体またはMaudeを含む総RSS上限とは同一ではない。RSSピークは未計測。']}
dump(R/'status.json',status)
rows='\n'.join(f"|{x['label']}|{x['elapsed_seconds']:.3f}|{len(x['statuses'])}/{len(x['expected'])}|成功・全閉鎖|" for x in records)
report=f'''# P3 G→O直接機械化報告

## 判定
**成功。fresh/linkedとpublic succを別々に、G（全先行発行辺の全4成分一致導入）およびO（発行順と導入順の厳密一致）をTamarinで直接閉鎖した。**
未完ではなく、反例ではない。終了コード0だけで判定せず、同一ALL選択実行の21/21 verified、全proofの存在、sorry/admit不在、整形式検査成功を確認した。

|対象|最終実行|旧安全性|同内容3更新exists|B|S|G|O|秒|
|---|---|---:|---|---|---|---|---|---:|
|fresh/linked|06-linked-final-clean|16/16|closed|4手|9手|17手|12手|{finals['linked']['elapsed_seconds']:.3f}|
|public succ|07-succ-final-clean|16/16|closed|3手|9手|17手|12手|{finals['succ']['elapsed_seconds']:.3f}|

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
{rows}

証明試行は正確に7回（上限10回）、失敗0回、時間切れ0回、完成反例0件。証明器壁時計合計{wall:.3f}秒。入力固定から報告生成まで{elapsed:.3f}秒。早期成功したため20分まで引き延ばしていない。すべて逐次、+RTS -N1 -M600m -RTS、各60秒未満。外部監督は59秒で専用process groupへTERM、必要時のみ同groupへKILLの設計だが、今回は停止処理を使用しなかった。pkillなし。他タスクの停止なし。600MBはheap上限であり総RSSを意味せず、RSSピークは未計測。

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
'''
(R/'report.md').write_text(report)
artifact=[{'path':str(p.relative_to(R)),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(R.rglob('*')) if p.is_file() and '__pycache__' not in str(p) and p.name!='artifact-manifest.json']
dump(R/'evidence/artifact-manifest.json',artifact)
print(json.dumps({'status':'success','trials':7,'total_proof_seconds':wall,'elapsed_seconds':elapsed,'audit_models':list(audits),'files':len(artifact)},ensure_ascii=False,indent=2))
