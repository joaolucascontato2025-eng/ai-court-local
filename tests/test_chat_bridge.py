import json,unittest
from aicourt.engine import Council
from aicourt.chat_bridge import packet
class Stub:
    model='test-double'
    def __call__(self,m):
        return json.dumps({'vote':'insufficient','rationale':'Synthetic test only','citations':[],'blockers':[],'unknowns':['Missing evidence'],'corrections':[]})
class ChatBridgeTests(unittest.TestCase):
    def report(self):
        return Council(Stub()).run({'question':'Public synthetic test','evidence':[]})
    def test_export(self):
        p=packet(self.report())
        self.assertEqual(p['kind'],'AI_COURT_TEXT_REPORT')
        self.assertEqual(len(p['recorded_calls']),32)
        self.assertEqual(p['result']['status'],'BLOCKED')
        self.assertEqual(p['model'],'test-double')
    def test_reject_tampering(self):
        d=self.report();d['head']='wrong'
        with self.assertRaises(ValueError):packet(d)
    def test_reject_result_mismatch(self):
        d=self.report();d['result']=dict(d['result'],status='CANDIDATE_FOR_HUMAN_REVIEW')
        with self.assertRaises(ValueError):packet(d)
if __name__=='__main__':unittest.main()
