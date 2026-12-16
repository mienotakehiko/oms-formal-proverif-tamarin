from research import *
for k in ['linked','succ']:
 base=OLD/f'models/{k}-issuer.spthy'; prefix,ls=split(base.read_text())
 text=prefix+''.join('lemma '+n+t+'\n' for n,t in ls if n!='issued_predecessor')+ADJ+'\nend\n'
 model(k+'-issuer-adj.spthy',text,base)
