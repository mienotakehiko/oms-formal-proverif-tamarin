from research import *
H=['hwm_key_origin','authenticated_predecessor','installed_nonzero','no_reinstall','installed_predecessor','issued_predecessor','prefix_predecessor']
def bs(k):
 proof=(R/'runs/01-linked-BS/proof.spthy').read_text() if k=='linked' else None
 if proof:
  return '\n'.join(hide('lemma '+n+b,H).replace('[use_induction', '[reuse,use_induction').replace('[use_induction', '[reuse,use_induction') for n,b in blocks(proof) if n in ['issued_zero_first','issued_step_cut'])
 return hide(B.replace('[use_induction]','[reuse,use_induction]'),H)+hide(S.replace('[use_induction]','[reuse,use_induction]'),H)
STEP='''lemma prefix_step [reuse]:
 "All p a b c #i #u. Installed(p,a,b,c)@i & Issued(p,a,b,c)@u ==> (a='zero' | (Ex x d #w #k. Issued(p,x,a,d)@w & Installed(p,x,a,d)@k & #w<#u & #w<#k & #k<#i))"
'''
if __name__=='__main__':
 mode=sys.argv[1];k=sys.argv[2]
 if mode=='G': make(k,'G-BS',bs(k)+hide(G,['hwm_key_origin','installed_predecessor']))
 if mode=='step':make(k,'step',bs(k)+hide(STEP,['issued_predecessor','prefix_predecessor','hwm_key_origin']))
 if mode=='clean':
  approved=R/('runs/04-linked-GO/record.json' if k=='linked' else 'runs/05-succ-GO/record.json')
  assert json.loads(approved.read_text())['all_closed']
  ho=['hwm_key_origin','authenticated_predecessor','installed_predecessor','issued_predecessor','prefix_predecessor','issued_zero_first','issued_step_cut']
  extra=hide(B.replace('[use_induction]','[reuse,use_induction]'),H)+hide(S.replace('[use_induction]','[reuse,use_induction]'),H)
  extra+=hide(G.replace('[use_induction]','[reuse,use_induction]'),['hwm_key_origin','installed_predecessor'])+hide(O,ho)
  make(k,'final-clean',extra,replay=False)
