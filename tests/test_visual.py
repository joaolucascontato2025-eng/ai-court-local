import json, tempfile, unittest, shutil, subprocess, base64, hashlib
from pathlib import Path
from unittest.mock import patch
from aicourt.visual import parse_observation, sample_frames, review
from aicourt.engine import verify
IDS=['F01','F02','F03']
def response(ids=IDS):
    return {'observations':[{'frame':i,'observation':'Synthetic observation'} for i in ids],
            'unknowns':['Temporal motion'], 'corrections':[]}
class Provider:
    model='test-double'
    def __init__(self):self.calls=[]
    def _request(self,messages,schema):
        self.calls.append(messages)
        return json.dumps(response())
class VisualTests(unittest.TestCase):
    def test_response_valid(self):self.assertEqual(parse_observation(json.dumps(response()),IDS),response())
    def test_duplicate_frame(self):
        with self.assertRaises(ValueError):parse_observation(json.dumps(response(['F01','F01','F03'])),IDS)
    def test_missing_frame(self):
        with self.assertRaises(ValueError):parse_observation(json.dumps(response(IDS[:2])),IDS)
    def test_unknown_frame(self):
        with self.assertRaises(ValueError):parse_observation(json.dumps(response(['F01','F02','X'])),IDS)
    def test_empty_observation(self):
        p=response();p['observations'][0]['observation']=''
        with self.assertRaises(ValueError):parse_observation(json.dumps(p),IDS)
    def test_independent_image_requests_never_release(self):
        frames=[{'id':i,'requested_seconds':n,'sha256':i,'image':str(n)} for n,i in enumerate(IDS)]
        p=Provider()
        with patch('aicourt.visual.sample_frames',return_value=({'sha256':'media'},frames)):
            report=review('video',p,'Review')
        self.assertEqual(len(p.calls),15)
        self.assertEqual(len({m[0]['content'] for m in p.calls}),15)
        self.assertTrue(all(m[1]['images']==['0','1','2'] for m in p.calls))
        self.assertEqual(report['result']['valid_reviewers'],15)
        self.assertEqual(report['result']['status'],'BLOCKED')
        self.assertTrue(verify(report['ledger']))
    def test_count_limit(self):
        with self.assertRaises(ValueError):sample_frames('missing.mp4',9)
    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg unavailable')
    def test_actual_frames(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'clip.mp4'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=160x120:rate=10:duration=3','-c:v','mpeg4',str(p)],check=True,timeout=30)
            meta,frames=sample_frames(p)
            self.assertEqual(len(frames),3)
            self.assertEqual(len({f['sha256'] for f in frames}),3)
            for f in frames:
                raw=base64.b64decode(f['image'])
                self.assertEqual(hashlib.sha256(raw).hexdigest(),f['sha256'])
                self.assertTrue(raw.startswith(b'\x89PNG'))
if __name__=='__main__':unittest.main()
