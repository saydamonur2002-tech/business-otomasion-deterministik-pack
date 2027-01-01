"""Actual new entry/worker regression tests: no old matching or validator call."""
import copy
import contextlib
import io
import json
import runpy
import subprocess
import sys
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from . import coordinator as c
from .anti_jepa import expected, expose, synthetic
from .workflow import DEPENDENCIES, DEFAULT_MEMORY, Memory, define, request
import otomasyon_betigi
import mcp_server

ROOT = Path(__file__).resolve().parents[1]


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tasks = c.catalog_index()
        self.records = json.loads(DEFAULT_MEMORY.read_text())
        self.memory = Memory(self.tasks, self.records)
        self.goals = ['data.12', 'economics.03']
        self.reference = synthetic(7101)

    def test_training_and_holdout(self):
        memory, results = expose()
        self.assertEqual(memory.export(), self.records)
        self.assertEqual((results['training_inputs'],results['held_out_inputs'],results['correct']), (240,120,360))
        self.assertEqual(results['parts_executed'],1080)
        self.assertEqual(len(memory.methods),15)

    def test_benchmark_count_limits(self):
        for count in (100000, 1000000, 1000001):
            with self.subTest(count=count), \
                 patch.object(sys, 'argv', ['benchmark_workflow', '--mode', 'entry', '--count', str(count)]), \
                 patch('cloud_automation.anti_jepa.synthetic', side_effect=RuntimeError('accepted count')), \
                 contextlib.redirect_stderr(io.StringIO()):
                if count <= 1000000:
                    with self.assertRaisesRegex(RuntimeError, 'accepted count'):
                        runpy.run_module('cloud_automation.benchmark_workflow', run_name='__main__')
                else:
                    with self.assertRaises(SystemExit) as exc:
                        runpy.run_module('cloud_automation.benchmark_workflow', run_name='__main__')
                    self.assertEqual(exc.exception.code, 2)

    def test_definition_only_does_not_execute(self):
        with patch.object(c,'dispatch',side_effect=AssertionError('unexpected execution')):
            result = otomasyon_betigi.calistir({'task_ids': self.goals})
        self.assertFalse(result['result']['executed'])
        self.assertNotIn('vector',result['result'])
        self.assertEqual(result['result']['method']['layers'],[['data.05'],['database.03'],['data.12','economics.03']])

    def test_all_106_catalog_ids(self):
        done = blocked = 0
        for task_id in self.tasks:
            if task_id in DEPENDENCIES:
                out = self.memory.run([task_id], self.reference)
                self.assertEqual(out['vector'],expected(self.reference,[task_id]))
                done += 1
            else:
                with patch.object(c,'dispatch',side_effect=AssertionError('blocked task executed')):
                    with self.assertRaisesRegex(ValueError,'BLOCKED_NO_EXECUTOR'):
                        self.memory.run([task_id],self.reference)
                blocked += 1
        self.assertEqual((done,blocked),(4,102))

    def test_actual_cli_entry_without_matcher_or_validator(self):
        # Start a fresh Python process, exercise entry, and verify matcher didn't load.
        code = """import json,sys,otomasyon_betigi as o
from unittest.mock import patch
from cloud_automation import coordinator as c
from cloud_automation.anti_jepa import synthetic
with patch.object(c,'run_public_delivery',side_effect=AssertionError('legacy validator')):
    out=o.calistir({'task_ids':['data.12','economics.03'],'reference':synthetic(7101)})
assert 'eslestirici_mini_app' not in sys.modules
print(json.dumps(out))
"""
        p = subprocess.run([sys.executable,'-B','-c',code],cwd=ROOT,capture_output=True,text=True,timeout=10)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout)['result']['vector'],expected(self.reference,self.goals))

    def test_real_cli_and_mcp(self):
        payload = {'task_ids': self.goals, 'reference': self.reference}
        p = subprocess.run([sys.executable,'-B','otomasyon_betigi.py','--stdin','--dogrula'],
                           cwd=ROOT,input=json.dumps(payload),text=True,capture_output=True,timeout=10)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        cli = json.loads(p.stdout)
        self.assertTrue(cli['dogrulama']['deterministik'])
        self.assertEqual(cli['result']['vector'],expected(self.reference,self.goals))
        messages = [{'jsonrpc':'2.0','id':1,'method':'tools/list'},
                    {'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':'otomasyon','arguments':payload}},
                    {'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'eslestir','arguments':{}}}]
        m = subprocess.run([sys.executable,'-B','mcp_server.py'],cwd=ROOT,
                           input='\n'.join(map(json.dumps,messages))+'\n',text=True,capture_output=True,timeout=10)
        self.assertEqual(m.returncode,0,m.stderr)
        a,b,d = map(json.loads,m.stdout.splitlines())
        self.assertEqual([t['name'] for t in a['result']['tools']],['otomasyon'])
        self.assertEqual(json.loads(b['result']['content'][0]['text'])['result'],cli['result'])
        self.assertEqual(d['error']['code'],-32602)

    def test_parallel_and_order(self):
        original = c.dispatch
        barrier = threading.Barrier(2)
        def dispatch(node,*args,**kwargs):
            if node in self.goals:
                barrier.wait(timeout=3)
            return original(node,*args,**kwargs)
        with patch.object(c,'dispatch',side_effect=dispatch):
            actual = self.memory.run(self.goals,self.reference)
        self.assertEqual(actual['vector'],expected(self.reference,self.goals))
        self.assertEqual(actual,self.memory.run(list(reversed(self.goals)),self.reference,parallel=False))

    def test_invalid_inputs_and_stale_method(self):
        for bad in [[],['fake'],['data.05','data.05'],['data.05',1],['compute.01']]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                self.memory.describe(bad)
        for field in ['schema_version','source_sha256']:
            m = copy.deepcopy(self.records)
            m[field] = 'bad'
            with self.assertRaises(ValueError):
                Memory(self.tasks,m)
        m = copy.deepcopy(self.records)
        m['methods'][0]['order'] = ['economics.03']
        with self.assertRaises(ValueError):
            Memory(self.tasks,m)
        empty = Memory(self.tasks)
        with self.assertRaisesRegex(ValueError,'BLOCKED_UNEXPOSED_METHOD'):
            empty.run(self.goals,self.reference)
        malformed = copy.deepcopy(self.reference)
        malformed['measurements'].pop()
        with self.assertRaises(ValueError):
            self.memory.run(self.goals,malformed)

    def test_memory_contains_only_methods(self):
        before = DEFAULT_MEMORY.read_bytes()
        self.memory.run(self.goals,self.reference)
        self.assertEqual(DEFAULT_MEMORY.read_bytes(),before)
        self.assertEqual(set(self.records),{'schema_version','source_sha256','methods'})
        for method in self.records['methods']:
            self.assertEqual(set(method),{'goals','order','layers','dependencies','bindings'})
        self.assertNotIn('synthetic',before.decode())

    def test_no_implicit_legacy(self):
        with self.assertRaises(ValueError):
            otomasyon_betigi.calistir(otomasyon_betigi.DEFAULT_REQUEST)
        r = mcp_server.handle_request({'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':'otomasyon','arguments':{'task_ids':['compute.01']}}})
        self.assertTrue(r['result']['isError'])


if __name__ == '__main__':
    unittest.main()
