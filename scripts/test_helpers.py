#!/usr/bin/env python3
"""Helper regression tests using saved transcripts and fake processes, no prover run."""
import contextlib, hashlib, importlib.util, io, json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
def load(name):
    spec=importlib.util.spec_from_file_location(name, ROOT/'scripts'/f'{name}.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
class Helpers(unittest.TestCase):
    def test_checker_saved_transcript_positive_and_negative(self):
        m=load('check_direct_results')
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)
            for key,run in [('linked','06-linked-final-clean'),('succ','07-succ-final-clean')]:
                source=ROOT/'direct-proof/runs'/run; dest=out/key;dest.mkdir()
                for name in ['stdout.txt','stderr.txt','proof.spthy']:shutil.copy2(source/name,dest/name)
                old=json.loads((source/'record.json').read_text())
                rec={'sha256':m.HASHES[key],'returncode':0,'timeout':False,'all21_closed':True,'statuses':old['statuses'],'proof_sha256':m.sha(dest/'proof.spthy'),'command':['tamarin-prover','--prove']}
                (dest/'record.json').write_text(json.dumps(rec))
            def check(code):
                with patch.object(sys,'argv',['checker','--out',str(out)]),contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit) as e:m.main()
                self.assertEqual(e.exception.code,code)
            check(0)
            p=out/'succ/proof.spthy';p.write_text(p.read_text()+'\nsorry\n');check(1)
    def test_baseline_dry_run_count(self):
        m=load('replay_baseline')
        with tempfile.TemporaryDirectory() as t,patch.object(sys,'argv',['baseline','--out',str(Path(t)/'new')]),contextlib.redirect_stdout(io.StringIO()) as out:
            m.main();self.assertEqual(json.loads(out.getvalue())['formal_invocations'],486)
        self.assertEqual(m.pvrows('RESULT event(x) is false.\n'),[('event(x)','ProVerif query','false')])
        self.assertEqual(m.tmrows(' x (all-traces): falsified - found trace (2 steps)\n'),[('x','all-traces','falsified')])
    def test_installer_rejects_unsafe_path(self):
        m=load('install_fixed_tools')
        with tempfile.TemporaryDirectory() as t,self.assertRaises(ValueError):m.safe(Path(t),'../outside')
    def test_environment_timeout_keeps_record(self):
        m=load('capture_environment')
        with tempfile.TemporaryDirectory() as t:
            binary=Path(t)/'fake';binary.write_bytes(b'not executable; mocked')
            out=Path(t)/'capture'
            with patch.object(sys,'argv',['capture','--tamarin',str(binary),'--maude',str(binary),'--out',str(out)]),patch.object(m.platform,'platform',return_value='mock-linux'),patch.object(m.subprocess,'run',side_effect=subprocess.TimeoutExpired('mock',30,output=b'partial')),contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit) as e:m.main()
            self.assertEqual(e.exception.code,1)
            self.assertTrue((out/'environment.json').is_file());self.assertEqual((out/'tamarin-version.txt').read_bytes(),b'partial')
    def test_baseline_fake_execution_control_flow(self):
        m=load('replay_baseline')
        first=sorted((ROOT/'sources/OMS-Reproduction-20261104/runs').glob('*/record.json'))
        first=next(p for p in first if sum(x.endswith(('.pv','.spthy')) for x in json.loads(p.read_text()).get('command',[]))==1)
        def fake(cmd,**kwargs):
            folder=Path(cmd[cmd.index('--out')+1]);folder.mkdir()
            (folder/'record.json').write_text(json.dumps({'exit_code':0,'timeout':False}))
            shutil.copy2(first.parent/'stdout.log',folder/'stdout.log');(folder/'stderr.log').write_text('')
            return subprocess.CompletedProcess(cmd,0,b'',b'')
        with tempfile.TemporaryDirectory() as t,patch.object(sys,'argv',['baseline','--first','1','--out',str(Path(t)/'out'),'--execute']),patch.object(m.subprocess,'run',side_effect=fake),contextlib.redirect_stdout(io.StringIO()):
            m.main();report=json.loads((Path(t)/'out/baseline-summary.json').read_text());self.assertTrue(report['passed'])
if __name__=='__main__':unittest.main()
