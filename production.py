"""Codex production interface. Start the project before producing narration."""
from director import FF,clock,cmd
import argparse,datetime,json,math,shutil,textwrap,time,traceback,wave
from pathlib import Path
import numpy as np

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def put(path,data):
    tmp=path.with_suffix('.writing')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    tmp.replace(path)

def sync(root,plan,audio,cuts,quality):
    w,fps,samples={'Draft':(640,8,2),'Standard':(960,12,4),'HD':(1280,24,8)}[quality]
    shots=plan['shots']
    if len(cuts)!=len(shots)-1:raise ValueError('Supply one cut time between each pair of shots')
    cmd([FF,'-y','-v','error','-i',audio.resolve(),'-ar','48000','-ac','1','-c:a','pcm_s16le','take.wav'],root)
    with wave.open(str(root/'take.wav')) as src:
        raw=src.readframes(src.getnframes())
    total=math.ceil(len(raw)*fps/96000)
    marks=[0]+[round(c*fps) for c in cuts]+[total]
    captions=[]
    for i,b in enumerate(shots):
        a,z=marks[i:i+2]
        if z-a<2 or z>total:raise ValueError('Invalid cut at shot '+str(i+1))
        segment=np.frombuffer(raw[a*96000//fps:z*96000//fps],'<i2').astype(float)
        if np.sqrt(np.mean(segment**2))<12:raise ValueError('Silent narration at shot '+str(i+1))
        b.update(first=a+1,last=z)
        parts=textwrap.wrap(b['text'],40,break_on_hyphens=False)
        for j,part in enumerate(parts):
            start,end=[clock((a+math.ceil((z-a)*k/len(parts)))/fps) for k in (j,j+1)]
            captions.append(f'{len(captions)+1}\n{start} --> {end}\n{part}\n\n')
    with wave.open(str(root/'voice.wav'),'wb') as out:
        out.setparams((1,2,48000,0,'NONE','NONE'))
        out.writeframes(raw.ljust(total*96000//fps,b'\0'))
    (root/'captions.srt').write_text(''.join(captions),encoding='utf8')
    reserved={b['first'] for b in shots}
    plan.update(width=w,height=w*9//16,fps=fps,samples=samples,frames=sorted(reserved)+[f for f in range(1,total+1) if f not in reserved])
    put(root/'storyboard.json',plan)
    return plan
