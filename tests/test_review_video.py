import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from aicourt.review_video import run
from aicourt.engine import Ledger,verify

class TextProvider:
    model='test-double'
    def __call__(self,messages):
        evidence=json.loads(messages[1]['content'])['case']['evidence']
        return json.dumps({'vote':'insufficient','rationale':'Test double only','citations':[evidence[0]['id']],'blockers':[],'unknowns':['Missing temporal quality evidence'],'corrections':[]})
class CombinedTests(unittest.TestCase):
    def test_combined_evidence_remains_blocked(self):
        ledger=Ledger()
        ledger.add({'kind':'visual_start','media':{'sha256':'fixture'}})
        result={'valid_reviewers':15,'errors':[],'observations':{'judge':{'observations':[],'unknowns':[],'corrections':[]}}}
        ledger.add({'kind':'visual_result','result':result})
        visual={'result':result,'ledger':ledger.events,'head':ledger.events[-1]['hash']}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'clip.mp4';p.write_bytes(b'fixture')
            with patch('aicourt.review_video.digest',return_value='fixture'),patch('aicourt.review_video.inspect_temporal',return_value={'media_sha256':'fixture','decoded_frames':3}),patch('aicourt.review_video.review',return_value=visual):
                report=run(p,'Review video',TextProvider(),object())
        self.assertEqual(report['result']['status'],'BLOCKED')
        self.assertEqual(report['result']['text_calls'],32)
        self.assertEqual(report['result']['visual_reviewers'],15)
        self.assertTrue(verify(report['ledger']))
        self.assertEqual(report['ledger'][0]['payload']['visual_head'],visual['head'])
if __name__=='__main__':unittest.main()
