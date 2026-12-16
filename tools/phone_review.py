"""Small full review and larger text in chapter-sized clips, from a verified master."""
import argparse
import json
from pathlib import Path
import subprocess
from video_rush.common import probe, read, sha, write


def make(source, output, breaks):
    source, output = Path(source), Path(output)
    movie = source/'final.mp4'
    report = read(source/'report.json')
    timeline = read(source/'storyboard.json')
    digest = sha(movie)
    if not (report['technical']['passed'] and report['final']['sha256'] ==
            read(source/'delivery.json')['files']['final.mp4'] == digest):
        raise ValueError('Use a verified master')
    points = {s['id']: s['start'] for s in timeline['shots']}
    cuts = [points[key] for key in breaks]
    if not cuts or sorted(set(cuts)) != cuts or cuts[0] <= 0 or timeline['fps'] != 30:
        raise ValueError('Use increasing interior shot IDs on a 30fps timeline')
    frames = [round(t*30) for t in cuts]
    marks = ','.join(map(str, frames))
    keyframes = 'expr:' + '+'.join(f'eq(n,{frame})' for frame in frames)
    output.mkdir(parents=True, exist_ok=True)
    small = output/'review.mp4'
    opts = ['-map','0:v:0','-map','0:a:0','-c:v','libx264','-threads','3',
            '-pix_fmt','yuv420p','-preset','veryfast','-c:a','aac','-ac','1']
    # Reserve space for the AAC track, index and encoder variability.
    bitrate = min(190, int(7_400_000*8/1000/timeline['duration'] - 52))
    if bitrate < 115:
        raise ValueError('This review profile only supports short episodes')
    subprocess.run(['ffmpeg','-nostdin','-y','-v','error','-i',movie,
                    *opts,'-vf','fps=20,scale=640:360:flags=lanczos','-b:v',f'{bitrate}k',
                    '-maxrate','320k','-bufsize','480k','-b:a','52k','-ar','32000',
                    '-movflags','+faststart',small,
                    *opts,'-vf','scale=854:480:flags=lanczos,setsar=1',
                    '-b:v','370k','-maxrate','475k','-bufsize','700k','-b:a','72k','-ar','48000',
                    '-bf','0','-force_key_frames',keyframes,'-f','segment','-segment_frames',marks,
                    '-reset_timestamps','1','-segment_start_number','1',
                    '-segment_format_options','movflags=+faststart',output/'part-%d.mp4'],check=True)
    parts=[output/f'part-{i+1}.mp4' for i in range(len(cuts)+1)]
    result={'master_sha256':digest, 'files':{}}
    bounds=[0,*cuts,timeline['duration']]
    for i,path in enumerate([small,*parts]):
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',path,'-f','null','-'],check=True)
        video,audio=probe(path)['streams'][:2]
        start,end=(0,timeline['duration']) if not i else (bounds[i-1],bounds[i])
        if not (video['codec_name']=='h264' and audio['codec_name']=='aac'
                and abs(float(audio['duration'])-(end-start))<.10
                and abs(float(video['duration'])-(end-start))<.05
                and (not i or int(video['nb_frames'])==round(end*30)-round(start*30))
                and path.stat().st_size < (5_000_000 if i else 8_000_000)):
            raise ValueError(f'Check review file {path.name}')
        result['files'][path.name]=dict(start=start,end=end,bytes=path.stat().st_size,
                                        sha256=sha(path),frames=int(video['nb_frames']))
    write(output/'review.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('breaks',nargs='+')
    args=parser.parse_args()
    make(args.source,args.output,args.breaks)
