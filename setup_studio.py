"""Windows beta installation, recovery and launch. Uses only the standard library."""
import argparse, json, os, shutil, sqlite3, subprocess, sys, time, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG = Path(os.getenv("STORYLIGHT_CONFIG") or Path(os.environ["LOCALAPPDATA"])/"StorylightBeta/settings.json").resolve()
VERSION = "2.1.0-beta.3.1"

def run(*cmd, **kwargs):
    return subprocess.run(cmd, cwd=ROOT, check=True, **kwargs)

def load(path):
    return json.loads(path.read_text(encoding="utf8")) if path.exists() else {}

def atomic(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf8")
    tmp.replace(path)

def discover():
    for path in [os.getenv("BLENDER_EXE"), shutil.which("blender"),
                 *sorted((Path(os.environ["ProgramFiles"])/"Blender Foundation").glob("Blender 4.5*/blender.exe"), reverse=True),
                 *ROOT.glob(".tools/blender*/blender.exe")]:
        if path and Path(path).is_file():
            return str(path)
    return ""

def devices(blender):
    expr = """import bpy
prefs=bpy.context.preferences.addons['cycles'].preferences
print('StudioBlender',*bpy.app.version)
for api in ('ONEAPI','OPTIX','CUDA','HIP'):
    try:
        prefs.compute_device_type=api
        for d in prefs.get_devices_for_type(api):
            if d.type==api: print('StudioGPU', api, d.name)
    except (TypeError,RuntimeError):pass"""
    result=run(blender,'-b','--factory-startup','--disable-autoexec','--python-exit-code','1','--python-expr',expr,
               stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=120).stdout.decode(errors='replace')
    if 'StudioBlender 4 5 ' not in result:
        raise ValueError("This beta targets Blender 4.5 LTS. Select its blender.exe.")
    return [l[10:] for l in result.splitlines() if l.startswith("StudioGPU ")]

def snapshot(storage, folder):
    db=storage/'.storylight/studio.db'
    if db.is_file():
        import contextlib
        with contextlib.closing(sqlite3.connect(db)) as src:
            if src.execute('PRAGMA user_version').fetchone()[0]>1:
                raise ValueError("Database belongs to a newer release.")
            if src.execute("SELECT 1 FROM jobs WHERE state IN ('running','queued')").fetchone():
                raise ValueError("Finish active jobs before setup.")
            with contextlib.closing(sqlite3.connect(folder/'studio.db')) as dst:
                src.backup(dst)
                if dst.execute('pragma integrity_check').fetchone()[0]!='ok':
                    raise ValueError("Database backup failed.")

def main():
    parser=argparse.ArgumentParser()
    for flag in ('launch','demo','doctor','yes','dev','rollback'):
        parser.add_argument('--'+flag,action='store_true')
    parser.add_argument('--storage')
    parser.add_argument('--blender')
    parser.add_argument('--quality',choices=['Draft','Standard','HD'])
    parser.add_argument('--device',choices=['CPU','GPU'])
    args=parser.parse_args()
    old=load(CONFIG)
    if args.launch or args.doctor or args.demo:
        if not old: raise ValueError("Run Setup.cmd first.")
        if args.demo:
            run(old['python'],Path(old['code'])/'demo.py')
        if args.launch or args.demo:
            subprocess.Popen([Path(old['python']).with_name('pythonw.exe'),Path(old['code'])/'studio_v2.py'],cwd=old['code'])
        else:
            print("Release",old['version'],"Storage",old['storage'],"Device",old['device'],"Quality",old['quality'])
            print("Cycles devices",devices(old['blender']))
            run(old['python'],'-m','pip','check')
            run(old['python'],'-c','import runtime,engine_v2 as e; print(runtime.FF); print(len(e.SCHEMAS),"plugin tools"); e.init()')
        return
    if sys.version_info[:2]!=(3,12) or sys.maxsize<2**32:
        raise ValueError("Use Python 3.12 x64.")
    if args.rollback:
        previous=load(CONFIG.with_name("previous.json"))
        if not previous or not Path(previous['python']).is_file() or not Path(previous['code']).is_dir():
            raise ValueError("No previous working installation found.")
        atomic(CONFIG,previous)
        print("Restored the previous runtime settings. Production files are unchanged.")
        return
    def ask(prompt, default):
        if args.yes:return str(default)
        return input(f"{prompt} [{default}] > ").strip().strip('"') or str(default)
    print("Storylight Studio",VERSION," | Local setup")
    blender=args.blender or ask("1/4 Blender 4.5 executable",old.get("blender") or discover())
    if not blender or not Path(blender).is_file():raise ValueError("Install Blender 4.5 LTS or supply --blender PATH.")
    blender=str(Path(blender).resolve())
    gpu=devices(blender)
    print("Available renderers",["CPU",*gpu])
    storage=Path(args.storage or ask("2/4 Private project folder",old.get("storage",Path.home()/"Storylight Projects"))).expanduser().resolve()
    if storage.is_relative_to(ROOT) or ROOT.is_relative_to(storage):
        raise ValueError("Choose a dedicated data directory separate from the source checkout.")
    if storage.exists() and any(storage.iterdir()) and not (storage/'.storylight-beta').exists():
        raise ValueError("Use an empty folder or an existing beta library. Copy older projects separately.")
    quality=args.quality or ask("3/4 Draft, Standard or HD",old.get("quality","Standard"))
    device=args.device or ask("4/4 CPU or GPU",old.get("device","CPU")).upper()
    if quality not in ('Draft','Standard','HD') or device not in ('CPU','GPU') or (device=='GPU' and not gpu):
        raise ValueError("Choose a listed quality and an available device.")
    slot=CONFIG.parent/'installs'/(VERSION+'-'+uuid.uuid4().hex[:8])
    slot.mkdir(parents=True)
    python=slot/'env/Scripts/python.exe'
    run(sys.executable,'-m','venv',slot/'env')
    run(python,'-m','pip','install','--disable-pip-version-check','--only-binary=:all:','-r','requirements-dev.txt' if args.dev else 'requirements-plugin.txt')
    run(python,'-m','pip','check')
    storage.mkdir(exist_ok=True,parents=True)
    snapshot(storage,slot)
    (storage/'.storylight-beta').touch()
    for name in ('assets','films','takes','viewport'):
        (storage/name).mkdir(exist_ok=True)
    catalog=storage/'viewport/catalog.json'
    if not catalog.exists():atomic(catalog,[])
    candidate=dict(code=str(ROOT),version=VERSION,storage=str(storage),blender=blender,python=str(python),quality=quality,device=device)
    staged=slot/'candidate.json'
    atomic(staged,candidate)
    run(python,'-c','import engine_v2 as e, runtime, subprocess, mcp, jsonschema, psutil, numpy, PIL; subprocess.run([runtime.FF,"-version"],check=True,stdout=subprocess.DEVNULL); e.init(); print("FFmpeg ready", runtime.FF)',env=dict(os.environ,STORYLIGHT_CONFIG=str(staged)))
    if old:atomic(CONFIG.with_name("previous.json"),old)
    atomic(CONFIG,candidate)
    print("Setup complete. Run Studio.cmd. Settings saved in",CONFIG)

if __name__=="__main__":
    try:main()
    except (OSError,ValueError,sqlite3.Error,subprocess.SubprocessError) as exc:
        sys.exit("Setup stopped. "+str(exc))
