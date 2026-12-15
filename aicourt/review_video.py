"""Local unified video evidence review; never authorizes release."""
import argparse
import json
from pathlib import Path
from .engine import Council,Ollama,Ledger,verify,sha
from .media import CRITERIA,digest
from .temporal import inspect_temporal
from .visual import review

def run(video,question,text_provider,visual_provider):
    if not isinstance(question,str) or not question.strip() or len(question)>4000:
        raise ValueError('Question must have 1–4000 characters')
    video=Path(video).resolve(strict=True)
    original=digest(video)
    temporal=inspect_temporal(video)
    visual=review(video,visual_provider,question)
    if temporal['media_sha256']!=original or visual['ledger'][0]['payload']['media']['sha256']!=original or digest(video)!=original:
        raise ValueError('Video changed across evidence stages')
    if not verify(visual['ledger']) or visual['head']!=visual['ledger'][-1]['hash']:
        raise ValueError('Visual ledger integrity failure')
    evidence=[{'id':'TIME','text':json.dumps(temporal,ensure_ascii=False)},
              {'id':'LIMITS','text':'Sparse image observations are not verified facts. Full motion, sound, marketing effect and artistic criteria remain unverified. Required criteria: '+', '.join(CRITERIA)+'. No numeric scores are certified.'},
              {'id':'VISUAL-STATUS','text':json.dumps({'valid_reviewers':visual['result']['valid_reviewers'],'errors':visual['result']['errors']},ensure_ascii=False)[:2000]}]
    for role,result in visual['result']['observations'].items():
        raw=json.dumps(result,ensure_ascii=False)
        evidence.append({'id':'VIS-'+role,'text':raw if len(raw)<=1000 else raw[:1000]+' [EXCERPT; see complete visual report]'})
    case={'question':question,'evidence':evidence,'required_visual_review':True}
    text=Council(text_provider).run(case)
    if not verify(text['ledger']) or text['head']!=text['ledger'][-1]['hash']:
        raise ValueError('Text ledger integrity failure')
    result={'status':'BLOCKED','visual_reviewers':visual['result']['valid_reviewers'],
            'text_calls':text['result']['calls'],'visual_errors':visual['result']['errors'],
            'text_errors':text['result']['errors'],
            'limitations':['Sampled images plus exact duplicate metrics do not prove continuous visual quality.',
                           'No automatic release, verified artistic scores or audiovisual certification.']}
    ledger=Ledger()
    ledger.add({'kind':'video_review','media_sha256':original,'question':question,
                'temporal_sha256':sha(temporal),'visual_head':visual['head'],'text_head':text['head']})
    ledger.add({'kind':'video_result','result':result})
    return {'result':result,'temporal':temporal,'visual':visual,'text':text,
            'ledger':ledger.events,'head':ledger.events[-1]['hash']}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video',type=Path);p.add_argument('--question',required=True)
    p.add_argument('--text-model',required=True);p.add_argument('--visual-model',required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if a.out.exists():p.error('Output exists')
    report=run(a.video,a.question,Ollama(a.text_model),Ollama(a.visual_model,timeout=180))
    with a.out.open('x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
    print(json.dumps(report['result'],ensure_ascii=False))
    return 2
if __name__=='__main__':raise SystemExit(main())
