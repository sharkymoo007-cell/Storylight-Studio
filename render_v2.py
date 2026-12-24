from runtime import CODE
"""Storylight worker. The caller owns scheduling and assigns a unique output per job."""
from pathlib import Path
import json
import math
import os
import shutil
import subprocess
import time
from PIL import Image
import numpy as np
from director import BLENDER, BASE, FF
from production import read, put

MODES = ('preview','shot','board','build','animatic','export','mix')
RANGES = dict(exposure=(-3,3),zoom=(.7,1.6),lantern=(0,3),samples=(1,64),
              shot=(1,1000000),frame=(1,100000000),voice_db=(-60,12),
              music_db=(-60,12),effects_db=(-60,12))
DEFAULTS = dict(mode='preview',shot=1,device='CPU',zoom=1,exposure=0,lantern=1,
                voice_db=0,music_db=0,effects_db=0)

def validate(options):
    if not isinstance(options,dict):
        raise ValueError('Render options must be an object.')
    unknown = set(options)-set(DEFAULTS)-set(RANGES)
    if unknown:
        raise ValueError('Unknown render options: '+', '.join(sorted(unknown)))
    opts={**DEFAULTS,**options}
    if opts['mode'] not in MODES or opts['device'] not in ('CPU','GPU'):
        raise ValueError('Unknown render mode or device.')
    for key,(low,high) in RANGES.items():
        if key not in opts:
            continue
        v=opts[key]
        if type(v) not in (int,float) or not low <= v <= high:
            raise ValueError(f'{key} must be between {low} and {high}.')
        if key in ('shot','frame','samples') and type(v) is not int:
            raise ValueError(f'{key} must be an integer.')
    return opts

def _check(cancelled):
    if cancelled():
        raise InterruptedError('Stopped. Completed frames are safe to resume.')

def _process(out,args,cancelled,tick=None):
    with (out/'render.log').open('ab') as log:
        proc=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
            cwd=out,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            while proc.poll() is None:
                _check(cancelled)
                if tick:
                    tick()
                time.sleep(.26)
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
        if proc.returncode:
            with (out/'render.log').open('rb') as error:
                error.seek(max(0,error.seek(0,2)-2400))
                detail=error.read().decode('utf8','replace').strip()[-650:]
            raise RuntimeError(f'{Path(args[0]).name} failed. See render.log. {detail}')

def _valid(path,size):
    try:
        with Image.open(path) as im:
            im.load()
            return im.size==size
    except (OSError,ValueError,SyntaxError):
        return False

def _copy(a,b):
    if b.exists() and b.stat().st_size==a.stat().st_size and b.stat().st_mtime_ns==a.stat().st_mtime_ns:
        return
    tmp=b.with_suffix(b.suffix+'.writing')
    shutil.copy2(a,tmp)
    tmp.replace(b)

def _blender(root,out,plan,opts,shot,targets,progress,cancelled):
    width,height=plan['width'],plan['height']
    size=(width//2,height//2) if opts['mode']=='preview' else (width,height)
    pending=[]
    for i,f in enumerate(targets):
        if i%16==0:
            _check(cancelled)
        if not _valid(out/'frames'/f'{f:05}.png',size):
            pending.append(f)
    if not pending:
        return
    stage=not (root/'studio.blend').is_file()
    if stage:
        # diorama's scene generation and image loop share an entry point.
        # Emptying the frame list stages the scene without rendering it twice.
        put(out/'storyboard.json',dict(plan,frames=[]))
    put(out/'worker.json',dict(options=opts,frames=pending,shot=shot,stage=stage,width=width,height=height))
    (out/'progress.txt').write_text('',encoding='ascii')
    args=[BLENDER,'-b','--factory-startup','--disable-autoexec']
    if not stage:
        args.append(root/'studio.blend')
    args.extend(['--python-exit-code','1','-P',CODE/'render_v2_blender.py','--',out])
    rendered=len(targets)-len(pending)
    prev=-1
    offset=0
    last=''
    def tick():
        nonlocal prev,offset,last,rendered
        with (out/'progress.txt').open('rb') as log:
            log.seek(offset)
            for line in log:
                if not line.endswith(b'\n'):
                    break
                offset+=len(line)
                rendered+=1
                last=line.decode('ascii').strip()
        count=rendered
        if count!=prev:
            label=f"{opts['device']} · {count}/{len(targets)} frames"
            if last:
                label+=' · frame '+last
            progress(.06+.64*count/len(targets),label)
            prev=count
    try:
        _process(out,args,cancelled,tick)
    finally:
        if stage:
            put(out/'storyboard.json',plan)
    for i,f in enumerate(pending):
        if i%16==0:
            _check(cancelled)
        if not _valid(out/'frames'/f'{f:05}.png',size):
            raise ValueError(f'Invalid frame {f}.')

def _mix(out,opts,duration,cancelled):
    args=[FF,'-nostdin','-v','error','-y']
    filters=[]; inputs=[]
    for stem in ('voice','music','effects'):
        src=out/(stem+'.wav')
        if not src.exists():
            continue
        args+=['-i',src]
        i=len(inputs)
        filters.append(f"[{i}:a]aresample=48000,volume={opts[stem+'_db']}dB,apad,atrim=duration={duration}[in{i}]")
        inputs.append(f'[in{i}]')
    if not inputs:
        raise ValueError('The project needs existing narration or another supplied audio track.')
    filters.append(''.join(inputs)+f'amix=inputs={len(inputs)}:normalize=0,alimiter=limit=0.95:level=false:latency=true[mixed]')
    _process(out,args+['-filter_complex',';'.join(filters),'-map','[mixed]','-c:a','pcm_s16le','mix.partial.wav'],cancelled)
    (out/'mix.partial.wav').replace(out/'mix.wav')

def _verify(out,plan,size,cancelled,silent):
    # Decode the final streams. Frame counts, duration and levels are measured, not inferred from files existing.
    movie=out/'film.partial.mp4'
    args=[FF,'-nostdin','-loglevel','error','-xerror','-y','-i',movie,
          '-map','0:v:0','-vf','scale=32:18','-fps_mode','passthrough','-pix_fmt','gray','-f','rawvideo','frames.raw',
          '-map','0:a:0','-ac','1','-ar','8000','-f','s16le','audio.raw']
    if silent:args=args[:args.index('frames.raw')+1]
    _process(out,args,cancelled)
    count=plan['shots'][-1]['last']; fps=plan['fps']
    if (out/'frames.raw').stat().st_size!=count*32*18:
        raise ValueError('Incorrect frame count.')
    minimum=255
    with (out/'frames.raw').open('rb') as src:
        for first in range(0,count,1024):
            _check(cancelled)
            images=np.frombuffer(src.read(1024*32*18),dtype=np.uint8).reshape(-1,32*18)
            levels=images.std(axis=1)
            minimum=min(minimum,float(levels.min()))
            if levels.min()<1:
                raise ValueError(f'Blank or solid image at frame {first+levels.argmin()+1}.')
    if silent:
        (out/'frames.raw').unlink()
        return dict(decoded=count,seconds=count/fps,audio_seconds=0,shots=len(plan['shots']),width=size[0],height=size[1],min_frame_contrast=round(minimum,2))
    duration=(out/'audio.raw').stat().st_size/16000
    if abs(duration-count/fps)>.12:
        raise ValueError('Audio and picture duration differ.')
    with (out/'audio.raw').open('rb') as src:
        if not any(any(buf) for buf in iter(lambda:src.read(65536),b'')):
            raise ValueError('The entire rendered track is silent.')
    for name in ('frames.raw','audio.raw'):
        (out/name).unlink()
    return dict(decoded=count,seconds=count/fps,audio_seconds=duration,shots=len(plan['shots']),
                width=size[0],height=size[1],min_frame_contrast=round(minimum,2))

def _encode(out,plan,opts,progress,cancelled):
    fps=plan['fps']; count=plan['shots'][-1]['last']; duration=count/fps
    progress(.77,'Mixing supplied audio')
    silent=plan.get('silent') and not any((out/f'{k}.wav').exists() for k in ('music','voice','effects'))
    if not silent:_mix(out,opts,duration,cancelled)
    args=[FF,'-nostdin','-y','-v','error','-xerror','-progress','encode.txt']
    animatic=opts['mode']=='animatic'
    size=(plan['width'],plan['height'])
    if animatic:
        # Hold three poses when available. A keyframe-only board holds one image per shot.
        lines=[]
        for shot in plan['shots']:
            a,b=shot['first'],shot['last']
            candidates=sorted(set((a,(a+b)//2,b)))
            candidates=[n for n in candidates if (out/f'frames/{n:05}.png').exists()]
            if a not in candidates:
                raise ValueError(f'No opening keyframe at {a}.')
            for f,z in zip(candidates,candidates[1:]+[b+1]):
                lines.extend([f"file 'frames/{f:05}.png'",f'option framerate {fps}',f'duration {(z-f)/fps:.9f}'])
        lines.extend([f"file 'frames/{f:05}.png'",f'option framerate {fps}'])
        (out/'poses.txt').write_text('\n'.join(lines),encoding='ascii')
        args+=['-f','concat','-safe','0','-i','poses.txt']
        w=min(640,size[0])
        size=(w,round(w*size[1]/size[0]/2)*2)
    else:
        args+=['-framerate',str(fps),'-start_number','1','-i','frames/%05d.png']
    if not silent:args+=['-i','mix.wav']
    sub=(out/'captions.srt').is_file()
    if sub:
        args+=['-i','captions.srt']
    args+=['-map','0:v:0']
    if not silent:args+=['-map','1:a:0']
    if sub:
        args+=['-map','1:s:0' if silent else '2:s:0','-c:s','mov_text','-metadata:s:s:0','language=eng','-disposition:s:0','0']
    if animatic:
        args+=['-vf',f'fps={fps},scale={size[0]}:{size[1]}']
    args+=['-t',f'{duration:.9f}','-c:v','libx264','-crf','16','-preset','veryfast','-pix_fmt','yuv420p',
           '-c:a','aac','-b:a','160k','-movflags','+faststart','film.partial.mp4']
    progress(.8,'Encoding timeline')
    def tick():
        path=out/'encode.txt'
        if path.exists():
            lines=[v[6:] for v in path.read_text().splitlines() if v.startswith('frame=')]
            if lines and lines[-1].strip().isdigit():
                n=min(count,int(lines[-1]))
                progress(.80+.14*n/count,f'Encoding frame {n}/{count}')
    _process(out,args,cancelled,tick)
    progress(.95,'Decoding and checking all frames and audio')
    stats=_verify(out,plan,size,cancelled,silent)
    _check(cancelled)
    (out/'film.partial.mp4').replace(out/'film.mp4')
    put(out/'verified.json',stats)
    return stats


def _sources(stems):
    """Allow only explicitly selected production recordings inside the workspace."""
    if stems is None:
        return {}
    if not isinstance(stems,dict) or not set(stems)<= {'music','effects'}:
        raise ValueError('Only music and effects stem overrides are supported.')
    sources={}
    workspace=BASE.resolve()
    for key,path in stems.items():
        candidate=Path(path)
        if candidate.anchor.startswith(('\\\\','//')):
            raise ValueError('Network paths are not allowed.')
        source=(workspace/candidate).resolve(strict=True)
        if (not source.is_relative_to(workspace) or
            source.relative_to(workspace).parts[:1] not in [('films',),('takes',),('assets',),('.storylight',)] or
            source.suffix.lower() not in ('.wav','.mp3') or not source.is_file()):
            raise ValueError('Choose a local WAV or MP3 from the Storylight library.')
        sources[key]=source
    return sources

def run(root,out,options,progress,cancelled,*,stems=None):
    """Create a new version or resume the exact same operation in its version directory."""
    root=Path(root).resolve(strict=True)
    out=Path(out).resolve()
    if root==out or root.is_relative_to(out):
        raise ValueError('Choose a new output directory.')
    opts=validate(options)
    sources=_sources(stems)
    mode=opts['mode']
    plan=read(root/'storyboard.json')
    shots=plan['shots']
    if not 1<=opts['shot']<=len(shots):
        raise ValueError('Shot number outside this production.')
    shot=shots[opts['shot']-1]
    frame=opts.get('frame',(shot['first']+shot['last'])//2)
    if mode=='preview' and not shot['first']<=frame<=shot['last']:
        raise ValueError('Preview frame outside selected shot.')
    if mode in ('shot','mix','export'):
        # Avoid an expensive shot re-render when other shots are still boards.
        present={int(f.stem) for f in (root/'frames').glob('*.png') if f.stem.isdigit()}
        for n in range(1,shots[-1]['last']+1):
            if mode=='shot' and shot['first']<=n<=shot['last']:
                continue
            if n not in present:
                raise ValueError(f'Missing source frame {n}. Select a complete cut or build the film first.')
    _check(cancelled)
    out.mkdir(exist_ok=True,parents=True)
    fingerprint={'root':str(root),'options':opts,'sources':{}}
    for name in ['studio.blend','storyboard.json','voice.wav','effects.wav','music.wav','captions.srt']:
        src=root/name
        if src.is_file():
            fingerprint['sources'][name]=[src.stat().st_size,src.stat().st_mtime_ns]
    for stem,src in sources.items():
        fingerprint['sources'][stem+'.wav']=[str(src.relative_to(BASE.resolve())),src.stat().st_size,src.stat().st_mtime_ns]
    lock=out/'render-request.json'
    if lock.exists():
        if read(lock)!=fingerprint:
            raise ValueError('Sources or render settings changed. Start a new version.')
    elif any((out/name).exists() for name in ('studio.blend','frames','film.mp4','storyboard.json')):
        raise ValueError('Output directory already contains another production.')
    else:
        put(lock,fingerprint)
    progress(.015,'Preparing an isolated version')
    for name in ('voice.wav','music.wav','effects.wav','captions.srt','story.txt','plan.json'):
        if name not in {key+'.wav' for key in sources} and (root/name).is_file():
            _copy(root/name,out/name)
    for stem,src in sources.items():
        # Decode a registered file as its declared audio format only. A disguised
        # playlist or container must never cause external media to be retrieved.
        temp=out/f'{stem}.partial.wav'
        _process(out,[FF,'-v','error','-nostdin','-y','-protocol_whitelist','file',
                     '-f',src.suffix[1:].lower(),'-i',src,'-map','0:a:0',
                     '-ar','48000','-c:a','pcm_s16le',temp],cancelled)
        temp.replace(out/f'{stem}.wav')
    if (root/'studio.blend').is_file() and not (out/'studio.blend').exists():
        _copy(root/'studio.blend',out/'studio.blend')
    put(out/'storyboard.json',plan)
    (out/'frames').mkdir(exist_ok=True)
    count=shots[-1]['last']
    targets=[]
    if mode=='preview':
        targets=[frame]
    elif mode=='shot':
        targets=list(range(shot['first'],shot['last']+1))
    elif mode=='build':
        targets=list(plan['frames'])
    elif mode=='board':
        targets=[s['first'] for s in shots]
    result=dict(mode=mode,frames=len(targets),shot=opts['shot'])
    if targets:
        _blender(root,out,plan,opts,shot,targets,progress,cancelled)
    _check(cancelled)
    if mode=='preview':
        _copy(out/f'frames/{frame:05}.png',out/'preview.png')
        result.update(file='preview.png',frame=frame)
    elif mode=='board':
        from PIL import ImageDraw
        cols=min(len(shots),3)
        sheet=Image.new('RGB',(320*cols,206*math.ceil(len(shots)/cols)),'#151b23')
        pen=ImageDraw.Draw(sheet)
        for i,n in enumerate(targets):
            x=i%cols*320;y=i//cols*206
            with Image.open(out/f'frames/{n:05}.png') as im:
                sheet.paste(im.resize((320,180)),(x,y))
            pen.text((x+8,y+185),f'SHOT {i+1:02}   /   {((n-1)/plan["fps"]):.2f} s',fill='#cde8d4')
        sheet.save(out/'preview.png')
        _copy(out/'preview.png',out/'board.png')
        result.update(file='preview.png')
    else:
        exclude=set(targets)
        if mode=='animatic':
            # An animatic is a sparse board. Do not duplicate thousands of
            # unreferenced high-resolution frames on every timing pass.
            preserved=sorted({f for b in shots for f in (b['first'],(b['first']+b['last'])//2,b['last'])})
        else:
            preserved=range(1,count+1)
        for i,n in enumerate(preserved):
            if n in exclude:
                continue
            if i%16==0:
                _check(cancelled)
            name=f'frames/{n:05}.png'
            if mode=='animatic' and not (root/name).exists():
                continue
            if n==1 or n%50==0:
                progress(.71+.05*n/count,f'Preserving existing frame {n}/{count}')
            if not (root/name).is_file():
                raise ValueError(f'Missing source frame {n}. Build the film first.')
            _copy(root/name,out/name)
        result.update(_encode(out,plan,opts,progress,cancelled))
        result.update(file='film.mp4',rendered=len(targets),frames=count)
    put(out/'render-result.json',result)
    progress(1,'Version ready')
    return result
