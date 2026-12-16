from research import *
ZERO='''lemma issued_zero_first [reuse]:
 "All p b c x y d #v #u. Issued(p,'zero',b,c)@v & Issued(p,x,y,d)@u ==> not (#u<#v)"
'''
for k in ['linked','succ']:
 base=OLD/f'success/{k}-closed17.spthy'; s=base.read_text(); prefix,ls=split(s)
 oldrun='09-linked-clean' if k=='linked' else '10-succ-clean'
 proof=(OLD/f'runs/{oldrun}/proof.spthy').read_text()
 # Existing proofs retained, no changes to old formula/attributes/order.
 blocks=[]
 for n,t in ls:
  b=re.search(r'lemma '+n+r'\b.*?(?=\nlemma |\n/\* All wellformedness)',proof,re.S).group(0)
  blocks.append(b+'\n')
 # Put existential last after the existing package, then constrain downstream reuse.
 hidden='hide_lemma=issued_immediate_predecessor_last'
 extra=LAST+ADJ+ZERO+ALL.replace('[use_induction]',f'[use_induction,{hidden},hide_lemma=issued_predecessor,hide_lemma=installed_predecessor]')+ORDER.replace('prefix_order_exact:',f'prefix_order_exact [{hidden}]:')
 model(k+'-final-cut.spthy',prefix+''.join(blocks)+extra+'\nend\n',base)
