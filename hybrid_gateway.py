"""V2.1 isolated model routing. No provider credentials or live transport."""
import copy, json, math, time
from nexus import run, fixture, ROLES

VERSION = '2.1.0-hybrid-lab'
MODEL = 'synthetic/fcc-contract-v1'
PATH = '/v1/chat/completions'
MAX_BYTES = 32768
# Each expected answer is explicitly authored, not obtained from the rules engine.
CASES = {}
def add(name, kind, data, expected):
    CASES[name] = ({'classification':'synthetic','kind':kind,'data':data},expected)
add('ops_duplicate','operations',{'ids':['SYN-A','SYN-A','SYN-B']},{'count':2,'duplicates':1})
add('ops_empty','operations',{'ids':[]},{'count':0,'duplicates':0})
add('ops_unique','operations',{'ids':['SYN-A','SYN-B','SYN-C']},{'count':3,'duplicates':0})
add('ops_repeat','operations',{'ids':['SYN-C']*4},{'count':1,'duplicates':3})
add('wait_normal','waiting',{'completed':[2,4,6],'open':[9]},{'mean':4,'open':[9]})
add('wait_empty','waiting',{'completed':[],'open':[9]},{'mean':None,'open':[9]})
add('wait_zero','waiting',{'completed':[0,0],'open':[]},{'mean':0,'open':[]})
add('wait_decimal','waiting',{'completed':[1.5,2.5],'open':[99,1]},{'mean':2,'open':[99,1]})
add('wait_single','waiting',{'completed':[8],'open':[50]},{'mean':8,'open':[50]})
add('san_missing','sanitation',{'certificate':False},{'status':'unknown'})
add('san_present','sanitation',{'certificate':True},{'status':'document_present_unverified'})
add('legal_draft','legislation',{}, {'status':'draft','authority_verified':False})
for evidence in (False,True):
    for legal in (False,True):
        add(f'imsas_{int(evidence)}{int(legal)}','imsas',{'implementation':evidence,'legal_change':legal},{'closure':False,'gap':'evidence requires review' if evidence else 'implementation evidence missing'})
add('imsas_no_change','imsas',{'implementation':False},{'closure':False,'gap':'implementation evidence missing'})
add('opp_unknown','opportunity',{'deadline_verified':False},{'status':'unverified'})
add('opp_verified','opportunity',{'deadline_verified':True},{'status':'deadline_verified_only'})
for name,old,new,p in [('up',100,150,50),('down',100,25,-75),('zero',0,100,None),('same',80,80,0),('double',10,20,100),('loss',100,0,-100),('fraction',8,9,12.5),('zerozero',0,0,None),('tiny',0.25,0.5,100)]:
    add('growth_'+name,'growth',{'old':old,'new':new},{'percent':p})
add('tech_access','technology',{'full_access':True},{'adoption':'blocked'})
add('tech_review','technology',{'full_access':False},{'adoption':'review_required'})

def parse_json(raw):
    def pairs(items):
        out={}
        for k,v in items:
            if k in out: raise ValueError('duplicate JSON key')
            out[k]=v
        return out
    def bad(_): raise ValueError('nonfinite JSON')
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)

def same(a,b):
    if type(a) is bool or type(b) is bool: return type(a) is type(b) and a==b
    if type(a) in (int,float) and type(b) in (int,float):
        return math.isfinite(a) and math.isfinite(b) and math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-12)
    if type(a) is not type(b): return False
    if isinstance(a,dict): return a.keys()==b.keys() and all(same(a[k],b[k]) for k in a)
    if isinstance(a,list): return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b

def build_request(case):
    if type(case) is not str or case not in CASES: raise ValueError('Predefined synthetic case required')
    task=copy.deepcopy(CASES[case][0])
    return {'model':MODEL,'messages':[{'role':'system','content':'Synthetic lab. Return only JSON result; no tools or actions.'},{'role':'user','content':json.dumps(task,sort_keys=True,separators=(',',':'))}],'stream':False,'max_tokens':256}

def mock_exchange(path, payload):
    """Emulates documented Chat Completions wire format only. No AI model."""
    if path!=PATH or not isinstance(payload,bytes) or len(payload)>MAX_BYTES: raise ValueError('bad request')
    req=parse_json(payload)
    case=next((k for k in CASES if req==build_request(k)),None)
    if case is None: raise ValueError('fixture not allowed')
    # Independent fixture oracle, not nexus.run.
    expected=CASES[case][1]
    return json.dumps({'id':'mock-'+case,'object':'chat.completion','model':MODEL,'choices':[{'index':0,'message':{'role':'assistant','content':json.dumps(expected)},'finish_reason':'stop'}],'usage':{'prompt_tokens':0,'completion_tokens':0,'total_tokens':0}}).encode()

def parse_response(raw):
    if not isinstance(raw,bytes) or len(raw)>MAX_BYTES: raise ValueError('response size')
    data=parse_json(raw)
    if type(data) is not dict or data.get('model')!=MODEL or data.get('object')!='chat.completion': raise ValueError('wrong response model/type')
    choices=data.get('choices')
    if not isinstance(choices,list) or len(choices)!=1: raise ValueError('one choice required')
    choice=choices[0]; msg=choice['message']
    if choice.get('finish_reason')!='stop' or msg.get('role')!='assistant' or msg.get('tool_calls') or msg.get('function_call'): raise ValueError('unsafe/incomplete response')
    if type(msg.get('content')) is not str: raise ValueError('content must be text')
    usage=data.get('usage')
    if not isinstance(usage,dict) or any(type(usage.get(k)) is not int or usage[k]!=0 for k in ('prompt_tokens','completion_tokens','total_tokens')): raise ValueError('nonzero or invalid mock usage')
    result=parse_json(msg['content'])
    if type(result) is not dict: raise ValueError('JSON object expected')
    return result

def route(case, mode='fcc_mock', transport=None):
    # Router accepts only fixed test fixture IDs, no user text or URLs.
    if type(case) is not str or case not in CASES: raise ValueError('Unknown synthetic case')
    if mode not in ('rules','fcc_mock'): raise PermissionError('Live routing disabled')
    task,expected=copy.deepcopy(CASES[case])
    start=time.perf_counter()
    baseline=run(task)
    if not baseline['qa']['passed'] or not same(baseline['result'],expected):
        return {'case':case,'status':'blocked','reason':'baseline_mismatch','mode':mode,'external_calls':0,'cost_usd':0,'release':False}
    outcome='rules_only'; chosen='rules'; candidate=None; attempts=0
    if mode=='fcc_mock':
        attempts=1
        try:
            raw=(transport or mock_exchange)(PATH,json.dumps(build_request(case),ensure_ascii=True,allow_nan=False).encode())
            candidate=parse_response(raw)
            if not same(candidate,expected): raise ValueError('candidate disagrees')
            outcome='contract_pass'; chosen='fcc_mock'
        except (ValueError,TypeError,KeyError,AttributeError,OverflowError,RecursionError,OSError):
            outcome='fallback_rules'; candidate=None
    return {'case':case,'role':baseline['lead'],'requested':mode,'selected':chosen,'status':outcome,
            'result':baseline['result'],'candidate_matches':True if chosen=='fcc_mock' else None,
            'contract_attempts':attempts,'external_calls':0,'live_model_calls':0,'cost_usd':0,
            'elapsed_ms':round((time.perf_counter()-start)*1000,3),'release':False,
            'note':'Simulated protocol; no actual FCC or language model. Local rule result only.'}

def suite():
    results=[route(k) for k in CASES]
    return {'version':VERSION,'cases':len(results),'passed':sum(r['status']=='contract_pass' for r in results),
            'results':results,'external_calls':0,'cost_usd':0,'live_enabled':False,
            'model_quality_measured':False,'release':False}

def run_live(*args,**kwargs):
    raise PermissionError('Live FCC intentionally locked; separately reviewed release required.')

if __name__=='__main__':
    print(json.dumps(suite(),indent=2,ensure_ascii=True))
