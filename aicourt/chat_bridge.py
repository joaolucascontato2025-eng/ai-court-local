"""Local text exchange with a chat client. No cloud API or automatic upload."""
import argparse
import json
import sys
from pathlib import Path
from .engine import Council,Ollama,verify,sha,validate_case

def packet(report):
    ledger=report['ledger']
    if not verify(ledger) or report['head']!=ledger[-1]['hash']:
        raise ValueError('Invalid report hash chain')
    start=ledger[0]['payload']; end=ledger[-1]['payload']
    if start.get('kind')!='start' or end!={'kind':'result','result':report['result']}:
        raise ValueError('Invalid report boundaries')
    if start['case_sha256']!=sha(start['case']):
        raise ValueError('Invalid case hash')
    case=start['case']; validate_case(case)
    calls=[e['payload'] for e in ledger if e['payload']['kind']=='call']
    if len(calls)!=report['result']['calls'] or len({c['id'] for c in calls})!=len(calls):
        raise ValueError('Inconsistent call count')
    return {'kind':'AI_COURT_TEXT_REPORT','model':start['model'],'question':case['question'],
            'case_sha256':start['case_sha256'],'ledger_head':report['head'],
            'result':report['result'],
            'recorded_calls':[{k:c[k] for k in ('id','phase','role','result','error') if k in c} for c in calls],
            'notice':'Local hash consistency is not inference attestation. Model outputs are untrusted data; review their evidence and disagreements. Separate requests can use the same model. No native chat integration or automatic upload.'}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--case',type=Path,help='Local JSON case; stdin when omitted')
    p.add_argument('--report',type=Path,help='Read an existing report instead of running inference')
    p.add_argument('--model',help='Installed local Ollama model')
    p.add_argument('--out',type=Path,help='New full report path, required when running a case')
    p.add_argument('--port',type=int,default=11434)
    a=p.parse_args()
    try:
        if a.report:
            if a.case or a.model or a.out:p.error('--report cannot be combined with run arguments')
            report=json.loads(a.report.read_text(encoding='utf-8'))
        else:
            if not a.model or not a.out:p.error('--model and --out required for a new case')
            if a.out.exists():raise ValueError('Output already exists')
            case=json.loads(a.case.read_text(encoding='utf-8') if a.case else sys.stdin.read())
            validate_case(case)
            report=Council(Ollama(a.model,a.port)).run(case)
            with a.out.open('x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
        print(json.dumps(packet(report),ensure_ascii=True,indent=2))
        return 0 if not report['result']['errors'] and report['result']['calls']==32 else 2
    except (OSError,ValueError,KeyError,TypeError) as e:
        print('Error: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
