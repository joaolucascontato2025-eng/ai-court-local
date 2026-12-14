import argparse,json,sys,subprocess
from pathlib import Path
from .engine import Council,Ollama,verify,sha
from .media import inspect_video,make_case

def main():
    p=argparse.ArgumentParser(prog='aicourt'); sub=p.add_subparsers(dest='command',required=True)
    r=sub.add_parser('run');r.add_argument('case',type=Path);r.add_argument('--model',required=True);r.add_argument('--port',type=int,default=11434);r.add_argument('--out',type=Path,required=True)
    m=sub.add_parser('media');m.add_argument('video',type=Path);m.add_argument('--question',required=True);m.add_argument('--out',type=Path,required=True)
    v=sub.add_parser('verify');v.add_argument('report',type=Path);v.add_argument('--expected-head')
    a=p.parse_args()
    try:
        if a.command=='media':
            if a.out.exists(): raise ValueError('Output already exists; use a new path')
            case=make_case(inspect_video(a.video),a.question)
            with a.out.open('x',encoding='utf-8') as f: json.dump(case,f,ensure_ascii=False,indent=2)
            print('Technical evidence created; visual release blocked until independent visual review.')
            return 0
        if a.command=='run':
            if a.out.exists(): raise ValueError('Output already exists; use a new path')
            case=json.loads(a.case.read_text(encoding='utf-8'))
            report=Council(Ollama(a.model,a.port)).run(case)
            with a.out.open('x',encoding='utf-8') as f: json.dump(report,f,ensure_ascii=False,indent=2)
            print(json.dumps({k:report['result'][k] for k in ('status','calls','errors')},ensure_ascii=False));print('Ledger head:',report['head'])
            return 0 if report['result']['status']=='CANDIDATE_FOR_HUMAN_REVIEW' else 2
        d=json.loads(a.report.read_text(encoding='utf-8'))
        valid=(verify(d['ledger']) and d['head']==d['ledger'][-1]['hash'] and d['ledger'][-1]['payload']=={'kind':'result','result':d['result']} and (not a.expected_head or a.expected_head==d['head']))
        print('Ledger consistent' if valid else 'Ledger invalid');return 0 if valid else 2
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print(f'Error: {e}',file=sys.stderr);return 2
if __name__=='__main__': raise SystemExit(main())
