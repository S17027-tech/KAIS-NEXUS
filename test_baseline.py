from contextlib import closing
import unittest,tempfile,sqlite3
from pathlib import Path
from legacy_nexus import run,kapi,correction,WEIGHTS
class Tests(unittest.TestCase):
 def task(self,k,**d): return run(dict(classification='synthetic',kind=k,data=d))
 def test_operations(self): self.assertEqual(self.task('operations',ids=['A','A','B'])['result'],dict(count=2,duplicates=1))
 def test_waiting(self): self.assertEqual(self.task('waiting',completed=[2,4,6],open=[9])['result'],dict(mean=4,open=[9]))
 def test_empty_wait(self): self.assertIsNone(self.task('waiting',completed=[],open=[9])['result']['mean'])
 def test_maritime(self): self.assertEqual(self.task('sanitation',certificate=False)['result']['status'],'unknown')
 def test_legal(self): self.assertFalse(self.task('legislation')['result']['authority_verified'])
 def test_imsas(self): self.assertFalse(self.task('imsas',implementation=False)['result']['closure'])
 def test_opportunity(self): self.assertEqual(self.task('opportunity',deadline_verified=False)['result']['status'],'unverified')
 def test_qa(self): self.assertEqual(self.task('growth',old=100,new=150)['result']['percent'],50)
 def test_zero(self): self.assertIsNone(self.task('growth',old=0,new=150)['result']['percent'])
 def test_radar(self): self.assertEqual(self.task('technology',full_access=True)['result']['adoption'],'blocked')
 def test_integration(self): self.assertEqual(self.task('imsas',implementation=False,legal_change=True)['support'],['legal','qa'])
 def test_routing(self): self.assertEqual(self.task('waiting',completed=[2],open=[])['lead'],'port_performance')
 def test_security(self):
  with self.assertRaises(ValueError): run({'classification':'internal'})
 def test_kapi(self): self.assertEqual(kapi({k:80 for k in WEIGHTS},True),dict(coverage=100,score=80,release=False))
 def test_missing_kapi(self): self.assertIsNone(kapi({'accuracy':100})['score'])
 def test_learning(self):
  with tempfile.TemporaryDirectory() as t:
   db=Path(t)/'lessons.db'; r={k:'synthetic example' for k in 'id date task skill error rule evidence scope root_cause action approval regression result'.split()}; r['classification']='synthetic'; correction(db,r)
   with closing(sqlite3.connect(db)) as c, c: self.assertEqual(c.execute('SELECT count(*) FROM lessons').fetchone()[0],1)
if __name__=='__main__': unittest.main()
