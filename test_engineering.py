import unittest, json
from engineering import *
import test_p02

class EngineeringTests(unittest.TestCase):
    def test_plan_waves(self):
        self.assertEqual(waves({'spec':[], 'a':['spec'], 'b':['spec'], 'review':['a','b']}), [['spec'],['a','b'],['review']])
    def test_cycle(self):
        with self.assertRaises(ValueError): waves({'a':['b'],'b':['a']})
    def test_unknown_dependency(self):
        with self.assertRaises(ValueError): waves({'a':['x']})
    def test_roles(self):
        self.assertEqual(len(ENGINEERING_ROLES),7)
    def test_demo(self):
        r=run_demo('waiting')
        self.assertEqual(r['status'],'ready_for_human_review')
        self.assertEqual(r['builder']['red']['failures'],1)
        self.assertEqual(r['builder']['green']['failures'],0)
        self.assertFalse(r['release_authorized'])
        self.assertEqual(r['external_calls'],0)
        self.assertEqual(set(r['review']),{'bugs','security','impact'})
    def test_other_demo(self):
        self.assertEqual(run_demo('operations')['status'],'ready_for_human_review')
    def test_bad_kind(self):
        for k in ('real','../../x',[],None):
            with self.assertRaises(ValueError): run_demo(k)
    def test_review_security(self):
        self.assertTrue(review_code('def f():\n    eval("1")', 'f')['security']['findings'])
    def test_review_bugs(self):
        self.assertTrue(review_code('def f(:\n', 'f')['bugs']['findings'])
    def test_review_impact(self):
        r=review_code('def f():\n    return 1\ndef caller():\n    return f()','f')
        self.assertEqual(r['impact']['direct_callers'],['caller'])
    def test_memory(self):
        r=memory_proposal(['wrong denominator']*2)
        self.assertEqual(len(r),1)
        self.assertEqual(r[0]['state'],'proposed')
        self.assertEqual(memory_proposal(['wrong denominator']),[])
    def test_shipper_fail(self):
        self.assertEqual(ship({'failures':0,'errors':0,'run':1}, {'bugs':{'findings':['problem']},'security':{'findings':[]},'impact':{'findings':[]}})['status'],'blocked')
    def test_shipper_no_evidence(self):
        self.assertEqual(ship({'failures':0,'errors':0,'run':0}, review_code('def f():\n return 1','f'))['status'],'blocked')
    def test_http(self):
        h=test_p02.HTTP(); h.setUp()
        try:
            r=h.post('/api/engineering/run',{'case':'waiting'})
            self.assertEqual(r['status'],'ready_for_human_review')
            self.assertIn('engineering', [x['category'] for x in h.get('/api/state')['events']])
        finally: h.tearDown()
