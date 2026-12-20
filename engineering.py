"""Independent, offline engineering workflow for fixed synthetic demos.

No external skill installation, arbitrary code execution, tools or model calls.
The review is a narrow same-process heuristic, not an independent security audit.
"""
import ast
import io
import json
import unittest
import time
from nexus import ROLES, fixture, run

VERSION = "3.0.0-rc1"
ENGINEERING_ROLES = {
    "lead": ("Lead", "القائد", "Plan task dependencies and handoffs"),
    "planner": ("Planner", "المخطط", "Specify acceptance and boundaries"),
    "builder": ("Builder", "المطور", "Demonstrate failure then passing regression"),
    "debugger": ("Debugger", "مصحح الأخطاء", "Reproduce and isolate synthetic cause"),
    "reviewer": ("Reviewer", "المراجع", "Bug, security and impact checks"),
    "shipper": ("Shipper", "مسؤول الإصدار", "Fresh evidence and human gate"),
    "memory": ("Memory Keeper", "أمين المعرفة", "Propose reusable corrections")
}
DEMOS = {
    "waiting": {"expected": 4, "cause": "wrong denominator", "target": "mean_completed",
                "source": "def mean_completed(completed):\n    return sum(completed) / len(completed) if completed else None"},
    "operations": {"expected": 2, "cause": "duplicate identifier", "target": "unique_count",
                   "source": "def unique_count(ids):\n    return len(set(ids))"}
}
RULES = {
    "wrong denominator": "Use completed waits only; run python -m unittest test_engineering.",
    "duplicate identifier": "Deduplicate synthetic identifiers; run python -m unittest test_engineering."
}

def waves(graph):
    """Dependency validation and ordered batches; batches are plans, not actual agents."""
    if not isinstance(graph, dict) or not graph or len(graph)>64:
        raise ValueError("Bounded task graph required")
    if any(not isinstance(k,str) or not isinstance(v,list) or
           any(not isinstance(d,str) or d not in graph for d in v) for k,v in graph.items()):
        raise ValueError("Invalid dependency")
    done=set(); result=[]
    while len(done)<len(graph):
        batch=[k for k,v in graph.items() if k not in done and set(v)<=done]
        if not batch: raise ValueError("Circular dependency")
        result.append(batch); done.update(batch)
    return result

def _check(actual, expected):
    class Regression(unittest.TestCase):
        def runTest(self): self.assertEqual(actual,expected)
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=0).run(unittest.TestSuite([Regression()]))
    return {'run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'output':stream.getvalue()}

def review_code(source,target):
    """Parse only; never import or execute supplied text. Heuristic checks, not comprehensive."""
    if not isinstance(source,str) or len(source)>20000 or not isinstance(target,str):
        raise ValueError("Bounded source text required")
    r={'bugs':{'findings':[]},'security':{'findings':[]},'impact':{'findings':[],'direct_callers':[]}}
    try: tree=ast.parse(source)
    except (SyntaxError,RecursionError) as e:
        r['bugs']['findings'].append(type(e).__name__); return r
    for n in ast.walk(tree):
        if isinstance(n,(ast.Import,ast.ImportFrom)):
            names=[a.name.split('.')[0] for a in n.names] if isinstance(n,ast.Import) else [(n.module or '').split('.')[0]]
            if set(names)&{'os','subprocess','socket','requests','urllib','http','importlib','ctypes'}:
                r['security']['findings'].append(f"restricted import at line {n.lineno}")
        if isinstance(n,ast.Call):
            name=n.func.id if isinstance(n.func,ast.Name) else n.func.attr if isinstance(n.func,ast.Attribute) else ''
            if name in {'eval','exec','compile','__import__','open','system','Popen','urlopen','getattr','setattr'}:
                r['security']['findings'].append(f"restricted call {name} at line {n.lineno}")
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name!=target:
            if any(isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id==target for x in ast.walk(n)):
                r['impact']['direct_callers'].append(n.name)
    r['impact']['direct_callers']=sorted(set(r['impact']['direct_callers']))
    if not any(isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==target for n in ast.walk(tree)):
        r['impact']['findings'].append('target not found')
    return r

def memory_proposal(causes):
    if not isinstance(causes,list) or len(causes)>100: raise ValueError("Bounded synthetic history required")
    return [{'cause':k,'rule':v,'state':'proposed','requires_human_approval':True}
            for k,v in RULES.items() if causes.count(k)>=2]

def ship(check,review):
    needed={'bugs','security','impact'}
    passed=(set(review)==needed and all('findings' in item and not item['findings'] for item in review.values())
            and check.get('run',0)>0 and check.get('failures')==0 and check.get('errors')==0)
    return {'status':'ready_for_human_review' if passed else 'blocked',
            'release_authorized':False,'review_independent':False}

def run_demo(kind):
    if not isinstance(kind,str) or kind not in DEMOS: raise ValueError("Fixed synthetic case only")
    start=time.perf_counter(); d=DEMOS[kind]; task=fixture(kind); data=task['data']
    plan={'spec':[], 'regression':['spec'], 'trace':['regression'], 'fix':['trace'],
          'bugs':['fix'], 'security':['fix'], 'impact':['fix'], 'verify':['bugs','security','impact'], 'memory':['verify']}
    if kind=='waiting':
        before=sum(data['completed'])/len(data['completed']+data['open'])
        actual=run(task)['result']['mean']
    else:
        before=len(data['ids']); actual=run(task)['result']['count']
    expected=d['expected']
    red=_check(before,expected); green=_check(actual,expected)
    review=review_code(d['source'],d['target'])
    # Fresh check, separate invocation of existing deterministic engine.
    fresh=run(fixture(kind))['result']['mean' if kind=='waiting' else 'count']
    decision=ship(_check(fresh,expected),review)
    if red['failures']!=1 or red['errors']!=0 or green['failures'] or green['errors']:
        decision['status']='blocked'
    return {'version':VERSION,'case':kind,'classification':'synthetic',
            'role_count':len(ROLES)+len(ENGINEERING_ROLES),'lead':{'waves':waves(plan),'execution':'sequential demo'},
            'planner':{'expected':expected,'scope':'fixed fixture; no external actions'},
            'builder':{'red':red,'green':green},
            'debugger':{'cause':d['cause'],'observed_before':before,'observed_after':actual},
            'review':review,'shipper':decision,'memory':memory_proposal([d['cause']]*2),
            'status':decision['status'],'release_authorized':False,'external_calls':0,'cost_usd':0,
            'elapsed_ms':round((time.perf_counter()-start)*1000,3),
            'limitations':'Scripted synthetic roles; review examines illustrative snippet, not whole repository; memory repeat simulated.'}

if __name__=='__main__':
    print(json.dumps([run_demo(k) for k in DEMOS],ensure_ascii=False,indent=2))
