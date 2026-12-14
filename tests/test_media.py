import json,shutil,subprocess,tempfile,unittest
from pathlib import Path
from aicourt.media import inspect_video,make_case,digest
from aicourt.engine import Council,validate_case
class MediaTests(unittest.TestCase):
    def test_visual_gate_unanimous(self):
        c=make_case({'strict_decode_passed':True},'Review video')
        def stub(messages):
            return json.dumps({'vote':'approve','rationale':'Test double only','citations':['MEDIA-1'],'blockers':[],'unknowns':[],'corrections':[]})
        r=Council(stub).run(c)['result']
        self.assertEqual(r['calls'],32)
        self.assertEqual(r['status'],'BLOCKED')
        self.assertIn('Required visual review unavailable: text-only provider',r['blockers'])
    def test_visual_flag_type(self):
        with self.assertRaises(ValueError):validate_case({'question':'test','evidence':[],'required_visual_review':'false'})
    def test_case_discloses_limit(self):
        c=make_case({'fps_average':60},'Review')
        self.assertTrue(c['required_visual_review']);self.assertIn('No model has seen',c['evidence'][1]['text'])
    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'Optional FFmpeg tools not installed')
    def test_real_media(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'clip.mp4'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=teal:s=64x64:r=10:d=1','-c:v','mpeg4',str(p)],check=True,capture_output=True,timeout=30)
            m=inspect_video(p);self.assertEqual(m['sha256'],digest(p));self.assertEqual(m['decoded_frames_reported'],10);self.assertEqual(m['fps_average'],10);self.assertTrue(m['strict_decode_passed']);self.assertFalse(m['artistic_criteria_verified'])
    def test_non_mp4(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.txt';p.write_text('test')
            with self.assertRaises(ValueError):inspect_video(p)
