from run_completion import ROOT,TM,run
for lemma in ['issued_unique','authenticated_predecessor','honest_three']:
 label='linked-target-'+lemma
 d=ROOT/'runs'/label
 run(label,[TM,'--prove='+lemma,ROOT/'models/p3_linked_tokens.spthy',
 '--output='+str(d/'proof.spthy'),'--output-json='+str(d/'traces.json'),
 '+RTS','-N1','-M900m','-RTS'],60)
