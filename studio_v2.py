"""Storylight Studio. Loopback-only dashboard with per-session URL and strict media routes."""
import sys,time,json,re,os,threading,subprocess,webbrowser,secrets,traceback,urllib.parse
from http.server import ThreadingHTTPServer
from pathlib import Path
import psutil
from runtime import CODE, settings
import studio,engine_v2 as e
from engine_v2 import BASE,dbopen,one,project,rows,base,HOME
from functools import lru_cache
from io import BytesIO
from PIL import Image, ImageOps, ImageDraw

@lru_cache(128)
def small_poster(path,modified):
    with Image.open(path) as src:
        thumb=ImageOps.fit(src.convert('RGB'),(400,225),method=Image.Resampling.LANCZOS)
    buf=BytesIO()
    thumb.save(buf,'JPEG',quality=86)
    return buf.getvalue()

def library_poster(pr):
    folder=base(pr)
    plan=e.plan_of(folder)
    shots=plan['shots']
    b=shots[min(len(shots)-1,len(shots)*2//3)]
    if b.get('last'):
        for f in ((b['first']+b['last'])//2,b['first'],1):
            path=folder/'frames'/f'{f:05}.png'
            if path.is_file() and path.resolve().is_relative_to(BASE.resolve()):
                return small_poster(path,path.stat().st_mtime_ns)
    for name in ('preview.png','board.png'):
        path=folder/name
        if path.is_file() and path.resolve().is_relative_to(BASE.resolve()):
            return small_poster(path,path.stat().st_mtime_ns)
    # Unrendered projects have no frame yet. Use the planned cast palette.
    image=Image.new('RGB',(400,225),'#1a2429')
    pen=ImageDraw.Draw(image)
    for i,a in enumerate(plan['actors'][:4]):
        x=205+i*46
        pen.ellipse((x,42-i*13,x+164,206-i*13),fill='#'+a['paint'])
    pen.text((23,161),'DRAFT',fill='#dcf3ed',font_size=24)
    pen.text((24,191),str(len(shots))+' shots',fill='#acb8bd',font_size=16)
    buf=BytesIO()
    image.save(buf,'JPEG',quality=85)
    return buf.getvalue()

metrics={}
def gpu_monitor():
    if os.name!='nt':return
    # Peak engine occupancy (sum across processes on that engine), reported by Windows.
    cmd="""$ErrorActionPreference='Stop'; Get-Counter '\\GPU Engine(*)\\Utilization Percentage' -Continuous -SampleInterval 3 | ForEach-Object {
    $busy=@{}
    foreach ($c in $_.CounterSamples) {if ($c.CookedValue -gt 0) { $id=$c.InstanceName -replace '^pid_\\d+_',''; $busy[$id]+=$c.CookedValue }}
    $v=($busy.Values | Measure-Object -Maximum).Maximum
    [Console]::WriteLine([int]$v)
    }"""
    global counter_process
    p=counter_process=subprocess.Popen(['powershell.exe','-NoProfile','-NonInteractive','-Command',cmd],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW,text=True)
    try:
        for v in p.stdout:
            if v.strip().isdigit():metrics.update(gpu=min(100,int(v)))
    finally:
        if p.poll() is None:p.terminate()
def sample(stop):
    psutil.cpu_percent()
    while not stop.wait(1):
        mem=psutil.virtual_memory()
        metrics.update(cpu=psutil.cpu_percent(),ram=mem.percent,used=round(mem.used/2**30,1),total=round(mem.total/2**30),free=round(psutil.disk_usage(str(BASE)).free/2**30))
def snapshot(k=None):
    with dbopen() as db:
        items=e.summary(db)
        if not items:return dict(items=[])
        pr=project(db,k or items[0]['id'])
        data=e.inspect(db,pr)
        data['defaults']={k:settings[k] for k in ('quality','device')}
        data['queue']=e.joblist(db)
        data['items']=items
        r=base(pr)
        data['project']['mix']=json.loads(pr['mix'])
        data['stats']=metrics.copy()
        data['cleanOriginal']=(base(pr,0)/'clean.mp4').is_file()
        data['originalFilm']=(base(pr,0)/'film.mp4').is_file()
        data['sourceFilm']=(base(pr,0)/'film.mp4').is_file()
        if pr['selected']:
            j=one(db,'SELECT parent FROM jobs WHERE id=?',pr['selected'])
            data['sourceFilm']=(base(pr,j['parent'])/'film.mp4').is_file()
        data['catalog']=studio.get(BASE/'viewport/catalog.json',[])
        data['archives']=[a.name for a in (HOME/'archives').glob(pr['id']+'-*.zip')]
        data['original']=str(base(pr).relative_to(BASE)).replace('\\','/')
        data['wave']=[]
        path=r/'voice.wav'
        if path.exists():
            try:data['wave']=studio.waveform(path,path.stat().st_mtime_ns)
            except Exception:pass
        for j in data['jobs']:
            if j['state']=='running':
                path=e.VERSIONS/str(j['id'])/'progress.txt'
                if path.exists():
                    lines=path.read_text().split()
                    if lines and lines[-1].isdigit():j['live']=int(lines[-1])
        return data
MIME={'.mp4':'video/mp4','.wav':'audio/wav','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp','.mp3':'audio/mpeg','.js':'text/javascript','.css':'text/css','.html':'text/html; charset=utf-8','.glb':'model/gltf-binary','.bin':'application/octet-stream','.json':'application/json','.srt':'text/plain; charset=utf-8','.zip':'application/zip'}
class Handler(studio.Handler):
    def sendfile(self,file):
        if not file.is_file() or not any(file.resolve().is_relative_to(root) for root in (BASE,CODE)) or file.suffix not in MIME:return self.send_error(404)
        n=file.stat().st_size
        a,z=0,n-1
        m=re.fullmatch('bytes=([0-9]+)-([0-9]*)',self.headers.get('Range',''))
        if m:
            a=int(m[1]);z=min(z,int(m[2] or z))
            if a>z:return self.send_error(416)
        self.send_response(206 if m else 200)
        if m:self.send_header('Content-Range',f'bytes {a}-{z}/{n}')
        self.send_header('Cache-Control','private, max-age=600' if file.suffix in ('.glb','.png','.jpg') else 'no-cache')
        self.send_header('Content-Type',MIME[file.suffix])
        self.send_header('Content-Length',str(z-a+1));self.send_header('Accept-Ranges','bytes')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','SAMEORIGIN')
        self.end_headers()
        try:
            with file.open('rb') as source:
                source.seek(a)
                while a<=z:
                    data=source.read(min(z-a+1,131072))
                    if not data:break
                    self.wfile.write(data);a+=len(data)
        except ConnectionError:pass
    def do_GET(self):
        if not self.authorized():return self.send_error(404)
        url=urllib.parse.urlsplit(self.path);path=url.path.split('/')[2:]
        if not all(re.fullmatch('[a-zA-Z0-9_.-]*',s) and s not in ('.','..') for s in path):return self.send_error(404)
        if path==['']:return self.sendfile(CODE/'studio_v2.html')
        if path[0] in ('studio_v2.js','studio_v2.css'):return self.sendfile(CODE/path[0])
        if path[0]=='viewport' and path[-1].split('.')[-1] in ('glb','html','bin','js','css','json','jpg','png','webp'):
            root=BASE if path[-1].endswith('.glb') or path[-1]=='catalog.json' else CODE
            return self.sendfile(root.joinpath(*path))
        if len(path)==3 and path[0]=='poster' and path[2].isdigit():
            try:
                with dbopen() as db:
                    item=project(db,path[1])
                return self.send(library_poster(item),'image/jpeg')
            except (ValueError,OSError,KeyError,IndexError):
                return self.send_error(404)
        if path==['state']:
            self.server.heartbeat=time.monotonic()
            k=urllib.parse.parse_qs(url.query).get('project',[None])[0]
            try:return self.send(e.js(snapshot(k)).encode())
            except ValueError:return self.send_error(404)
        if len(path)==2 and path[0]=='archive' and path[1].endswith('.zip'):return self.sendfile(HOME/'archives'/path[1])
        if len(path)==2 and path[0]=='asset' and path[1].isdigit():
            with dbopen() as db:
                entry=e.sql(db,'SELECT path FROM assets WHERE id=?',int(path[1])).fetchone()
                if entry and entry[0] and Path(entry[0]).suffix in ('.wav','.mp3','.jpg','.png','.mp4','.webp','.glb'):return self.sendfile(e.local(entry[0]))
        if len(path)==4 and path[0]=='media' and path[2].isdigit():
            with dbopen() as db:
                try:
                    pr=project(db,path[1]);version=int(path[2])
                    if version:one(db,'SELECT id FROM jobs WHERE project=? AND id=?',pr['id'],version)
                    folder=base(pr,version);name=path[3]
                except ValueError:return self.send_error(404)
            if re.fullmatch('[0-9]{5,9}.png',name):return self.sendfile(folder/'frames'/name)
            if name in ('preview.png','voice.wav','effects.wav','music.wav','film.mp4','clean.mp4','comparison.mp4','board.png','captions.srt'):return self.sendfile(folder/name)
        self.send_error(404)
    def do_POST(self):
        if not self.authorized() or self.headers.get('Origin')!='http://'+self.server.host or self.headers.get('X-Studio')!='1':return self.send_error(403)
        try:
            count=int(self.headers['Content-Length'])
            if not 0<count<2000000:raise ValueError('Invalid request size')
            a=json.loads(self.rfile.read(count))
            name=self.path.split('/')[-1]
            if name in ('folder','blender'):
                with dbopen() as db:
                    r=base(project(db,a['project']))
                    if name=='folder':os.startfile(r)
                    else:
                        if not (r/'studio.blend').is_file():raise ValueError('No scene available yet')
                        subprocess.Popen([e.BLENDER,'--disable-autoexec',r/'studio.blend'])
                result=True
            elif name!='open_studio':result=e.dispatch(name,a)
            else:raise ValueError('Unknown action')
            self.send(e.js({'result':result}).encode())
        except Exception as exc:self.send(e.js({'error':str(exc)[:700]}).encode())
def serve():
    e.init()
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    server.token=secrets.token_urlsafe(28);server.host='127.0.0.1:'+str(server.server_port)
    server.link=f'http://{server.host}/{server.token}/';server.heartbeat=time.monotonic()
    return server
if __name__=='__main__':
    stop=threading.Event()
    with serve() as server:
        server.timeout=2
        threading.Thread(target=sample,args=(stop,),daemon=True).start()
        threading.Thread(target=gpu_monitor,daemon=True).start()
        webbrowser.open(server.link+('?project='+urllib.parse.quote(sys.argv[1]) if len(sys.argv)>1 and sys.argv[1] else ''))
        while time.monotonic()-server.heartbeat<600:server.handle_request()
        stop.set()
        if globals().get('counter_process') and counter_process.poll() is None:counter_process.terminate()
