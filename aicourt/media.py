"""Local MP4 evidence intake. Technical measurements are not artistic judgments."""
import hashlib
import json
import shutil
import subprocess
from fractions import Fraction
from pathlib import Path

CRITERIA = ('art_direction','fluidity','transitions','creativity','typography',
            'lighting','depth','composition','brand','commercial_clarity',
            'cinematic_finish','technical_integrity')

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024), b''): h.update(block)
    return h.hexdigest()

def inspect_video(path):
    path=Path(path).resolve(strict=True)
    if not path.is_file() or path.suffix.lower()!='.mp4':
        raise ValueError('Select a local MP4 file')
    if not shutil.which('ffprobe') or not shutil.which('ffmpeg'):
        raise ValueError('FFmpeg and FFprobe are required for media intake')
    before=digest(path)
    args=['ffprobe','-v','error','-protocol_whitelist','file,pipe','-select_streams','v:0','-count_frames',
          '-show_entries','stream=codec_name,width,height,avg_frame_rate,nb_read_frames,duration:format=duration','-of','json',str(path)]
    data=json.loads(subprocess.run(args,check=True,capture_output=True,timeout=120).stdout)
    if not data.get('streams'): raise ValueError('No video stream')
    s=data['streams'][0]
    rate=float(Fraction(s['avg_frame_rate']))
    if rate<=0: raise ValueError('Invalid frame rate')
    duration=float(s.get('duration',data['format']['duration']))
    frames=int(s['nb_read_frames'])
    if duration<=0 or frames<=0: raise ValueError('Invalid duration or frame count')
    # Strict decode of selected video stream; no output artifact is produced.
    dec=subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-protocol_whitelist','file,pipe','-i',str(path),'-map','0:v:0','-f','null','-'],capture_output=True,timeout=120)
    if before!=digest(path): raise ValueError('Input changed during inspection')
    return {'sha256':before,'bytes':path.stat().st_size,'codec':s['codec_name'],
            'width':s['width'],'height':s['height'],'fps_average':rate,
            'duration_seconds':duration,'decoded_frames_reported':frames,
            'strict_decode_passed':dec.returncode==0,
            'artistic_criteria_verified':False}

def make_case(metrics, question):
    return {'question':question,'required_visual_review':True,'evidence':[
        {'id':'MEDIA-1','text':json.dumps(metrics,ensure_ascii=False,sort_keys=True)},
        {'id':'MEDIA-2','text':'Only technical metadata and decode checks supplied. No model has seen the video. Visual quality and marketing effectiveness are unverified. Do not award artistic scores from these facts.'},
        {'id':'MEDIA-3','text':'Required criteria: '+', '.join(CRITERIA)+'. Each requires at least 99/100 for founder review. No averaging; missing evidence blocks release.'}]}
