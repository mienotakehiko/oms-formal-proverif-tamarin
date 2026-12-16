from research import *
for k in ['linked','succ']:
 base=OLD/f'success/{k}-closed17.spthy'; s=base.read_text(); prefix,ls=split(s)
 # Strong issuer lemma before all old lemmas: no prior reusable receiver lemma.
 text=prefix+''.join('lemma '+n+t+'\n'+(LAST+ADJ if n=='issued_edge_order' else '') for n,t in ls)+ALL+ORDER+'\nend\n'
 model(k+'-full-ordered.spthy',text,base)
