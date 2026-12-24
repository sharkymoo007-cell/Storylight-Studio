"""Storylight's local production API, shared by MCP, the monitor and the job worker."""
import contextlib, datetime, json, os, re, shutil, sqlite3, subprocess, sys, time, uuid, wave, zipfile
from pathlib import Path
import psutil
import studio, production
from director import BASE, BLENDER, cast, split, direct, ff
from PIL import Image

HOME=BASE/'.storylight'
VERSIONS=HOME/'versions'
from runtime import CODE, settings
STAGES=['development','preproduction','storyboard','animatic','production','postproduction','delivery']
MODES=['autonomous','milestones','manual']
ROLES=['Director','Screenwriter','Art director','Character artist','Environment artist','Cinematographer','Animator','Audio director','Continuity supervisor','Quality supervisor']
SCHEMAS={}
def enum(*items):return dict(type='string',enum=list(items))
string=dict(type='string',minLength=1,maxLength=120000)
oid=dict(type='integer',minimum=1)
number=dict(type='number')
flag=dict(type='boolean')
obj=dict(type='object')
gain=dict(type='number',minimum=-60,maximum=12)
def tool(name,description,/,**kw):
    required=[k for k in kw if not k.endswith('_')]
    props={k.rstrip('_'):v for k,v in kw.items()}
    SCHEMAS[name]={'description':description,'inputSchema':dict(type='object',properties=props,additionalProperties=False,required=required)}
def project_tool(name,description,/,**kw):tool(name,description,project=string,**kw)
tool('list_projects','List local productions and series, newest first.')
tool('get_progress','Show current shots, render queue, review notes, signoffs, assets and team reports. Defaults to latest.',project_=string)
tool('open_studio','Open the local Storylight dashboard in the default browser.',project_=string)
tool('create_project','Plan shots and create a new empty production. Returns project id.',title=string,story=string,series_=string,mode_=enum(*MODES))
tool('create_series','Create a series of planned episodes from stories, sharing its continuity library.',series=string,mode_=enum(*MODES),episodes={'type':'array','minItems':1,'maxItems':100,'items':dict(type='object',properties=dict(title=string,story=string),required=['title','story'],additionalProperties=False)})
project_tool('fork_project','Create an independent review branch from an existing production.',title=string,series_=string,mode_=enum(*MODES))
project_tool('inspect_scene','Inspect plan, characters, timing and source for a one-based shot or all shots.',shot_=oid)
project_tool('update_plan','Replace provisional actors and shots before timing. Preserve actor indices; reference registered assets by name.',plan=obj)
project_tool('time_silent','Time a silent film without a recording. Seconds per shot.',seconds=dict(type='number',minimum=.5,maximum=60),quality_=enum('Draft','Standard','HD'))
project_tool('attach_narration','Attach a reviewed local WAV and time a provisional project. Cuts are intermediate shot boundaries in seconds.',path=string,cuts=dict(type='array',items=number),quality_=enum('Draft','Standard','HD'))
project_tool('register_asset','Register a reusable character, world, prop, voice or other local production asset. Use a workspace-relative path.',kind=enum('character','world','prop','voice','music','effects','reference'),name=string,path_=string,notes_=string)
project_tool('set_mode','Set review policy. Manual gates every stage. Milestones gates storyboard and animatic.',mode=enum(*MODES))
project_tool('approve','Record or withdraw an explicit user signoff at a stage or one-based storyboard shot.',stage=enum(*STAGES),shot_=oid,approved_=flag)
project_tool('annotate','Save frame-specific feedback. Rect is normalized x,y,width,height.',shot=oid,frame=oid,text=string,rect_=dict(type='array',minItems=4,maxItems=4,items=dict(type='number',minimum=0,maximum=1)),version_=oid)
tool('resolve_note','Mark a frame note resolved or reopen it.',id=oid,resolved_=flag)
options=dict(type='object',description='mode preview, shot, board, build, animatic, export or mix. Optional shot, frame (one-based), device CPU or GPU, exposure, zoom, lantern, samples, voice_db, music_db, effects_db.')
for n in ['render_shot','revise_shot']:project_tool(n,'Queue one Blender shot in a new version with settings. Other shots remain unchanged.',shot=oid,options_=options)
project_tool('queue_render','Queue an isolated render version. Use get_progress for results.',options=options)
tool('control_job','Cancel a job or resume a failed, cancelled or interrupted render.',id=oid,action=enum('cancel','resume'))
project_tool('select_version','Choose the base for future renders. Zero restores the original.',id=dict(type='integer',minimum=0))
project_tool('review_project','Run continuity and media checks. Returns findings for the selected version.')
project_tool('assign_role','Record an actual production assignment or report. Does not spawn an agent.',role=enum(*ROLES),assignment=string,state=enum('planned','active','blocked','complete'),report_=string)
project_tool('set_mix','Save mix settings for subsequent versions.',voice_db=gain,music_db=gain,effects_db=gain)
project_tool('archive_project','Create a new local ZIP with project metadata and current delivery assets.',include_frames_=flag)
project_tool('run_episode','Queue all remaining production stages for this timed episode under its review policy.',device_=enum('CPU','GPU'))
tool('run_series','Queue all timed episodes of a series. Reports any missing inputs.',series=string,device_=enum('CPU','GPU'))

project_tool('list_models','List root objects in the selected Blender scene.')
project_tool('export_model','Register a Blender object hierarchy as a reusable 3D snapshot.',root=string,asset_id=string,name=string,kind=enum('world','character','prop'),frame_=oid)
def js(v):return json.dumps(v,ensure_ascii=False,allow_nan=False)
def stamp():return datetime.datetime.now().astimezone().isoformat(timespec='seconds')
def sql(db,q,*args):return db.execute(q,args)
def one(db,q,*args):
    r=sql(db,q,*args).fetchone()
    if not r:raise ValueError('Record not found')
    return dict(r)
def rows(db,q,*args):return [dict(r) for r in sql(db,q,*args)]
@contextlib.contextmanager
def dbopen():
    HOME.mkdir(exist_ok=True)
    db=sqlite3.connect(HOME/'studio.db',timeout=15)
    db.row_factory=sqlite3.Row
    try:
        with db:yield db
    finally:db.close()
def init():
    VERSIONS.mkdir(exist_ok=True,parents=True)
    with dbopen() as db:
        if db.execute('PRAGMA user_version').fetchone()[0]>1: raise ValueError('A newer Storylight release is required for this database.')
        db.executescript("""
        CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,title TEXT,series TEXT,mode TEXT,source TEXT,created TEXT,selected INTEGER DEFAULT 0,mix TEXT DEFAULT '{}');
        CREATE TABLE IF NOT EXISTS approvals(project TEXT,stage TEXT,shot INTEGER,approved INTEGER,updated TEXT,PRIMARY KEY(project,stage,shot));
        CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY,project TEXT,version INTEGER,shot INTEGER,frame INTEGER,rect TEXT,text TEXT,created TEXT,resolved INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS roles(project TEXT,role TEXT,assignment TEXT,state TEXT,report TEXT,updated TEXT,PRIMARY KEY(project,role));
        CREATE TABLE IF NOT EXISTS assets(id INTEGER PRIMARY KEY,project TEXT,kind TEXT,name TEXT,path TEXT,notes TEXT,created TEXT);
        CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY AUTOINCREMENT,project TEXT,parent INTEGER,options TEXT,created TEXT,state TEXT,fraction REAL DEFAULT 0,detail TEXT DEFAULT '',started REAL,ended REAL,cancel INTEGER DEFAULT 0,worker INTEGER,result TEXT);
        CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,project TEXT,created TEXT,detail TEXT);
        CREATE TABLE IF NOT EXISTS checks(id INTEGER PRIMARY KEY,project TEXT,version INTEGER,created TEXT,report TEXT);
        """)
        db.execute('BEGIN IMMEDIATE')
        if 'after_job' not in [r[1] for r in db.execute('pragma table_info(jobs)')]:
            db.execute('ALTER TABLE jobs ADD COLUMN after_job INTEGER')
        db.execute("PRAGMA user_version=1")
        for k,r in reversed(list(studio.projects().items())):
            title=studio.title(r)
            sql(db,"INSERT OR IGNORE INTO projects(id,title,series,mode,source,created) VALUES(?,?,?,?,?,?)",k,title,'', 'autonomous',str(r.relative_to(BASE)),k)
def event(db,k,msg):sql(db,'INSERT INTO events(project,created,detail) VALUES(?,?,?)',k,stamp(),msg)
def project(db,k):return one(db,'SELECT * FROM projects WHERE id=?',k)
def base(proj,version=None):
    v=proj['selected'] if version is None else version
    return VERSIONS/str(v) if v else BASE/proj['source']
def plan_of(root):
    p=studio.get(root/'storyboard.json') or studio.get(root/'plan.json')
    if not p:raise ValueError('The production has no shot plan.')
    p.pop('frames',None)
    return p
def local(name):
    f=(BASE/name).resolve()
    if not f.is_relative_to(BASE.resolve()) or not f.is_file() or f.suffix.lower() not in {'.blend','.wav','.mp3','.glb','.png','.jpg','.jpeg','.webp','.json','.mp4','.txt'}:raise ValueError('Choose a local production file under the Storylight workspace.')
    if f.relative_to(BASE.resolve()).parts[0] not in ('films','takes','viewport','.storylight','assets'):raise ValueError('Use a file from films, takes, viewport, assets or .storylight.')
    return f
def summary(db):
    return rows(db,"SELECT id,title,series,mode,selected,created FROM projects ORDER BY rowid DESC")
def create(db,a,origin=None):
    k='sl-'+uuid.uuid4().hex[:12]
    if origin:
        original=base(origin)
        source=str(original.relative_to(BASE))
        if not (original/'storyboard.json').exists():
            fork=HOME/'projects'/k
            fork.mkdir(parents=True)
            for name in ('story.txt','plan.json'):
                shutil.copy2(original/name,fork/name)
            source=str(fork.relative_to(BASE))
    else:
        lines=split(a['story'])
        actors=cast(lines)
        if a.get('series'):
            remaining={actor['name']:actor for actor in actors}
            for previous in rows(db,'SELECT * FROM projects WHERE series=? ORDER BY rowid DESC',a['series']):
                try: prior=plan_of(base(previous))['actors']
                except (ValueError,KeyError):continue
                for actor in prior:
                    target=remaining.pop(actor['name'],None)
                    if target is not None:target.update(kind=actor['kind'],paint=actor['paint'])
                if not remaining:break
        root=HOME/'projects'/k
        root.mkdir(parents=True)
        (root/'story.txt').write_text(a['story'],encoding='utf8')
        production.put(root/'plan.json',dict(actors=actors,shots=direct(lines,actors)))
        source=str(root.relative_to(BASE))
    sql(db,"INSERT INTO projects(id,title,series,mode,source,created) VALUES(?,?,?,?,?,?)",k,a['title'],a.get('series',(origin or {}).get('series','')),a.get('mode','milestones'),source,stamp())
    event(db,k,'Branched from '+origin['title'] if origin else 'Story received and initial shot plan prepared')
    return {'project':k,'title':a['title']}
def shot_at(plan,index):
    if not 1<=index<=len(plan['shots']):raise ValueError('Unknown shot')
    return plan['shots'][index-1]
def verify_plan(plan):
    actors=plan['actors']
    shots=plan['shots']
    if not actors or not shots:raise ValueError('A cast and shots are required.')
    if len({a['name'] for a in actors})!=len(actors):raise ValueError('Duplicate character names')
    for a in actors:
        if not re.fullmatch('[a-fA-F0-9]{6}',a['paint']) or not a['kind']:raise ValueError('Invalid character design')
    for i,b in enumerate(shots,1):
        if not b['text'].strip() or not b['place'] or not b['action'] or not isinstance(b['night'],bool):raise ValueError(f'Incomplete shot {i}')
        if b['focus'] not in b['cast'] or any(type(j)!=int or j<0 or j>=len(actors) for j in b['cast']):raise ValueError(f'Invalid cast in shot {i}')
        prop=b['prop']
        if prop and prop['owner'] is not None and prop['owner'] not in b['cast']:raise ValueError(f'Offscreen prop owner in shot {i}')
def check_version(db,k,v):
    if v and one(db,'SELECT project,state FROM jobs WHERE id=?',v)!={'project':k,'state':'complete'}:raise ValueError('Unknown completed version')
def gates(db,proj,mode):
    required={'board':2,'animatic':3,'build':4,'shot':4,'preview':0,'mix':5,'export':6}[mode]
    indexes={'autonomous':[],'milestones':[2,3],'manual':list(range(7))}[proj['mode']]
    passed={r[0] for r in sql(db,'SELECT stage FROM approvals WHERE project=? AND shot=0 AND approved=1',proj['id'])}
    return [STAGES[i] for i in indexes if i<required and STAGES[i] not in passed]
def worker_active():
    if os.name!='nt':return True
    import msvcrt
    try:
        with open(HOME/'worker.lock','a+b') as f:
            f.seek(0)
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            return False
    except OSError:return True
def joblist(db,k=None):
    jobs=rows(db,'SELECT * FROM jobs'+(' WHERE project=?' if k else '')+' ORDER BY id DESC LIMIT 150',*([k] if k else []))
    for j in jobs:
        if j['state']=='running' and j['worker'] and not worker_active():
            j.update(state='interrupted',detail='Worker exited. Resume to continue.')
            sql(db,"UPDATE jobs SET state='interrupted',detail=? WHERE id=? AND state='running'",j['detail'],j['id'])
        j['options']=json.loads(j['options']);j['result']=json.loads(j['result'] or '{}')
        if j['state']=='running' and j['fraction']>0:
            j['eta']=max(0,round((time.time()-j['started'])*(1/j['fraction']-1)))
    return jobs
def queue(db,proj,options,parent=None):
    import render_v2
    opts={'device':settings['device'],**json.loads(proj['mix']),**options}
    opts=render_v2.validate(opts)
    mode=opts['mode']
    k=proj['id']
    if not (base(proj)/'storyboard.json').is_file():raise ValueError('Attach narration or set silent timings before rendering.')
    if mode in ['shot','preview']:
        b=shot_at(plan_of(base(proj)),opts.get('shot',1))
        if opts.get('frame') and not b['first']<=opts['frame']<=b['last']:raise ValueError('Frame outside shot')
    pending=gates(db,proj,mode)
    state='waiting' if pending else 'queued'
    parent=proj['selected'] if parent is None else parent
    jid=sql(db,'INSERT INTO jobs(project,parent,options,created,state,detail) VALUES(?,?,?,?,?,?)',k,parent,js(opts),stamp(),state,', '.join(pending)).lastrowid
    event(db,k,f'Job {jid} · {mode} · {state}')
    return dict(id=jid,state=state,waiting_for=pending)
def refresh(db,pr):
    for j in rows(db,"SELECT * FROM jobs WHERE project=? AND state IN ('waiting','queued')",pr['id']):
        pending=gates(db,pr,json.loads(j['options'])['mode'])
        sql(db,"UPDATE jobs SET state=?,detail=? WHERE id=?",'waiting' if pending else 'queued',', '.join(pending),j['id'])


def review(db,pr):
    root=base(pr);k=pr['id'];p=plan_of(root)
    issues=[];checks=[];alerts=[]
    try:verify_plan(p);checks.append('Cast and prop owners')
    except (KeyError,ValueError,TypeError) as e:issues.append(str(e))
    n=0
    for i,b in enumerate(p['shots'],1):
        if b.get('first')!=n+1 or b.get('last',0)<=n:issues.append(f'Shot {i} has incomplete timing')
        n=b.get('last',0)
        if i>1:
            prev=p['shots'][i-2]
            prop=b.get('prop') or {};old=prev.get('prop') or {}
            if old.get('owner')!=None and prop.get('owner')!=old['owner'] and not re.search('gave|dropped|left|passed|handed|placed|lost|set down|picked|took',b['text'],re.I):
                alerts.append(f"Check transfer of {old['kind']} at shot {i}")
    if n:
        checks.append(f'{n} frames on the timeline')
        try:
            with wave.open(str(root/'voice.wav')) as wav:
                if abs(wav.getnframes()/wav.getframerate()-n/p['fps'])>.08:issues.append('Narration duration differs from timeline')
                else:checks.append('Narration timing')
        except (OSError,wave.Error):
            if not p.get('silent'):issues.append('Missing narration')
        if (root/'film.mp4').is_file():
            try:
                import numpy as np
                reader=ff.read_frames(str(root/'film.mp4'),output_params=['-s','96x54'])
                meta=next(reader);count=0;previous=None;cuts={b['first'] for b in p['shots']}
                for count,buf in enumerate(reader,1):
                    a=np.frombuffer(buf,np.uint8).astype(float)
                    if a.std()<2:alerts.append(f'Flat image at {count}')
                    if count not in cuts and previous is not None and np.abs(previous-a).mean()>50:alerts.append(f'Unexpected image change at {count}')
                    previous=a
                if count!=n or abs(p['fps']-meta['fps'])>.01:issues.append('Wrong frame rate or count')
                elif not meta.get('audio_codec') and not p.get('silent'):issues.append('No encoded soundtrack')
                else:checks.append(f'Decoded {count} frames' + (' with audio' if meta.get('audio_codec') else ' (silent)'))
            except Exception as exc:issues.append(str(exc))
        else:alerts.append('No encoded film for visual checks')
    # Explicit series associations allow the same character to appear in different stories.
    if pr['series']:
        for peer in rows(db,'SELECT * FROM projects WHERE series=? AND id!=?',pr['series'],k):
            try:other=plan_of(base(peer))
            except ValueError:continue
            for a in p['actors']:
                for c in other['actors']:
                    if a['name']==c['name'] and (a['kind'],a['paint'])!=(c['kind'],c['paint']):
                        alerts.append(f"{a['name']} differs from {peer['title']}")
    result=dict(passed=not issues,checks=checks,issues=issues[:40],review=list(dict.fromkeys(alerts))[:40])
    sql(db,'INSERT INTO checks(project,version,created,report) VALUES(?,?,?,?)',k,pr['selected'],stamp(),js(result))
    event(db,k,'Automated checks finished · '+str(len(issues))+' errors · '+str(len(alerts))+' review flags')
    return result
def inspect(db,pr):
    k=pr['id'];r=base(pr);p=plan_of(r)
    notes=rows(db,'SELECT * FROM notes WHERE project=? ORDER BY id DESC',k)
    for a in notes:a['rect']=json.loads(a['rect'])
    jobs=joblist(db,k)
    checks=rows(db,'SELECT * FROM checks WHERE project=? AND version=? ORDER BY id DESC LIMIT 1',k,pr['selected'])
    events=rows(db,'SELECT * FROM events WHERE project=? ORDER BY id DESC LIMIT 30',k)
    if not events:events=[dict(created=e['time'],detail=e['detail']) for e in studio.get(r/'production.json',{}).get('events',[])[::-1]]
    assets=rows(db,"SELECT * FROM assets WHERE project=? OR project IN (SELECT id FROM projects WHERE series=? AND series!='') ORDER BY id DESC",k,pr['series'])
    media=[n for n in ('film.mp4','clean.mp4','comparison.mp4','voice.wav','music.wav','effects.wav','board.png','captions.srt','studio.blend','preview.png') if (r/n).exists()]
    result=dict(project=pr,plan=p,media=media,events=events,notes=notes,jobs=jobs,assets=assets,
        approvals=rows(db,'SELECT * FROM approvals WHERE project=?',k),roles=rows(db,'SELECT * FROM roles WHERE project=?',k),
        review=json.loads(checks[0]['report']) if checks else None,stages=STAGES,role_names=ROLES)
    return result
def episode(db,pr,device):
    r=base(pr)
    if not (r/'storyboard.json').exists():return dict(project=pr['id'],needs='Timed narration')
    parent=pr['selected'];jobs=[]
    for mode in (['animatic','export'] if (r/'film.mp4').exists() and studio.get(r/'render-result.json',{}).get('mode')!='animatic' else ['board','animatic','build','export']):
        task=queue(db,pr,dict(mode=mode,device=device),parent)
        if jobs:sql(db,'UPDATE jobs SET after_job=? WHERE id=?',jobs[-1]['id'],task['id'])
        jobs.append(task)
        if mode in ('board','build'):parent=task['id']
    return dict(project=pr['id'],jobs=jobs)
def action(db,t,a):
    k=a.get('project')
    if t=='list_projects':return summary(db)
    if t=='open_studio':
        if k:project(db,k)
        spawn('studio_v2.py',k or '')
        return {'opened':True}
    if t=='create_project':return create(db,a)
    if t=='create_series':
        return [create(db,{**ep,'series':a['series'],'mode':a.get('mode','milestones')}) for ep in a['episodes']]
    if t=='run_series':
        records=rows(db,'SELECT * FROM projects WHERE series=? ORDER BY rowid',a['series'])
        if not records:raise ValueError('Unknown series')
        return [episode(db,q,a.get('device',settings['device'])) for q in records]
    if t=='resolve_note':
        note=one(db,'SELECT * FROM notes WHERE id=?',a['id'])
        sql(db,'UPDATE notes SET resolved=? WHERE id=?',int(a.get('resolved',True)),a['id'])
        event(db,note['project'],'Review note updated · '+str(a['id']))
        return {'ok':True}
    if t=='control_job':
        j=one(db,'SELECT * FROM jobs WHERE id=?',a['id'])
        if a['action']=='cancel' and j['state'] in ('queued','running','waiting'):
            sql(db,"UPDATE jobs SET cancel=1,state=CASE WHEN state='running' THEN state ELSE 'cancelled' END WHERE id=?",j['id'])
        elif a['action']=='resume' and j['state'] in ('cancelled','failed','interrupted'):
            sql(db,"UPDATE jobs SET state='queued',cancel=0,ended=NULL,worker=NULL WHERE id=?",j['id'])
            refresh(db,project(db,j['project']))
        else:raise ValueError('This job cannot change state')
        event(db,j['project'],f"Job {j['id']} · {a['action']} requested")
        return {'ok':True}
    if not k:
        projects=summary(db)
        if not projects:return {}
        k=projects[0]['id']
    pr=project(db,k);r=base(pr)
    if t=='get_progress':return inspect(db,pr)
    if t=='inspect_scene':
        p=plan_of(r)
        if 'shot' in a:p['shots']=[shot_at(p,a['shot'])]
        return dict(project=k,source=str(r),plan=p)
    if t in ('list_models','export_model'):
        import assets_v2
        source=r/'studio.blend'
        if t=='list_models':return assets_v2.list_roots(source)
        entry=assets_v2.export_asset(source,a['root'],a['asset_id'],a['name'],a['kind'],a.get('frame',1))
        event(db,k,'Exported model · '+a['name'])
        return entry
    if t=='fork_project':return create(db,a,pr)
    if t in ('update_plan','attach_narration','time_silent'):
        if r!=HOME/'projects'/k or (r/'storyboard.json').exists():raise ValueError('Only untimed original plans can be edited. Create a new project for a new performance.')
        if t=='update_plan':
            p=a['plan'];verify_plan(p)
            production.put(r/'plan.json',dict(actors=p['actors'],shots=p['shots']))
            sql(db,'DELETE FROM approvals WHERE project=?',k)
            event(db,k,'Plan revised · approvals reset')
        elif t=='time_silent':
            p=plan_of(r)
            w,fps,samples={'Draft':(640,8,2),'Standard':(960,12,4),'HD':(1280,24,8)}[a.get('quality',settings['quality'])]
            length=round(a['seconds']*fps)
            for i,b in enumerate(p['shots']):
                b.update(first=i*length+1,last=(i+1)*length)
            p.update(width=w,height=w*9//16,fps=fps,samples=samples,silent=True,frames=list(range(1,len(p['shots'])*length+1)))
            production.put(r/'storyboard.json',p)
            event(db,k,'Timed a silent cut')
        else:
            path=local(a['path'])
            if path.suffix.lower()!='.wav':raise ValueError('A WAV recording is required')
            p=production.sync(r,plan_of(r),path,a['cuts'],a.get('quality',settings['quality']))
            event(db,k,f"Matched {len(p['shots'])} shots to {path.name}")
        return dict(project=k,shots=len(p['shots']))
    if t=='set_mode':
        sql(db,'UPDATE projects SET mode=? WHERE id=?',a['mode'],k);refresh(db,project(db,k))
        event(db,k,'Review mode · '+a['mode'])
    elif t=='approve':
        index=a.get('shot',0)
        if index:shot_at(plan_of(r),index)
        sql(db,'INSERT OR REPLACE INTO approvals VALUES(?,?,?,?,?)',k,a['stage'],index,int(a.get('approved',True)),stamp())
        if index and a['stage']=='storyboard':
            approved=sql(db,"SELECT COUNT(*) FROM approvals WHERE project=? AND stage='storyboard' AND shot>0 AND approved=1",k).fetchone()[0]
            sql(db,"INSERT OR REPLACE INTO approvals VALUES(?,?,?,?,?)",k,'storyboard',0,int(approved==len(plan_of(r)['shots'])),stamp())
        refresh(db,pr);event(db,k,a['stage'].title()+(' approved' if a.get('approved',True) else ' reopened')+(f' · shot {index}' if index else ''))
    elif t=='register_asset':
        path=str(local(a['path']).relative_to(BASE)) if a.get('path') else ''
        row=sql(db,'INSERT INTO assets(project,kind,name,path,notes,created) VALUES(?,?,?,?,?,?)',k,a['kind'],a['name'],path,a.get('notes',''),stamp())
        event(db,k,'Registered '+a['name'])
        return {'id':row.lastrowid}
    elif t=='annotate':
        v=a.get('version',pr['selected']);check_version(db,k,v)
        shot=shot_at(plan_of(base(pr,v)),a['shot'])
        if 'first' in shot and not shot['first']<=a['frame']<=shot['last']:raise ValueError('Frame outside shot')
        rect=a.get('rect')
        if rect and (rect[0]+rect[2]>1.00001 or rect[1]+rect[3]>1.00001):raise ValueError('Selection outside picture')
        row=sql(db,'INSERT INTO notes(project,version,shot,frame,rect,text,created) VALUES(?,?,?,?,?,?,?)',k,v,a['shot'],a['frame'],js(rect),a['text'],stamp())
        event(db,k,f"Review note on shot {a['shot']} · frame {a['frame']}")
        return {'id':row.lastrowid}
    elif t=='select_version':
        v=a['id'];check_version(db,k,v)
        if v and json.loads(one(db,'SELECT options FROM jobs WHERE id=?',v)['options'])['mode']=='preview':raise ValueError('A single frame is not a cut')
        sql(db,'UPDATE projects SET selected=? WHERE id=?',v,k)
        event(db,k,'Active version · '+(str(v) if v else 'Original'))
    elif t=='review_project':return review(db,pr)
    elif t=='set_mix':
        mix={name:a[name] for name in ['voice_db','music_db','effects_db']}
        sql(db,'UPDATE projects SET mix=? WHERE id=?',js(mix),k)
        event(db,k,'Audio mix saved')
    elif t=='assign_role':
        sql(db,'INSERT OR REPLACE INTO roles VALUES(?,?,?,?,?,?)',k,a['role'],a['assignment'],a['state'],a.get('report',''),stamp())
        event(db,k,a['role']+' · '+a['state'])
    elif t=='run_episode':return episode(db,pr,a.get('device',settings['device']))
    elif t in ('queue_render','render_shot','revise_shot'):
        options=a.get('options',{}).copy()
        if t!='queue_render':options.update(mode='shot',shot=a['shot'])
        return queue(db,pr,options)
    elif t=='archive_project':
        path=HOME/'archives'/(k+'-'+uuid.uuid4().hex[:7]+'.zip');path.parent.mkdir(exist_ok=True)
        with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
            z.writestr('project.json',js(inspect(db,pr)))
            for file in r.iterdir():
                if file.is_file() and file.suffix in ('.json','.mp4','.blend','.wav','.srt','.txt','.png','.py') and file.resolve().is_relative_to(r.resolve()):
                    z.write(file,file.name)
            if a.get('include_frames'):
                for f in (r/'frames').glob('*.png'):
                    if f.resolve().is_relative_to(r.resolve()):z.write(f,'frames/'+f.name)
        event(db,k,'Archived '+path.name)
        return dict(path=str(path),name=path.name)
    else:raise ValueError('Unknown tool '+t)
    return {'ok':True}

def spawn(script,*args):
    flags=(subprocess.CREATE_NO_WINDOW|subprocess.CREATE_NEW_PROCESS_GROUP) if os.name=='nt' else 0
    with open(HOME/'service.log','ab') as log:
        subprocess.Popen([sys.executable,CODE/script,*args],cwd=CODE,stdin=subprocess.DEVNULL,stdout=log,stderr=log,creationflags=flags,close_fds=True)

def dispatch(tool,args):
    import jsonschema
    if tool not in SCHEMAS:raise ValueError('Unknown operation')
    jsonschema.validate(args,SCHEMAS[tool]['inputSchema'])
    init()
    with dbopen() as db:
        if tool not in ('get_progress','list_projects','inspect_scene','open_studio','review_project','archive_project','export_model','list_models'):db.execute('BEGIN IMMEDIATE')
        result=action(db,tool,args)
    if tool in ['render_shot','revise_shot','queue_render','approve','set_mode','control_job','run_episode','run_series']:
        spawn('worker_v2.py')
    return result
