#!/usr/bin/env python3
from run_completion import ROOT, TM, run
for lemma in ['honest_three','authenticated_predecessor','state_origin','no_revisit','no_reinstall']:
 label='p3-target-'+lemma
 d=ROOT/'runs'/label
 run(label,[TM,'--prove='+lemma,ROOT/'models/p3_chain_highwater.spthy',
 '--output='+str(d/'proof.spthy'),'--output-json='+str(d/'traces.json'),
 '+RTS','-N1','-M900m','-RTS'],60)
