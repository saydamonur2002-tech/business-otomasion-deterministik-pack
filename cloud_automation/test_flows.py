"""End-to-end tests for user-authored workflows and persisted ANTİ-JEPA methods."""
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from . import contracts, coordinator as c, flows, workflow as w
from .flow_cli import read
import mcp_server

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / 'examples' / 'akis'


def step(name, task='data.06', source='input', **kw):
    return {'id': name, 'task_id': task, 'from': source, **kw}


def graph(*steps, kind='pairs'):
    return {'version': 1, 'input': kind, 'steps': list(steps)}


class UserFlows(unittest.TestCase):
    def setUp(self):
        self.spec = read(EX / 'filtre.json')
        self.data = read(EX / 'veri.json')
        self.expected = read(EX / 'beklenen.json')
        self.ref = c.read_reference(c.DEFAULT_REFERENCE)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / 'memory.json'

    def test_catalog_and_plan_without_work(self):
        catalog = contracts.catalog()
        self.assertEqual(len(catalog), 106)
        self.assertEqual({r['task_id'] for r in catalog}, set(c.catalog_index()))
        self.assertEqual(len({r['domain'] for r in catalog}), 11)
        self.assertEqual(len({r['group'] for r in catalog}), 36)
        with patch.object(c, 'dispatch', side_effect=AssertionError('unexpected execution')):
            for task in c.catalog_index():
                result = flows.plan(graph(step('x', task), kind='reference'))
                self.assertFalse(result['executed'])
                self.assertIn('x', result['method']['bindings'])

    def test_original_memory_is_not_bypassed_or_changed(self):
        before = contracts.MEMORY.read_bytes()
        with self.assertRaisesRegex(ValueError, 'BLOCKED_UNEXPOSED_METHOD'):
            w.request({'profile': 'local', 'task_ids': ['data.06', 'data.11']})
        result = flows.run(self.spec, self.data, expected=self.expected, save=self.file)
        self.assertTrue(result['saved'])
        self.assertEqual(contracts.MEMORY.read_bytes(), before)
        self.assertEqual(result['vector'][1]['output'], self.expected['csv'])

    def test_real_data_edge_and_repeated_task_id(self):
        spec = graph(step('last', 'data.11', 'b'), step('b', 'data.04', 'a'),
                     step('a', 'data.04'))
        result = flows.run(spec, [[1, 2]])
        self.assertEqual(result['method']['order'], ['a', 'b', 'last'])
        self.assertEqual(result['vector'][-1]['output'], '1,2000000\r\n')

    def test_all_pair_operators_and_empty_set(self):
        tasks = [step('a' + str(i), t) for i, t in enumerate(contracts.PAIR_TASKS)]
        r = flows.run(graph(*tasks), [[80, 3], [1, 7]])
        self.assertTrue(r['verified'], r)
        empty = flows.run(graph(*tasks), [])
        failed = [s for s in empty['vector'] if s['status'] != 'PASS']
        self.assertEqual([s['task_id'] for s in failed], ['database.09'])
        self.assertIn('at least one row', failed[0]['error'])
        self.assertFalse(flows.run(self.spec, [[3, 8]])['verified'])

    def test_pilot_feeds_local_without_implicit_cast(self):
        spec = graph(step('validate', 'data.05'), step('sql', 'database.03', 'validate'),
                     step('energy', 'economics.03', 'sql'), step('report', 'data.12', 'sql'),
                     step('rows', 'data.02', 'sql'), step('csv', 'data.11', 'rows'),
                     kind='reference')
        r = flows.run(spec, self.ref)
        self.assertTrue(r['verified'], r)
        by_name = {x['id']: x['output'] for x in r['vector']}
        self.assertEqual(by_name['energy'][0]['joules_per_60s'], 7740)
        self.assertEqual(len(by_name['csv'].splitlines()), 11)

    def test_parallel_branches_and_order_only_join(self):
        spec = read(EX / 'dallar.json')
        baseline = flows.run(spec, self.ref, serial=True)
        self.assertTrue(baseline['verified'])
        gate = threading.Barrier(2)
        original = c.dispatch

        def dispatch(task, *args, **kwargs):
            if task in ('database.01', 'data.08'):
                gate.wait(timeout=3)
            return original(task, *args, **kwargs)

        with patch.object(c, 'dispatch', side_effect=dispatch):
            current = flows.run(spec, self.ref)
        self.assertEqual(current, baseline)
        self.assertEqual(len(current['vector'][-1]['output'].splitlines()), 6)

    def test_wrong_expected_blocks_only_consumers(self):
        spec = graph(step('bad'), step('child', 'data.11', 'bad'),
                     step('blocked', after=['bad']), step('independent', 'data.11'))
        r = flows.run(spec, self.data, expected={'bad': []}, save=self.file)
        self.assertEqual({s['id']: s['status'] for s in r['vector']},
                         dict(bad='FAIL', child='BLOCKED', blocked='BLOCKED', independent='PASS'))
        self.assertFalse(r['saved'])
        self.assertFalse(self.file.exists())

    def test_output_verification_independent_of_worker(self):
        with patch.object(contracts.Runtime, 'perform', return_value=[(90, 333)]):
            r = flows.run(self.spec, self.data, save=self.file)
        self.assertIn('output mismatch', r['vector'][0]['error'])
        self.assertFalse(self.file.exists())

    def test_replay_new_input_rechecks_and_never_persists_business_data(self):
        flows.run(self.spec, self.data, expected=self.expected, save=self.file)
        record = read(self.file)
        self.assertEqual(set(record), {'workflow', 'memory'})
        self.assertEqual(record['workflow'], self.spec)
        self.assertNotIn('output', record['memory']['methods'][0])
        result = flows.replay(record, read(EX / 'yeni.json'))
        self.assertTrue(result['replayed'])
        self.assertEqual(result['vector'][-1]['output'], '90,12\r\n50,16\r\n')
        self.assertFalse(flows.replay(record, [[1, 15]])['verified'])
        with self.assertRaises(FileExistsError):
            flows.run(self.spec, self.data, save=self.file)
        self.assertEqual(record, read(self.file))

    def test_reject_tampering_or_stale_methods(self):
        flows.run(self.spec, self.data, save=self.file)
        for field in ('graph', 'memory', 'hash'):
            record = read(self.file)
            if field == 'graph':
                record['workflow']['steps'][1]['from'] = 'input'
            elif field == 'memory':
                record['memory']['methods'][0]['order'].reverse()
            else:
                record['memory']['source_sha256'] = 'old'
            with self.assertRaises(ValueError):
                flows.replay(record, self.data)

    def test_reject_invalid_graph_before_execution(self):
        for spec in (graph(), graph(step('a'), step('a')), graph(step('a', 'stok.04')),
                     graph(step('a', source='b')), graph(step('a', after=['a'])),
                     graph(step('a', source='b'), step('b', source='a')),
                     graph(step('a', 'data.11'), step('b', source='a')),
                     graph(step('a', 'compute.01')), graph(step('a', check='anything')),
                     graph(step('a', shell='ignored')), graph(step('input')),
                     graph(*(step('a' + str(i)) for i in range(101)))):
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                flows.plan(spec)

    def test_data_boundaries_and_prices(self):
        for data in ([[True, 2]], [[2, 2**63]], [[1]], [None], [[1, 1]] * 4097):
            with self.assertRaises(ValueError):
                flows.run(self.spec, data)
        self.assertFalse(flows.run(graph(step('m', 'data.04')), [[1, 2**62]])['verified'])
        self.assertFalse(flows.run(graph(step('m', 'database.01')), [[1, 4], [1, 5]])['verified'])
        with self.assertRaises(ValueError):
            flows.run(self.spec, self.data, expected={'unknown': 22})
        spec = graph(step('charge', 'economics.02'), kind='reference')
        with self.assertRaises(ValueError):
            flows.run(spec, self.ref)
        self.assertTrue(flows.run(spec, self.ref, price={'rate': 1000, 'budget': 99})['verified'])

    def test_cli_and_duplicate_fields(self):
        def cli(*args):
            return subprocess.run([sys.executable, '-B', 'otomasyon_betigi.py', *args],
                                  cwd=ROOT, capture_output=True, text=True, timeout=15)
        command = ['--akis', EX / 'filtre.json']
        self.assertFalse(json.loads(cli(*command).stdout)['executed'])
        command += ['--veri', EX / 'veri.json', '--beklenen', EX / 'beklenen.json']
        self.assertEqual(cli(*command, '--kaydet', self.file).returncode, 0)
        r = cli('--yontem', self.file, '--veri', EX / 'yeni.json')
        self.assertTrue(json.loads(r.stdout)['replayed'])
        self.assertEqual(cli('--yontem', self.file, '--veri', EX / 'yeni.json',
                             '--beklenen', EX / 'beklenen.json').returncode, 1)
        self.file.write_text('{"a":1,"a":2}')
        self.assertEqual(cli('--akis', self.file).returncode, 2)

    def test_mcp_cannot_select_local_profile(self):
        req = {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call',
               'params': {'name': 'otomasyon', 'arguments':
                          {'profile': 'local', 'task_ids': ['data.06'], 'reference': self.ref}}}
        self.assertTrue(mcp_server.handle_request(req)['result']['isError'])
