"""Offline deterministic prototype; no network or LLM calls."""
import json, sqlite3, argparse
from pathlib import Path
from contextlib import closing
ROUTES={'operations':'daily_operations','waiting':'port_performance','sanitation':'maritime','legislation':'legal','imsas':'imsas','opportunity':'opportunities','growth':'qa','technology':'radar'}
WEIGHTS=dict(accuracy=25,impact=20,evidence=15,time=10,reuse=10,learning=10,security=10)
def run(task):
    if task.get('classification')!='synthetic': raise ValueError('Synthetic data only')
    kind=task['kind']; d=task['data']; lead=ROUTES[kind]; support=[]
    if kind=='operations':
        ids=d['ids']; r={'count':len(set(ids)),'duplicates':len(ids)-len(set(ids))}
    elif kind=='waiting':
        waits=d['completed']; r={'mean':sum(waits)/len(waits) if waits else None,'open':d['open']}; support=['qa']
    elif kind=='sanitation': r={'status':'document_present_unverified' if d['certificate'] else 'unknown'}
    elif kind=='legislation': r={'status':'draft','authority_verified':False}
    elif kind=='imsas':
        r={'closure':False,'gap':'implementation evidence missing' if not d['implementation'] else 'evidence requires review'}; support=['legal','qa'] if d.get('legal_change') else ['qa']
    elif kind=='opportunity': r={'status':'unverified' if not d['deadline_verified'] else 'deadline_verified_only'}
    elif kind=='growth': r={'percent':(d['new']-d['old'])/d['old']*100 if d['old'] else None}
    elif kind=='technology': r={'adoption':'blocked' if d['full_access'] else 'review_required'}
    return {'lead':lead,'support':support,'result':r,'mode':'synthetic_rules','external_actions':False}
def kapi(scores,critical=False):
    if any(k not in WEIGHTS or not isinstance(v,(int,float)) or not 0<=v<=100 for k,v in scores.items()): raise ValueError('Invalid score')
    coverage=sum(WEIGHTS[k] for k in scores)
    return {'coverage':coverage,'score':sum(WEIGHTS[k]*v for k,v in scores.items())/100 if coverage==100 else None,'release':False if critical else None}
def correction(db,record):
    required={'id','date','task','skill','error','rule','evidence','scope','root_cause','action','approval','regression','result'}
    if not required<=record.keys() or record.get('classification')!='synthetic': raise ValueError('Incomplete or non-synthetic correction')
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute('CREATE TABLE IF NOT EXISTS lessons(id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
        conn.execute('INSERT INTO lessons VALUES (?,?)',(record['id'],json.dumps(record,ensure_ascii=False)))
def main():
    p=argparse.ArgumentParser(); p.add_argument('input'); a=p.parse_args(); print(json.dumps(run(json.loads(Path(a.input).read_text(encoding='utf-8'))),ensure_ascii=False,indent=2))
if __name__=='__main__': main()
