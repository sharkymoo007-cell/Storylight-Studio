"""Blender-only worker, invoked by render_v2 on trusted local scenes."""
import bpy
import json
from pathlib import Path
import runpy
import sys

def setup_device(scene, choice):
    scene.cycles.device = choice
    if choice == 'CPU':
        scene.cycles.denoising_use_gpu = False
        return
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for api in ('ONEAPI', 'OPTIX', 'CUDA', 'HIP', 'METAL'):
        try:
            prefs.compute_device_type = api
            devices = prefs.get_devices_for_type(api)
        except (TypeError, RuntimeError):
            continue
        if any(d.type == api for d in devices):
            for device in devices:
                device.use = device.type == api
            scene.cycles.denoising_use_gpu = True
            print('Storylight GPU', api, flush=True)
            return
    raise RuntimeError('No Cycles GPU detected. Select CPU to render.')

def apply_shot(scene, shot, options):
    """Sample controls before inserting keys so new keys don't compound."""
    controls = []
    if options['exposure']:
        controls.append((scene.view_settings, 'exposure', 1, options['exposure']))
    if options['zoom'] != 1:
        controls.append((scene.camera.data, 'lens', options['zoom'], 0))
    if options['lantern'] != 1:
        light = bpy.data.lights.get('Lantern glow')
        if light is None:
            raise ValueError('This scene has no Lantern glow light.')
        controls.append((light, 'energy', options['lantern'], 0))
    if not controls:
        return
    values = []
    for f in range(max(scene.frame_start,shot['first']-1),min(scene.frame_end,shot['last']+1)+1):
        scene.frame_set(f)
        for obj,attr,mult,offset in controls:
            val = getattr(obj,attr)
            if shot['first'] <= f <= shot['last']:
                val = val*mult + offset
            values.append((obj,attr,f,val))
    for obj,attr,f,val in values:
        setattr(obj,attr,val)
        obj.keyframe_insert(data_path=attr,frame=f)
    scene.frame_set(shot['first'])

def main():
    out = Path(sys.argv[-1])
    spec = json.loads((out/'worker.json').read_text(encoding='utf8'))
    options = spec['options']
    if spec['stage']:
        # Use only the bundled stage builder, never a script named by a job.
        runpy.run_path(str(Path(__file__).with_name('diorama.py')),run_name='__main__')
    scene = bpy.context.scene
    if not scene.camera:
        raise ValueError('The Blender scene has no active camera.')
    if options['mode'] in ('shot','preview'):
        apply_shot(scene,spec['shot'],options)
    scene.render.engine = 'CYCLES'
    scene.render.use_persistent_data = True
    scene.render.use_sequencer = False
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.resolution_x = spec['width']
    scene.render.resolution_y = spec['height']
    scene.render.resolution_percentage = 100
    if options.get('samples'):
        scene.cycles.samples=options['samples']
    if options['mode']=='preview':
        scene.cycles.samples=options.get('samples',2)
        scene.render.resolution_percentage=50
    scene.render.filepath='//frames/'
    if not spec['stage'] and options['mode']=='shot':
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(out/'studio.blend'), relative_remap=False)
    setup_device(scene,options['device'])
    for f in spec['frames']:
        scene.frame_set(f)
        tmp=out/'frames'/f'{f:05}.partial.png'
        scene.render.filepath=str(tmp)
        bpy.ops.render.render(write_still=True)
        tmp.replace(out/'frames'/f'{f:05}.png')
        with (out/'progress.txt').open('a',encoding='ascii') as log:
            print(f,file=log)

if __name__=='__main__':
    main()
