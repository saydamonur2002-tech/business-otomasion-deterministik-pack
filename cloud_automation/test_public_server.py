from contextlib import closing
import copy
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from . import coordinator as c
from . import data_automation as d
from . import capacity as p
from .standard_adapter import inspect_manifest
import hashlib

class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.ref=d.read_reference(c.DEFAULT_REFERENCE)
        self.tasks=c.catalog_index()

    def test_actual_11_points(self):
        rows=d.validate(self.ref)
        self.assertEqual([(r['target_pct'],r['ssj_ops_s'],r['power_w']) for r in rows],[(0,0,129),(10,1098349,141),(20,2201585,158),(30,3300064,177),(40,4404871,199),(50,5508437,228),(60,6596570,262),(70,7702255,303),(80,8796557,358),(90,9897102,414),(100,10984179,454)])
        self.assertEqual(d.sql_rows(self.ref),rows)

    def test_curve_oracle_independent_sql(self):
        rows=d.validate(self.ref)
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute('CREATE TABLE p (load INT, watts INT, ops INT)')
            db.executemany('INSERT INTO p VALUES (?,?,?)',[(r['target_pct'],r['power_w'],r['ssj_ops_s']) for r in rows])
            expected=db.execute('SELECT load, watts*60, CAST(ops AS REAL)*100/(SELECT MAX(ops) FROM p) FROM p ORDER BY load').fetchall()
        got=c.data_pipeline(self.ref,self.tasks)
        self.assertEqual([(i['target_pct'],i['joules_per_60s']) for i in got],[(a,b) for a,b,_ in expected])
        for i,(_,_,r) in zip(got,expected): self.assertAlmostEqual(float(i['percent_of_measured_max_throughput']),r,places=3)
        self.assertIsNone(got[0]['joules_per_ssj_op'])
        self.assertEqual(got[7]['joules_per_60s'],18180)
        self.assertEqual(got[10]['joules_per_60s'],27240)

    def test_order_invariance(self):
        other=copy.deepcopy(self.ref); other['measurements'].reverse()
        self.assertEqual(c.data_pipeline(self.ref,self.tasks),c.data_pipeline(other,self.tasks))

    def test_duplicate_missing_and_corrupt_inputs_rejected(self):
        for variant in ('duplicate','missing','bool','negative','bad_curve','multi_node','missing_server_field'):
            r=copy.deepcopy(self.ref)
            if variant=='duplicate': r['measurements'][0]=r['measurements'][1]
            elif variant=='missing': r['measurements'].pop()
            elif variant=='bool': r['measurements'][1]['power_w']=True
            elif variant=='negative': r['measurements'][1]['power_w']=-1
            elif variant=='bad_curve': r['measurements'][4]['ssj_ops_s']=1
            elif variant=='multi_node': r['server']['nodes']=2
            elif variant=='missing_server_field': del r['server']['physical_cores']
            with self.subTest(variant=variant),self.assertRaises(ValueError): d.validate(r)

    def test_input_boundary_and_duplicate_json(self):
        with tempfile.TemporaryDirectory() as td:
            x=Path(td)/'x.json'
            x.write_text('{"a":1,"a":2}')
            with self.assertRaises(ValueError): d.read_reference(x)
            x.write_bytes(b' '*65537)
            with self.assertRaises(ValueError): d.read_reference(x)

    def test_nominal_resource_ratio_and_fail_closed(self):
        s=self.ref['server']
        self.assertEqual(p.plan(s,{'cpu_core_ms_s':36000})['percent_of_nominal_capacity']['cpu_core_ms_s'],'50.0000')
        self.assertEqual(p.plan(s,{'cpu_core_ms_s':72001})['decision'],'EXCEEDS_NOMINAL')
        self.assertEqual(p.plan(s,{})['decision'],'UNKNOWN')
        a=p.plan(s,{'cpu_core_ms_s':72000,'memory_bytes':0,'network_mbit_s':0,'disk_bytes':0})
        self.assertEqual(a['decision'],'WITHIN_NOMINAL_ONLY'); self.assertFalse(a['production_authorization'])
        for bad in ({'cpu_core_ms_s':True},{'cpu_core_ms_s':-1},{'gpu':1}):
            with self.assertRaises(ValueError): p.plan(s,bad)

    def test_all_catalog_routes_and_unsupported(self):
        self.assertEqual(len(self.tasks),106)
        routes=[c.route(i,self.tasks) for i in self.tasks]
        self.assertEqual(len({r['group_id'] for r in routes}),36)
        self.assertEqual(sum(r['status']=='PILOT_BINDING' for r in routes),4)
        self.assertEqual(sum(r['status']=='BLOCKED_NO_EXECUTOR' for r in routes),102)
        self.assertFalse(c.dispatch('compute.01',self.tasks,self.ref)['executed'])
        self.assertEqual(c.dispatch('fake.01',self.tasks,self.ref)['status'],'UNKNOWN_TASK')

    def test_missing_private_standard_never_claims_pass(self):
        r=c.run(loops=4)
        self.assertEqual(r['local_data_pipeline']['correct_loops'],4)
        self.assertEqual(r['private_621_standard']['status'],'BLOCKED_MISSING_EXACT_PACKAGE')
        self.assertEqual(r['public_B_validation']['status'],'NOT_RUN')
        self.assertEqual(r['live_cloud_actions'],0)

    def test_manifest_mismatch_is_detected_without_mutation(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); x=root/'source.json'; x.write_bytes(b'original')
            m=root/'manifest.json'; m.write_text(json.dumps({'files_sha256':{'source.json':hashlib.sha256(b'original').hexdigest()}}))
            _, errors=inspect_manifest(root); self.assertFalse(errors)
            x.write_bytes(b'different')
            before=x.read_bytes(); _, errors=inspect_manifest(root)
            self.assertEqual(len(errors),1); self.assertEqual(errors[0]['path'],'source.json'); self.assertEqual(x.read_bytes(),before)

    def test_catalog_rejects_duplicate(self):
        obj=json.loads(c.DEFAULT_CATALOG.read_text())
        obj['groups'][0]['members'][1]=obj['groups'][0]['members'][0]
        with tempfile.TemporaryDirectory() as td:
            x=Path(td)/'catalog.json';x.write_text(json.dumps(obj))
            with self.assertRaises(ValueError):c.catalog_index(x)

if __name__=='__main__': unittest.main()
