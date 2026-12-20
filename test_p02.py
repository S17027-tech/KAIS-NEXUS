import unittest, tempfile, threading, urllib.request, urllib.error, json, math
from pathlib import Path
from unittest.mock import patch
from nexus import *
from sdk_adapter import build_agents,run_live,simulate
from server import make_server
class Engine(unittest.TestCase):
 def test_all_roles(self):
  self.assertEqual({run(fixture(k))['lead'] for k in FIXTURES},set(ROLES))
 def test_all_reviews(self):
  for k in FIXTURES:
   with self.subTest(k=k): self.assertTrue(run(fixture(k))['qa']['passed'])
 def test_wait(self): self.assertEqual(run(fixture('waiting'))['result'],{'mean':4,'open':[9]})
 def test_imsas_support_actual(self): self.assertEqual(run(fixture('imsas'))['steps'][1]['output']['status'],'draft')
 def test_no_closure(self): self.assertFalse(run(fixture('imsas'))['result']['closure'])
 def test_dedup(self): self.assertEqual(run(fixture('operations'))['result']['count'],2)
 def test_unknown_kind(self):
  with self.assertRaises(ValueError): run({'classification':'synthetic','kind':'x','data':{}})
 def test_private(self):
  t=fixture('waiting');t['classification']='internal'
  with self.assertRaises(ValueError): run(t)
 def test_extra_field(self):
  t=fixture('waiting');t['data']['secret']='no'
  with self.assertRaises(ValueError): run(t)
 def test_non_synthetic_id(self):
  t=fixture('operations');t['data']['ids']=['REAL']
  with self.assertRaises(ValueError): run(t)
 def test_unsafe_identifier(self):
  t=fixture('operations');t['data']['ids']=['SYN-<script>']
  with self.assertRaises(ValueError): run(t)
 def test_invalid_waits(self):
  for x in [-2,float('nan'),float('inf'),True,'2',10**1000]:
   with self.subTest(x=x):
    t=fixture('waiting');t['data']['completed']=[x]
    with self.assertRaises(ValueError): run(t)
 def test_fixture_isolation(self):
  t=fixture('waiting');t['data']['completed'].clear();self.assertEqual(fixture('waiting')['data']['completed'],[2,4,6])
 def test_growth_tiny_denominator(self):
  t=fixture('growth');t['data']['old']=1e-300
  with self.assertRaises(ValueError): run(t)
 def test_false_string(self):
  t=fixture('sanitation');t['data']['certificate']='false'
  with self.assertRaises(ValueError): run(t)
 def test_no_release(self): self.assertFalse(kapi({k:100 for k in WEIGHTS})['release'])
 def test_kapi_80(self): self.assertEqual(kapi({k:80 for k in WEIGHTS})['score'],80)
 def test_kapi_incomplete(self): self.assertIsNone(kapi({'accuracy':90})['score'])
 def test_kapi_critical(self): self.assertTrue(kapi({},True)['critical'])
 def test_kapi_invalid(self):
  for x in [True,-1,101,float('nan'),10**1000]:
   with self.assertRaises(ValueError): kapi({'accuracy':x})
 def test_qa_reject_bad(self): self.assertFalse(qa_review('waiting',FIXTURES['waiting'],{'mean':5,'open':[9]})['passed'])
 def test_sdk_mock(self):
  a=build_agents(lambda **kw:kw,'test-model'); self.assertEqual(set(a),set(ROLES)); self.assertTrue(all(x['tools']==[] and 'Synthetic' in x['instructions'] for x in a.values()))
 def test_sdk_live_block(self):
  with self.assertRaises(PermissionError): run_live('anything')
 def test_sdk_simulated(self): self.assertEqual(simulate('growth')['api_calls'],0)
 def test_connections_closed(self):
  real_connect=sqlite3.connect
  opened=[]
  def tracked(*args,**kwargs):
   conn=real_connect(*args,**kwargs);opened.append(conn);return conn
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'db'
   with patch('sqlite3.connect',side_effect=tracked):
    s=Store(p);s.execute('waiting');s.list()
    r={k:'synthetic example' for k in 'id date task skill error rule evidence scope root_cause action approval regression result'.split()};r['classification']='synthetic'
    legacy.correction(p,r)
   self.assertEqual(len(opened),4)
   for conn in opened:
    with self.assertRaises(sqlite3.ProgrammingError): conn.execute('SELECT 1')
 def test_store_persistence(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'db';s=Store(p);s.execute('waiting');s.lesson();s.save_kapi({'accuracy':80}); e=Store(p).list(); self.assertEqual([x['category'] for x in e],['kapi','correction','task']); self.assertEqual(e[1]['payload']['result'],'pass')
class HTTP(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.s=make_server(Path(self.tmp.name)/'db');self.thread=threading.Thread(target=self.s.serve_forever,daemon=True);self.thread.start();self.base=f'http://127.0.0.1:{self.s.server_port}';self.token=self.get('/api/state')['token']
 def tearDown(self):
  self.s.shutdown();self.s.server_close();self.thread.join();self.tmp.cleanup()
 def get(self,path): return json.load(urllib.request.urlopen(self.base+path,timeout=3))
 def post(self,path,d,token=None,origin=None):
  req=urllib.request.Request(self.base+path,json.dumps(d).encode(),{'Content-Type':'application/json','X-Nexus-Token':self.token if token is None else token,'Origin':self.base if origin is None else origin});return json.load(urllib.request.urlopen(req,timeout=3))
 def test_static(self):
  for p in ['/','/app.js','/style.css']:
   with urllib.request.urlopen(self.base+p,timeout=3) as r: self.assertEqual(r.status,200);self.assertTrue(r.read());self.assertIn("default-src 'none'",r.headers['Content-Security-Policy'])
 def test_run(self): self.assertEqual(self.post('/api/run',{'kind':'waiting'})['result']['mean'],4);self.assertEqual(len(self.get('/api/state')['events']),1)
 def test_lesson(self): self.assertEqual(self.post('/api/lesson',{})['result'],'pass')
 def test_kapi(self): self.assertEqual(self.post('/api/kapi',{'scores':{'accuracy':80},'critical':False})['coverage'],25)
 def test_csrf(self):
  with self.assertRaises(urllib.error.HTTPError) as e: self.post('/api/run',{'kind':'waiting'},token='wrong')
  self.assertEqual(e.exception.code,403)
 def test_origin(self):
  with self.assertRaises(urllib.error.HTTPError) as e: self.post('/api/lesson',{},origin='http://evil.invalid')
  self.assertEqual(e.exception.code,403)
 def test_unknown_path(self):
  with self.assertRaises(urllib.error.HTTPError) as e: self.get('/nexus.db')
  self.assertEqual(e.exception.code,404)
 def test_no_live_endpoint(self):
  with self.assertRaises(urllib.error.HTTPError) as e: self.post('/api/live',{})
  self.assertEqual(e.exception.code,400)
 def test_bad_request(self):
  with self.assertRaises(urllib.error.HTTPError) as e: self.post('/api/run',{'kind':[]})
  self.assertEqual(e.exception.code,400)
if __name__=='__main__': unittest.main()
