from run_completion import ROOT,TM,run
d=ROOT/'runs/p3_linked_tokens'
run('p3_linked_tokens',[TM,'--prove',ROOT/'models/p3_linked_tokens.spthy',
 '--output='+str(d/'proof.spthy'),'--output-json='+str(d/'traces.json'),
 '+RTS','-N1','-M900m','-RTS'],90)
