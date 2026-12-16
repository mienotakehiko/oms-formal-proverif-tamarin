from research import *
def proofblock(k,name):
 run='01-linked-issuer-last' if k=='linked' else '05-succ-issuer-last'
 s=(ROOT/f'runs/{run}/proof.spthy').read_text()
 return re.search(r'lemma '+name+r'\b.*?(?=\nlemma |\n/\* All wellformedness)',s,re.S).group(0)+'\n'
for k in ['linked','succ']:
 base=OLD/f'success/{k}-closed17.spthy'; prefix,ls=split(base.read_text())
 body=''
 for n,t in ls:
  # Issuer proofs replay in their proven dependency environment before sources.
  body+='lemma '+n+t+'\n'
 blocks=''.join(proofblock(k,n) for n in ['issued_unique','issued_nonzero','issued_outgoing_unique','issued_edge_order','issued_immediate_predecessor_last','adjacent_issue_no_between'])
 # Avoid duplicate names; keep original 17 order, place closed LAST/ADJ after edge_order.
 newbody=''
 for n,t in ls:
  newbody+='lemma '+n+t+'\n'
  if n=='issued_edge_order': newbody+=proofblock(k,'issued_immediate_predecessor_last')+proofblock(k,'adjacent_issue_no_between')
 # Hide the generative existential from all subsequent proofs, not its adjacent corollary.
 pos=newbody.index('lemma authenticated_predecessor')
 pre,post=newbody[:pos],newbody[pos:]
 def hide(m):
  attrs=m.group(2)
  return 'lemma '+m.group(1)+' ['+(attrs[1:-1]+',' if attrs else '')+'hide_lemma=issued_immediate_predecessor_last]:'
 post=re.sub(r'lemma (\w+)(?:\s*(\[[^\]]*\]))?:',hide,post)
 extra=ALL.replace('[use_induction]','[use_induction,hide_lemma=issued_immediate_predecessor_last,hide_lemma=issued_predecessor]')
 model(k+'-replay-hidden.spthy',prefix+pre+post+extra+ORDER+'\nend\n',base)
