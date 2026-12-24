from pathlib import Path
import json,sys,tempfile,re,subprocess

if __name__!='__main__':
    from runtime import BASE, BLENDER
else:
    BASE=Path(__file__).resolve().parent
VIEW=BASE/'viewport'


def export(job=None):
    import bpy
    scene=bpy.context.scene
    output=VIEW
    if job:
        output=job.parent
        task=json.loads(job.read_text(encoding='utf8'))
        if task['mode']=='roots':
            roots=[dict(name=o.name,type=o.type,children=len(o.children_recursive))
                   for o in scene.objects if not o.parent and o.type in ('EMPTY','MESH','CURVE','ARMATURE','FONT')]
            (output/'roots.json').write_text(json.dumps(roots),encoding='utf8')
            return
        name=task['root']
        if name not in scene.objects:raise ValueError('Unknown object')
        scene.frame_set(task['frame'])
        root=scene.objects[name]
        bpy.ops.object.select_all(action='DESELECT')
        for ob in [root,*root.children_recursive]:
            if ob.type in ('EMPTY','MESH','CURVE','ARMATURE','FONT'):ob.select_set(True)
        bpy.context.view_layer.objects.active=root
        # Keep custom artist materials and bake the chosen pose without modifying the source file.
        bpy.ops.export_scene.gltf(filepath=str(output/'asset.glb'),use_selection=True,export_format='GLB',
                                  export_animations=False,export_current_frame=True,export_apply=True)
        return
def _call(source,folder,**task):
    path=(BASE/source).resolve()
    if not path.is_relative_to(BASE) or path.relative_to(BASE).parts[0] not in ('films','assets','.storylight','output'):
        raise ValueError('Use a production file under films, assets, .storylight or output.')
    if not path.is_file() or path.suffix.lower()!='.blend':
        raise ValueError('Select a local Blender file.')
    job=folder/'task.json'
    job.write_text(json.dumps(task),encoding='utf8')
    blender=BLENDER
    result=subprocess.run([blender,'-b','--factory-startup','--disable-autoexec',path,
                          '--python-exit-code','1','-P',Path(__file__).resolve(),'--',job],
                          cwd=BASE,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=240,
                          creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if result.returncode:
        raise ValueError('Blender could not read or export this selection. Verify the object name and geometry.')
    return path.relative_to(BASE).as_posix()

def list_roots(source):
    """Return the candidate root objects of a trusted local Blender file."""
    with tempfile.TemporaryDirectory(dir=BASE) as folder:
        d=Path(folder)
        _call(source,d,mode='roots')
        return json.loads((d/'roots.json').read_text(encoding='utf8'))

def export_asset(source,root,asset_id,name,kind='prop',frame=1):
    """Export a static pose from a chosen Blender hierarchy. Never overwrite a registered item."""
    import struct
    if not re.fullmatch('[a-z][a-z0-9_-]{0,55}',asset_id) or asset_id in {'aux','nul','prn','con',*[f'{k}{i}' for k in ['lpt','com'] for i in range(1,10)]}:
        raise ValueError('Choose a short lowercase slug for the asset.')
    if not isinstance(frame,int) or not 1<=frame<=1000000 or not root.strip() or not name.strip():
        raise ValueError('A frame, Blender object name and asset title are required.')
    if kind not in ('character','prop','world'):
        raise ValueError('Use character, prop or world.')
    catalog=VIEW/'catalog.json'
    target=VIEW/(asset_id+'.glb')
    if target.exists():raise FileExistsError(asset_id)
    with tempfile.TemporaryDirectory(dir=BASE) as folder:
        d=Path(folder)
        source=_call(source,d,mode='pose',root=root,frame=frame)
        glb=d/'asset.glb'
        with glb.open('rb') as f:
            magic,ver,total,size,tag=struct.unpack('<4sIII4s',f.read(20))
            if magic!=b'glTF' or ver!=2 or total!=glb.stat().st_size or tag!=b'JSON':raise ValueError('Invalid export')
            content=json.loads(f.read(size))
        if not content.get('meshes'):raise ValueError('This hierarchy has no exportable geometry.')
        if any(a.get('uri') for field in ('buffers','images') for a in content.get(field,[])):
            raise ValueError('Only self-contained GLB assets are supported.')
        entry=dict(id=asset_id,name=name,type=kind,project=Path(source).parent.name,source=source,
                   description=f'{root} · frame {frame}',clothing='',rig='Static pose',voice='',appearances=[Path(source).parent.name],
                   shots=[],presets=[],model=target.name,color='#a8b3bf',thumbnail=None,custom=True)
        lock=VIEW/'.catalog-lock'
        lock.mkdir()
        try:
            items=json.loads(catalog.read_text(encoding='utf-8-sig'))
            if any(a['id']==asset_id for a in items) or target.exists():raise FileExistsError(asset_id)
            tmp=d/'new.json';tmp.write_text(json.dumps([*items,entry],indent=2),encoding='utf8')
            glb.rename(target)
            try:tmp.replace(catalog)
            except Exception:
                target.unlink()
                raise
        finally:lock.rmdir()
        return entry

if __name__=='__main__':
    export(Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else None)
