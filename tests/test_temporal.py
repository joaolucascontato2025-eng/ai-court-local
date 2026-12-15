import shutil,subprocess,tempfile,unittest
from pathlib import Path
from aicourt.temporal import summarize_hashes,inspect_temporal

class TemporalTests(unittest.TestCase):
    def sample(self):
        a='a'*32;b='b'*32
        return '#tb 0: 1/100\n'+''.join(f'0, {i}, {i}, 1, 100, {h}\n' for i,h in enumerate([a,a,b,b,b]))
    def test_repeats(self):
        r=summarize_hashes(self.sample(),5)
        self.assertEqual(r['adjacent_identical_pairs'],3)
        self.assertEqual(r['longest_identical_frame_run'],3)
        self.assertAlmostEqual(r['timestamp_gap_max_seconds'],.01)
    def test_incomplete(self):
        with self.assertRaises(ValueError):summarize_hashes(self.sample(),6)
    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg unavailable')
    def test_static_clip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'static.mp4'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=red:s=160x120:r=10:d=1','-c:v','mpeg4',str(p)],check=True,timeout=30)
            r=inspect_temporal(p)
            self.assertEqual(r['decoded_frames'],10)
            self.assertEqual(r['adjacent_identical_pairs'],9)
            self.assertAlmostEqual(r['timestamp_gap_max_seconds'],.1)
if __name__=='__main__':unittest.main()
