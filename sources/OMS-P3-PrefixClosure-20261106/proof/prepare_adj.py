from research import *
for k in ['linked','succ']:
 base=OLD/f'success/{k}-closed17.spthy'; s=base.read_text(); prefix,ls=split(s)
 # Do not export existential LAST: it generates an unbounded predecessor pool.
 # Adjacent property proved directly, with all original 17 in unchanged order.
 text=prefix+''.join('lemma '+n+t+'\n' for n,t in ls)+ADJ+ALL+ORDER+'\nend\n'
 model(k+'-full-adj.spthy',text,base)
