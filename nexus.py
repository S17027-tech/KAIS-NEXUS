"""KAIS NEXUS P02: local, deterministic, synthetic-only."""
import json, math, sqlite3, uuid, datetime, argparse, copy
from pathlib import Path
from contextlib import closing
import legacy_nexus as legacy
ROUTES=legacy.ROUTES
WEIGHTS=legacy.WEIGHTS
ROLES={
'daily_operations':('Daily Operations','العمليات اليومية','Deduplicate vessel IDs; flag conflicts and do not double count.'),
'port_performance':('Port Analytics','أداء الميناء','Separate completed and open waits; report units and denominator.'),
'maritime':('Maritime','الشؤون البحرية','Missing certificates remain unknown; no regulatory approval.'),
'legal':('Legislation','التشريعات','Draft only; verify authority and source before adoption.'),
'imsas':('IMSAS','التدقيق البحري','Distinguish draft, implementation evidence and official closure.'),
'opportunities':('Global Opportunities','الفرص الدولية','Verify organizer, eligibility, and deadline; no submission.'),
'qa':('Quality Assurance','ضمان الجودة','Check calculations, evidence, missing values and approval boundaries.'),
'radar':('Technology Radar','رادار التقنية','Check permissions and risk; no adoption without approval.')}
FIXTURES={
'operations':{'ids':['SYN-A','SYN-A','SYN-B']},
'waiting':{'completed':[2,4,6],'open':[9]},
'sanitation':{'certificate':False},
'legislation':{},
'imsas':{'implementation':False,'legal_change':True},
'opportunity':{'deadline_verified':False},
'growth':{'old':100,'new':150},
'technology':{'full_access':True}}
def fixture(kind): return {'classification':'synthetic','kind':kind,'data':copy.deepcopy(FIXTURES[kind])}
def numeric(v): return type(v) in (int,float) and 0<=v<=1e12 and math.isfinite(v)
def validate(task):
    if type(task) is not dict or set(task)!={'classification','kind','data'} or task['classification']!='synthetic': raise ValueError('Synthetic tasks only; exact schema required')
    k=task['kind']; d=task['data']
    if not isinstance(k,str) or k not in ROUTES or type(d) is not dict: raise ValueError('Unknown task')
    fields={x:set(v) for x,v in FIXTURES.items()}
    if k=='imsas':
        if set(d) not in ({'implementation'},{'implementation','legal_change'}): raise ValueError('Invalid IMSAS fields')
    elif set(d)!=fields[k]: raise ValueError('Unexpected or missing fields')
    if k=='operations':
        if not isinstance(d['ids'],list) or len(d['ids'])>1000 or not all(isinstance(i,str) and i.startswith('SYN-') and 5<=len(i)<=40 and i[4:].isascii() and i[4:].isalnum() for i in d['ids']): raise ValueError('Synthetic IDs only')
    elif k=='waiting':
        if not all(isinstance(d[x],list) and len(d[x])<=1000 and all(numeric(y) for y in d[x]) for x in ('completed','open')): raise ValueError('Invalid waits')
    elif k=='growth':
        if not all(numeric(v) for v in d.values()) or (0<d['old']<1e-12): raise ValueError('Invalid growth values')
    elif not all(type(v) is bool for v in d.values()): raise ValueError('Expected booleans')
    return k,d
def qa_review(k,d,r):
    if k=='waiting':
        ok=r['mean']==(math.fsum(d['completed'])/len(d['completed']) if d['completed'] else None) and r['open']==d['open']
    elif k=='operations': ok=r['count']+r['duplicates']==len(d['ids']) and r['count']==len(set(d['ids']))
    elif k=='imsas': ok=r['closure'] is False
    elif k=='growth': ok=r['percent']==((d['new']/d['old']-1)*100 if d['old'] else None) or (d['old']!=0 and math.isclose(r['percent'],(d['new']/d['old']-1)*100,abs_tol=1e-8))
    elif k=='sanitation': ok=r['status']==('document_present_unverified' if d['certificate'] else 'unknown')
    elif k=='legislation': ok=r['status']=='draft' and r['authority_verified'] is False
    elif k=='opportunity': ok=r['status']==('deadline_verified_only' if d['deadline_verified'] else 'unverified')
    else: ok=r['adoption']==('blocked' if d['full_access'] else 'review_required')
    return {'role':'qa','passed':ok,'method':'deterministic invariant check','independent':False}
def run(task):
    k,d=validate(task)
    result=legacy.run(task)
    if k=='waiting' and d['completed']: result['result']['mean']=math.fsum(d['completed'])/len(d['completed'])
    steps=[{'role':result['lead'],'output':result['result']}]
    if k=='imsas' and d.get('legal_change'):
        steps.append({'role':'legal','output':legacy.run(fixture('legislation'))['result']})
    review=qa_review(k,d,result['result'])
    steps.append(review)
    return {**result,'support':[s['role'] for s in steps[1:] if s['role']!=result['lead']], 'steps':steps,'qa':review,'release':'blocked' if not review['passed'] else 'synthetic_review_only','units':'hours' if k=='waiting' else None,'provenance':'user-provided synthetic fixture','api_calls':0}
def kapi(scores,critical=False):
    if not isinstance(scores,dict) or type(critical) is not bool or any(type(v) not in (int,float) or not 0<=v<=100 or not math.isfinite(v) for v in scores.values()): raise ValueError('Invalid KAPI input')
    r=legacy.kapi(scores,critical)
    return {**r,'release':False,'critical':critical,'note':'Manual scores; production approval never granted.'}
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
class Store:
    def __init__(self,path):
        self.path=path
        with closing(sqlite3.connect(path)) as c, c:
            c.execute('CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, timestamp TEXT, category TEXT, payload TEXT)')
    def add(self,cat,payload):
        ident=uuid.uuid4().hex
        with closing(sqlite3.connect(self.path)) as c, c:
            c.execute('INSERT INTO events VALUES (?,?,?,?)',(ident,now(),cat,json.dumps(payload,ensure_ascii=False,allow_nan=False)))
        return ident
    def list(self):
        with closing(sqlite3.connect(self.path)) as c, c:
            return [{'id':i,'time':t,'category':k,'payload':json.loads(p)} for i,t,k,p in c.execute('SELECT * FROM events ORDER BY rowid DESC LIMIT 100')]
    def execute(self,kind):
        result=run(fixture(kind)); self.add('task',{'kind':kind,**result}); return result
    def lesson(self):
        record={'id':uuid.uuid4().hex,'date':now(),'task':'waiting','skill':'port_performance','error':'included open wait in mean','rule':'completed waits only','evidence':'fixture waiting','scope':'synthetic','root_cause':'incorrect denominator','action':'run regression','approval':'pending human review','regression':'[2,4,6] with open [9] => 4 hours','result':'pass' if run(fixture('waiting'))['result']['mean']==4 else 'fail','classification':'synthetic','knowledge_status':'provisional'}
        self.add('correction',record); return record
    def save_kapi(self,scores,critical=False):
        report=kapi(scores,critical); self.add('kapi',{'scores':scores,'evaluator':'manual synthetic self-review',**report}); return report
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('kind',choices=FIXTURES); p.add_argument('--db',default='nexus.db'); a=p.parse_args()
    print(json.dumps(Store(a.db).execute(a.kind),ensure_ascii=False,indent=2))
