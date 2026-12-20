import unittest,json,tempfile,threading,http.client,urllib.request,urllib.error
from pathlib import Path
from http.server import HTTPServer,BaseHTTPRequestHandler
from hybrid_gateway import *
from server import make_server
from nexus import ROLES

class Contract(unittest.TestCase):
 def test_30_cases(self):
  s=suite();self.assertEqual(s['cases'],30);self.assertEqual(s['passed'],30)
 def test_eight_roles(self):
  self.assertEqual({r['role'] for r in suite()['results']},set(ROLES))
 def test_rules_only(self):
  r=route('wait_normal','rules');self.assertEqual(r['contract_attempts'],0);self.assertEqual(r['result']['mean'],4)
 def test_real_blocked(self):
  for m in ['fcc_live','openai','ollama','http://example.invalid']:
   with self.assertRaises(PermissionError):route('wait_normal',m)
  with self.assertRaises(PermissionError):run_live()
 def test_private_and_arbitrary_rejected(self):
  for c in [{'classification':'internal'},'my private prompt',None]:
   with self.assertRaises(ValueError):route(c)
 def test_never_uses_real_credential(self):
  r=route('wait_normal');self.assertEqual(r['external_calls'],0);self.assertEqual(r['cost_usd'],0)
 def test_payload_shape(self):
  p=build_request('wait_normal');self.assertEqual(set(p),{'model','messages','stream','max_tokens'});self.assertFalse(p['stream'])
 def test_mutation_not_shared(self):
  p=build_request('wait_normal');p['messages'].clear();self.assertEqual(len(build_request('wait_normal')['messages']),2)
 def test_fake_rejects_nonfixture(self):
  with self.assertRaises(ValueError):mock_exchange(PATH,b'{"model":"unknown"}')
 def test_fake_rejects_path(self):
  with self.assertRaises(ValueError):mock_exchange('/v1/responses',b'{}')
 def fallback(self, transform):
  def wire(path,payload):return transform(mock_exchange(path,payload))
  r=route('wait_normal',transport=wire);self.assertEqual(r['status'],'fallback_rules');self.assertEqual(r['result']['mean'],4);self.assertFalse(r['release'])
 def modify(self,raw,fn):
  d=json.loads(raw);fn(d);return json.dumps(d).encode()
 def test_wrong_answer_fallback(self):
  self.fallback(lambda b:self.modify(b,lambda d:d['choices'][0]['message'].update(content='{"mean":99,"open":[9]}')))
 def test_tool_call_fallback(self):
  self.fallback(lambda b:self.modify(b,lambda d:d['choices'][0]['message'].update(tool_calls=[{'name':'shell'}])))
 def test_wrong_model_fallback(self):self.fallback(lambda b:self.modify(b,lambda d:d.update(model='paid/other')))
 def test_nonzero_usage_fallback(self):self.fallback(lambda b:self.modify(b,lambda d:d['usage'].update(total_tokens=5)))
 def test_truncated_fallback(self):self.fallback(lambda b:self.modify(b,lambda d:d['choices'][0].update(finish_reason='length')))
 def test_duplicate_keys_fallback(self):
  self.fallback(lambda b:self.modify(b,lambda d:d['choices'][0]['message'].update(content='{"mean":4,"mean":4,"open":[9]}')))
 def test_bool_numeric_fallback(self):
  self.fallback(lambda b:self.modify(b,lambda d:d['choices'][0]['message'].update(content='{"mean":true,"open":[9]}')))
 def test_malformed_fallback(self):self.fallback(lambda b:b'invalid')
 def test_oversize_fallback(self):self.fallback(lambda b:b'x'*(MAX_BYTES+1))
 def test_nan_fallback(self):
  self.fallback(lambda b:self.modify(b,lambda d:d['choices'][0]['message'].update(content='{"mean":NaN,"open":[9]}')))
 def test_timeout_fallback(self):
  def fail(*args):raise TimeoutError()
  self.assertEqual(route('wait_normal',transport=fail)['status'],'fallback_rules')
 def test_http_mock_wire(self):
  # Real HTTP round-trip but only against our ephemeral local mock. No FCC binary.
  seen=[]
  class Handler(BaseHTTPRequestHandler):
   def log_message(self,*args):pass
   def do_POST(self):
    body=self.rfile.read(int(self.headers['Content-Length']));seen.append((self.path,self.client_address[0]))
    result=mock_exchange(self.path,body);self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(result)));self.end_headers();self.wfile.write(result)
  with HTTPServer(('127.0.0.1',0),Handler) as server:
   th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
   try:
    def exchange(path,body):
     c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=2)
     try:
      c.request('POST',path,body,{'Content-Type':'application/json'})
      response=c.getresponse();self.assertEqual(response.status,200);return response.read(MAX_BYTES+1)
     finally:c.close()
    for case in CASES:self.assertEqual(route(case,transport=exchange)['status'],'contract_pass')
    self.assertEqual(seen,[(PATH,'127.0.0.1')]*30)
   finally:server.shutdown();th.join()
class Dashboard(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.s=make_server(Path(self.t.name)/'db');self.th=threading.Thread(target=self.s.serve_forever,daemon=True);self.th.start();self.base=f'http://127.0.0.1:{self.s.server_port}'
  self.token=self.get('/api/state')['token']
 def tearDown(self):self.s.shutdown();self.s.server_close();self.th.join();self.t.cleanup()
 def get(self,path):
  with urllib.request.urlopen(self.base+path,timeout=3) as r:return json.load(r)
 def post(self,path,data,token=None):
  req=urllib.request.Request(self.base+path,json.dumps(data).encode(),{'Content-Type':'application/json','Origin':self.base,'X-Nexus-Token':self.token if token is None else token})
  with urllib.request.urlopen(req,timeout=3) as r:return json.load(r)
 def reject(self,data,code=400,token=None):
  with self.assertRaises(urllib.error.HTTPError) as e:self.post('/api/hybrid/run',data,token)
  self.assertEqual(e.exception.code,code)
 def test_suite_and_store(self):
  self.assertEqual(self.post('/api/hybrid/suite',{})['passed'],30)
  self.assertEqual(self.get('/api/state')['events'][0]['category'],'hybrid_suite')
 def test_run_and_store(self):
  self.assertEqual(self.post('/api/hybrid/run',{'case':'ops_duplicate','mode':'fcc_mock'})['status'],'contract_pass')
  self.assertEqual(self.get('/api/state')['events'][0]['category'],'hybrid')
 def test_live_disabled(self):self.reject({'case':'wait_normal','mode':'fcc_live'})
 def test_no_extra_fields(self):self.reject({'case':'wait_normal','mode':'fcc_mock','base_url':'http://example.invalid'})
 def test_reject_unknown_case(self):self.reject({'case':'private','mode':'fcc_mock'})
 def test_csrf(self):self.reject({'case':'wait_normal','mode':'fcc_mock'},403,'bad')
 def test_state(self):
  s=self.get('/api/state');self.assertEqual(len(s['hybrid_cases']),30);self.assertFalse(s['live_enabled'])
if __name__=='__main__':unittest.main()
