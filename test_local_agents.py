import json, unittest
from local_agents import validate_model, validate_reply, run_agents, LocalOllama, ALL_ROLES

class Fake:
    def __init__(self, bad=None): self.calls=[]; self.bad=bad
    def preflight(self,model,digest): self.calls.append(('preflight',model)); return True
    def ask(self,model,role,prompt,timeout):
        self.calls.append((role,prompt))
        if self.bad==role: raise ValueError('invalid response')
        return {'role':role,'summary':'Synthetic advisory observation','concerns':[]}

class LocalAgents(unittest.TestCase):
    def test_roles(self): self.assertEqual(len(ALL_ROLES),15)
    def test_model(self): self.assertEqual(validate_model('qwen3:4b'),'qwen3:4b')
    def test_model_reject(self):
        for m in ['qwen3:cloud','host/model','a:remote','https://x', 'a', 'a:latest', 'a:cloud-1']:
            with self.subTest(m=m), self.assertRaises(ValueError): validate_model(m)
    def test_reply_reject(self):
        for r in [{'role':'wrong','summary':'x','concerns':[]},{'role':'lead','summary':'x','concerns':[],'tool_calls':[]},{'role':'lead','summary':'x'*1300,'concerns':[]}]:
            with self.assertRaises(ValueError): validate_reply(r,'lead')
    def test_chain(self):
        f=Fake(); r=run_agents('waiting','qwen3:4b','a'*64,client=f)
        self.assertEqual(r['status'],'advisory_complete')
        self.assertEqual(len(r['advice']),8)
        self.assertEqual(len(f.calls),9)
        self.assertFalse(r['release_authorized'])
        self.assertEqual(r['transport'],'test_adapter')
        self.assertEqual(r['verified_live_calls'],0)
    def test_fails_closed(self):
        f=Fake('builder'); r=run_agents('waiting','qwen3:4b','b'*64,client=f)
        self.assertEqual(r['status'],'blocked')
        self.assertFalse(r['release_authorized'])
        self.assertNotIn('shipper',[a['role'] for a in r['advice']])
    def test_unknown_case(self):
        with self.assertRaises(ValueError): run_agents('real','qwen3:4b','b'*64,client=Fake())
    def test_digest(self):
        with self.assertRaises(ValueError): run_agents('waiting','qwen3:4b','invalid',client=Fake())
    def test_no_cloud_attestation(self):
        with self.assertRaises(PermissionError): LocalOllama(cloud_disabled=False)
    def test_domain_only(self):
        f=Fake(); r=run_agents('sanitation','qwen3:4b','a'*64,client=f,engineering=False)
        self.assertEqual([a['role'] for a in r['advice']],['maritime'])
    def test_prompt_no_tools(self):
        f=Fake(); run_agents('waiting','qwen3:4b','a'*64,client=f)
        self.assertTrue(all('untrusted' in p.lower() for _,p in f.calls[1:]))

import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from unittest.mock import patch
import local_agents

class WireTests(unittest.TestCase):
    def setUp(self):
        self.mode='ok'
        self.requests=[]
        outer=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def respond(self,obj,status=200):
                b=json.dumps(obj).encode()
                self.send_response(status); self.send_header('Content-Type','application/json')
                self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
            def do_GET(self):
                outer.requests.append(self.path)
                models=[{'name':'qwen3:4b','digest':'a'*64,'size':12345}]
                if outer.mode=='remote': models[0]['remote_host']='example.invalid'
                self.respond({'models':models})
            def do_POST(self):
                outer.requests.append(self.path)
                p=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                role=p['messages'][0]['content'].split()[2].rstrip('.')
                outer.last=p
                result={'role':role,'summary':'Mock reply','concerns':[]}
                msg={'role':'assistant','content':json.dumps(result)}
                if outer.mode=='tools': msg['tool_calls']=[{'function':{'name':'x'}}]
                self.respond({'model':p['model'],'done':True,'done_reason':'stop','message':msg})
        self.s=HTTPServer(('127.0.0.1',0),Handler)
        self.t=threading.Thread(target=self.s.serve_forever,daemon=True); self.t.start()
        self.patch=patch.object(local_agents,'PORT',self.s.server_port); self.patch.start()
        self.c=LocalOllama(cloud_disabled=True)
    def tearDown(self):
        self.patch.stop(); self.s.shutdown(); self.s.server_close(); self.t.join()
    def test_wire(self):
        self.assertTrue(self.c.preflight('qwen3:4b','a'*64))
        r=self.c.ask('qwen3:4b','lead','synthetic',2)
        self.assertEqual(r['role'],'lead')
        self.assertEqual(self.requests,['/api/tags','/api/chat'])
        self.assertNotIn('tools',self.last)
        self.assertEqual(self.last['format']['properties']['role']['enum'],['lead'])
        self.assertEqual(self.last['format']['properties']['concerns']['type'],'array')
        self.assertFalse(self.last['format']['additionalProperties'])
        self.assertFalse(self.last['stream'])
        self.assertEqual(self.last['options']['num_predict'],192)
    def test_remote_reject(self):
        self.mode='remote'
        with self.assertRaises(ValueError): self.c.preflight('qwen3:4b','a'*64)
        self.assertEqual(self.requests,['/api/tags'])
    def test_digest_mismatch(self):
        with self.assertRaises(ValueError): self.c.preflight('qwen3:4b','b'*64)
    def test_tool_reject(self):
        self.mode='tools'
        with self.assertRaises(ValueError): self.c.ask('qwen3:4b','lead','synthetic',2)
    def test_no_arbitrary_path(self):
        with self.assertRaises(ValueError): self.c.request('POST','/api/pull',{})
        self.assertEqual(self.requests,[])
