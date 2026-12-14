import copy,json,unittest
from aicourt.engine import Council,ROLES,verify,parse,validate_case,sha,Ollama
CASE={'question':'Should we test a cache?','evidence':[{'id':'E1','text':'Synthetic test data'}]}
def answer(**kw):
    d={'vote':'approve','rationale':'Test response only','citations':['E1'],'blockers':[],'unknowns':[],'corrections':[]};d.update(kw);return json.dumps(d)
class Stub:
    model='TEST_STUB_NOT_AI'
    def __init__(self, fn=lambda i,m:answer()):self.calls=[];self.fn=fn
    def __call__(self,m):self.calls.append(copy.deepcopy(m));return self.fn(len(self.calls),m)
class Tests(unittest.TestCase):
    def test_roles(self):self.assertEqual(len({r['id'] for r in ROLES}),15)
    def test_complete(self):
        s=Stub();d=Council(s).run(CASE);self.assertEqual(len(s.calls),32);self.assertEqual(d['result']['status'],'CANDIDATE_FOR_HUMAN_REVIEW');self.assertTrue(verify(d['ledger']))
    def test_blind(self):
        s=Stub();Council(s).run(CASE)
        for m in s.calls[:15]:
            self.assertEqual(len(m),2);self.assertIsNone(json.loads(m[1]['content'])['material'])
    def test_cross(self):
        s=Stub();Council(s).run(CASE)
        for m in s.calls[15:30]:
            x=json.loads(m[1]['content'])['material'];self.assertEqual(len(x),2);self.assertNotEqual(x[0]['alias'],x[1]['alias']);self.assertTrue(all(set(i)=={'alias','opinion'} for i in x))
    def test_unique_calls(self):
        d=Council(Stub()).run(CASE);ids=[e['payload']['id'] for e in d['ledger'] if e['payload']['kind']=='call'];self.assertEqual(len(set(ids)),32)
    def test_reject(self):self.assertEqual(Council(Stub(lambda i,m:answer(vote='reject') if i==1 else answer())).run(CASE)['result']['status'],'BLOCKED')
    def test_unknown(self):self.assertEqual(Council(Stub(lambda i,m:answer(vote='insufficient',unknowns=['missing benchmark']))).run(CASE)['result']['status'],'BLOCKED')
    def test_bad_json(self):self.assertEqual(Council(Stub(lambda i,m:'bad')).run(CASE)['result']['calls'],15)
    def test_review_failure(self):self.assertEqual(Council(Stub(lambda i,m:'bad' if i==16 else answer())).run(CASE)['result']['calls'],30)
    def test_audit_failure(self):self.assertEqual(Council(Stub(lambda i,m:'bad' if i==31 else answer())).run(CASE)['result']['calls'],31)
    def test_missing_evidence(self):
        with self.assertRaises(ValueError):parse(answer(citations=[]),{'E1'})
    def test_invalid_citation(self):
        with self.assertRaises(ValueError):parse(answer(citations=['E2']),{'E1'})
    def test_approve_blocker(self):
        with self.assertRaises(ValueError):parse(answer(blockers=['bad']),{'E1'})
    def test_approve_unknown(self):
        with self.assertRaises(ValueError):parse(answer(unknowns=['bad']),{'E1'})
    def test_unsupported_approval_retried_and_preserved(self):
        p=Stub(lambda i,m:answer(unknowns=['missing benchmark']) if i==1 else answer(vote='revise',unknowns=['missing benchmark']) if i==2 else answer())
        d=Council(p).run(CASE)
        self.assertEqual(len(p.calls),33)
        self.assertEqual(d['result']['calls'],32)
        self.assertEqual(d['result']['status'],'BLOCKED')
        self.assertEqual(d['result']['errors'],[])
        self.assertEqual(len(d['result']['policy_rejections']),1)
        event=d['ledger'][1]['payload']
        self.assertEqual(json.loads(event['retry']['rejected_raw'])['vote'],'approve')
        self.assertEqual(event['result']['vote'],'revise')
        self.assertNotEqual(event['id'],event['retry']['id'])
        self.assertTrue(verify(d['ledger']))
    def test_retry_cannot_approve(self):
        p=Stub(lambda i,m:answer(unknowns=['missing']) if i==1 else answer())
        d=Council(p).run(CASE)
        self.assertEqual(d['result']['status'],'BLOCKED')
        self.assertTrue(d['result']['errors'])
        self.assertEqual(len(p.calls),16)
        self.assertIsNone(d['result']['initial']['judge'])
    def test_duplicate_keys(self):
        with self.assertRaises(ValueError):parse('{"vote":"reject","vote":"approve"}',{'E1'})
    def test_invalid_vote(self):
        with self.assertRaises(ValueError):parse(answer(vote=[]),{'E1'})
    def test_invalid_list(self):
        with self.assertRaises(ValueError):parse(answer(citations=[{}]),{'E1'})
    def test_duplicate_evidence(self):
        with self.assertRaises(ValueError):validate_case({'question':'q','evidence':CASE['evidence']*2})
    def test_tamper(self):
        d=Council(Stub()).run(CASE);d['ledger'][1]['payload']['result']['vote']='reject';self.assertFalse(verify(d['ledger']))
    def test_delete_event(self):
        d=Council(Stub()).run(CASE);del d['ledger'][2];self.assertFalse(verify(d['ledger']))
    def test_hash(self):self.assertEqual(sha({'x':1,'y':2}),sha({'y':2,'x':1}))
    def test_port(self):
        with self.assertRaises(ValueError):Ollama('x',0)
    def test_case_limit(self):
        with self.assertRaises(ValueError):validate_case({'question':'x'*8001,'evidence':[]})
if __name__=='__main__':unittest.main()
