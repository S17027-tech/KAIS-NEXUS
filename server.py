import json,secrets,webbrowser,argparse
from http.server import HTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from nexus import Store,ROLES,FIXTURES,WEIGHTS
from sdk_adapter import availability
from hybrid_gateway import CASES, VERSION, route, suite
from engineering import ENGINEERING_ROLES, DEMOS, run_demo
ROOT=Path(__file__).resolve().parent
def make_server(db,port=0):
    store=Store(db); token=secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a): pass
        def valid_host(self): return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}'
        def send_data(self,body,status=200,ct='application/json'):
            if not isinstance(body,bytes): body=json.dumps(body,ensure_ascii=False,allow_nan=False).encode()
            self.send_response(status); self.send_header('Content-Type',ct+'; charset=utf-8'); self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.end_headers(); self.wfile.write(body)
        def do_GET(self):
            if not self.valid_host(): return self.send_data({'error':'invalid host'},403)
            if self.path in ('/','/app.js','/style.css'):
                f,ct={'/':('dashboard.html','text/html'),'/app.js':('app.js','application/javascript'),'/style.css':('style.css','text/css')}[self.path]
                return self.send_data((ROOT/f).read_bytes(),ct=ct)
            if self.path=='/api/state':
                return self.send_data({'token':token,'roles':ROLES,'fixtures':list(FIXTURES),'events':store.list(),'weights':WEIGHTS,'sdk_installed':availability(),'live_enabled':False,'hybrid_version':VERSION,'hybrid_cases':list(CASES),'hybrid_modes':['rules','fcc_mock'],'engineering_roles':ENGINEERING_ROLES,'engineering_cases':list(DEMOS)})
            return self.send_data({'error':'not found'},404)
        def do_POST(self):
            if not self.valid_host() or self.headers.get('Origin')!=f'http://127.0.0.1:{self.server.server_port}' or self.headers.get('X-Nexus-Token')!=token: return self.send_data({'error':'forbidden'},403)
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=8192 or self.headers.get('Content-Type')!='application/json': raise ValueError('Invalid request')
                body=json.loads(self.rfile.read(n))
                if not isinstance(body,dict): raise ValueError('Object required')
                if self.path=='/api/run' and set(body)=={'kind'} and isinstance(body['kind'],str) and body['kind'] in FIXTURES: result=store.execute(body['kind'])
                elif self.path=='/api/hybrid/run' and set(body)=={'case','mode'} and body['mode'] in ('rules','fcc_mock'):
                    result=route(body['case'],body['mode']); store.add('hybrid',result)
                elif self.path=='/api/hybrid/suite' and not body:
                    result=suite()
                    store.add('hybrid_suite',{k:v for k,v in result.items() if k!='results'})
                elif self.path=='/api/engineering/run' and set(body)=={'case'}:
                    result=run_demo(body['case']); store.add('engineering',result)
                elif self.path=='/api/lesson' and not body: result=store.lesson()
                elif self.path=='/api/kapi' and set(body)=={'scores','critical'}: result=store.save_kapi(body['scores'],body['critical'])
                else: raise ValueError('Unsupported request')
                return self.send_data(result)
            except (ValueError,TypeError,KeyError,RecursionError,OverflowError): return self.send_data({'error':'Invalid synthetic input'},400)
    return HTTPServer(('127.0.0.1',port),Handler)
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--port',type=int,default=0); p.add_argument('--no-browser',action='store_true'); a=p.parse_args()
    s=make_server(ROOT/'nexus_v3_engineering.db',a.port); url=f'http://127.0.0.1:{s.server_port}/'; print(url,flush=True)
    if not a.no_browser: webbrowser.open(url)
    try: s.serve_forever()
    except KeyboardInterrupt: pass
    finally: s.server_close()
