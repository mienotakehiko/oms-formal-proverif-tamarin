from research import *
base=OLD/'success/linked-closed17.spthy'; s=base.read_text(); prefix,ls=split(s)
# Original package unchanged; suppress known generative old lemmas for new issuer proof.
hide=','.join('hide_lemma='+n for n in ['issued_predecessor','authenticated_predecessor','installed_predecessor','prefix_predecessor','hwm_key_origin'])
last=LAST.replace('[reuse,use_induction]',f'[reuse,use_induction,{hide}]')
adj=ADJ.replace('[reuse,use_induction]',f'[reuse,use_induction,{hide}]')
allp=ALL.replace('[use_induction]','[use_induction,hide_lemma=issued_immediate_predecessor_last,hide_lemma=issued_predecessor,hide_lemma=installed_predecessor]')
text=prefix+''.join('lemma '+n+t+'\n' for n,t in ls)+last+adj+allp+ORDER+'\nend\n'
model('linked-scoped.spthy',text,base)
