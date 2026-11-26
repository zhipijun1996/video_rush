"""Reproducible narrated Demo retrospective, including original quiet score."""
import array
import math
import os
from pathlib import Path
import wave
from video_rush.common import ROOT,read,write,sha
from video_rush.pipeline import produce


def make_score(path,seconds=300,rate=24000):
    """Authored D-minor piano-like arpeggio, no samples or borrowed melody."""
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    beat=60/76
    chords=[(50,57,62,65),(46,53,58,62),(53,60,65,69),(48,55,60,64)]
    pattern=[0,2,1,3,2,1,3,2]
    # Notes decay across boundaries; sample index and recipe are deterministic.
    data=array.array('h',[0])*int(seconds*rate)
    def note(t,midi,amp,decay):
        hz=440*2**((midi-69)/12)
        start=round(t*rate)
        for j in range(min(round(2.6*rate),len(data)-start)):
            p=j/rate
            env=(1-math.exp(-p*90))*math.exp(-p*decay)
            value=(math.sin(2*math.pi*hz*p)+.24*math.sin(2*math.pi*2*hz*p)+.08*math.sin(2*math.pi*3*hz*p))*env
            data[start+j]+=round(value*amp)
    for step in range(math.ceil(seconds/(beat/2))):
        chord=chords[(step//16)%4]
        note(step*beat/2,chord[pattern[step%8]]+12,2000 if step%2 else 2600,2.2)
        if step%8==0:note(step*beat/2,chord[0]-12,1800,1.3)
    for i in range(len(data)):
        t=i/rate;data[i]=round(data[i]*min(1,t/2,max(0,(seconds-t)/4)))
    if data.itemsize!=2:raise ValueError('PCM must be 16-bit')
    if __import__('sys').byteorder!='little':data.byteswap()
    with wave.open(str(path),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(data.tobytes())
    return path


def main():
    spec=read(ROOT/'episodes/ep017.json');path=ROOT/'build/music/ep017-original.wav'
    if not path.exists():make_score(path)
    spec['music_asset']=dict(path=str(path.relative_to(ROOT)),sha256=sha(path),source='Original procedural composition: tools/ep017_job.py make_score; 76 BPM D minor, four authored chords and arpeggio, additive synthesis; no external samples.',license_status='Original generated Video Rush score; authorized project use. No third-party music or recorded performance.')
    output=ROOT/'build/episodes/ep017'
    # Include the actual source music in the stage/delivery manifests.
    import shutil
    (output/'source-evidence').mkdir(parents=True,exist_ok=True)
    shutil.copyfile(path,output/'source-evidence/ep017-original-score.wav')
    write(ROOT/'build/ep017-runtime.json',spec)
    os.environ.setdefault('VIDEO_RUSH_EPISODE_ARCHIVES',str(ROOT/'build/episode-archives'))
    produce(ROOT/'build/ep017-runtime.json',ROOT/'build/source',output=output)
    # Keep the source audio; delivery can be reconstructed after old Artifacts expire.
    from tools.phone_preview import make
    make(output,ROOT/'build/phone-ep017/失序之钟_地基没打好_手机成片.mp4',copy_audio=True)


if __name__=='__main__':main()
