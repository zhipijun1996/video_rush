"""Encode video-only evidence if Godot reported only late shutdown leaks.

The game's standard film.py rejects any engine ERROR, even after the last
captured frame. Keep the untouched log, refuse early/unrecognized errors,
and verify the exact take before allowing this silent narration source.
"""
import re
import subprocess
import sys
from pathlib import Path


def check(folder):
    log=(folder/'log').read_text()
    result='AFTERWIND high ok=true t=2075 flags=15 seeds=1 shots=8 hits=2 falls=0 dead=1'
    before,found,after=log.partition(result)
    errors=[line.strip() for line in after.splitlines() if 'ERROR:' in line]
    if not found or 'ERROR:' in before or len(errors)!=1 or not re.fullmatch(
            r'ERROR: \d+ resources still in use at exit \(run with --verbose for details\)\.',errors[0]):
        raise ValueError('Unrecognized capture failure; inspect the original log')
    if {x.name for x in folder.glob('*.jpg')}!={f'{i:05d}.jpg' for i in range(1,1038)}:
        raise ValueError('Incomplete or unexpected frame set')
    print('Godot reported a resource leak after route completion. Keeping original log and video only.')


if __name__=='__main__':
    src=Path(sys.argv[1])
    check(src)
    subprocess.run(['ffmpeg','-v','error','-xerror','-y','-framerate','30','-start_number','1',
                    '-i',src/'%05d.jpg','-vf','scale=in_range=full:out_range=tv,format=yuv420p',
                    '-an','-c:v','libx264','-preset','veryfast','-crf','18','-threads','3',
                    '-movflags','+faststart',sys.argv[2]],check=True)
