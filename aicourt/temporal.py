"""Measure decoded-frame continuity without claiming aesthetic or motion quality."""
import json
import math
import subprocess
from fractions import Fraction
from pathlib import Path
from .media import inspect_video,digest

MAX_FRAMES=15000

def summarize_hashes(raw, expected_frames):
    """Parse FFmpeg framemd5, preserving stream timebase and every frame hash."""
    base=None
    records=[]
    for line in raw.splitlines():
        line=line.strip()
        if line.startswith('#tb 0:'):
            base=Fraction(line.split(':',1)[1].strip())
        elif line and not line.startswith('#'):
            fields=[x.strip() for x in line.split(',')]
            if len(fields)!=6 or fields[0]!='0' or len(fields[5])!=32:
                raise ValueError('Unexpected frame hash format')
            int(fields[5],16)
            records.append((int(fields[2]),fields[5]))
    if base is None or base<=0 or len(records)!=expected_frames or not records or len(records)>MAX_FRAMES:
        raise ValueError('Frame coverage incomplete')
    gaps=[float((b[0]-a[0])*base) for a,b in zip(records,records[1:])]
    if any(g<=0 for g in gaps):
        raise ValueError('Non-increasing decoded presentation timestamps')
    repeats=[i for i in range(1,len(records)) if records[i][1]==records[i-1][1]]
    longest=0;streak=0
    for i in range(1,len(records)):
        streak=streak+1 if records[i][1]==records[i-1][1] else 0
        longest=max(longest,streak)
    return {'decoded_frames':len(records),'adjacent_identical_pairs':len(repeats),
            'identical_pair_fraction':len(repeats)/max(1,len(records)-1),
            'longest_identical_frame_run':longest+1,
            'first_repeat_indices':repeats[:100],
            'timestamp_gap_min_seconds':min(gaps) if gaps else None,
            'timestamp_gap_max_seconds':max(gaps) if gaps else None,
            'limitations':['Frame hashes detect exact decoded duplicates, not near-duplicates.',
                           'Identical frames can be intentional holds.',
                           'Presentation timestamps and hash changes do not establish smooth motion or artistic quality.']}

def inspect_temporal(path):
    path=Path(path).resolve(strict=True)
    meta=inspect_video(path)
    n=meta['decoded_frames_reported']
    if not meta['strict_decode_passed'] or not math.isfinite(meta['duration_seconds']) or meta['duration_seconds']>120 or not 1<=n<=MAX_FRAMES:
        raise ValueError('Expected a strictly decodable clip up to 120 seconds and 15000 frames')
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-protocol_whitelist','file,pipe',
         '-i',str(path),'-map','0:v:0','-an','-sn','-dn','-fps_mode','passthrough',
         '-enc_time_base','demux','-threads','1','-frames:v',str(MAX_FRAMES+1),
         '-f','framemd5','pipe:1']
    raw=subprocess.run(cmd,check=True,capture_output=True,timeout=180).stdout.decode('ascii')
    if digest(path)!=meta['sha256']:
        raise ValueError('Input changed during temporal inspection')
    return {'media_sha256':meta['sha256'],**summarize_hashes(raw,n)}
