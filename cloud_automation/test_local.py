import json
import unittest
from .local import BLOCKED, LocalCatalog, MEMORY, c, w


class TestLocal(unittest.TestCase):
    def test_catalog(self):
        tasks = LocalCatalog()
        self.assertEqual(tasks,c.catalog_index())
        memory = w.Memory(tasks,json.loads(MEMORY.read_bytes()))
        for task in tasks:
            if task in BLOCKED:
                with self.assertRaisesRegex(ValueError,'BLOCKED_NO_EXECUTOR'):
                    w.request(dict(profile='local',task_ids=[task]))
            elif task in tasks.bindings:
                method = memory.describe([task])
                self.assertEqual(method['bindings'][task],'local.'+task)
                self.assertFalse(w.request(dict(profile='local',task_ids=[task]))['executed'])

    def test_boundaries(self):
        for goals in [['database.01','storage.02'],['bad'],['data.02','data.02']]:
            with self.assertRaises(ValueError):
                w.request(dict(profile='local',task_ids=goals))
        with self.assertRaises(ValueError):
            w.request(dict(profile='local',task_ids=['storage.01'],reference={}))
        with self.assertRaises(ValueError):
            w.request(dict(profile='local',task_ids=['economics.02'],reference=c.read_reference(c.DEFAULT_REFERENCE)))

    def test_local_pipeline(self):
        ref = c.read_reference(c.DEFAULT_REFERENCE)
        out = w.request(dict(profile='local',task_ids=['database.01','compute.07','data.02'],reference=ref))
        parts = {x['part']:x['output'] for x in out['vector']}
        self.assertEqual(parts['database.01'],parts['data.02'])
        self.assertEqual(len(parts['compute.07']),4)

    def test_102_definition(self):
        tasks = LocalCatalog()
        result = w.request(dict(profile='local',task_ids=sorted(tasks.bindings)))
        self.assertFalse(result['executed'])
        self.assertEqual([len(x['method']['goals']) for x in result['batches']],[99,3])

    def test_remaining_definitions(self):
        goals = ['compute.04','compute.05','security.09']
        plan = w.request(dict(profile='local',task_ids=goals))
        self.assertEqual(set(plan['method']['bindings']),set(goals))
        self.assertFalse(plan['executed'])

    def test_remaining_invalid_reference(self):
        for task in ('compute.04','compute.05','security.09'):
            with self.assertRaises(ValueError):
                w.request(dict(profile='local',task_ids=[task],reference={}))
