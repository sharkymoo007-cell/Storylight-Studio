import json,sys,math,random
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(sys.argv[-1])
p=json.loads((root/'storyboard.json').read_text(encoding='utf8'))
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.samples=p['samples']
s.cycles.use_denoising=True
s.cycles.max_bounces=2
s.render.resolution_x=p['width']
s.render.resolution_y=p['height']
s.render.resolution_percentage=100
s.render.fps=p['fps']
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.use_persistent_data=True
s.render.use_file_extension=True
s.frame_end=p['shots'][-1]['last']
s.world=bpy.data.worlds.new('Twilight')
s.world.color=(.026,.055,.135)
def rgb(code):
    return tuple((v/255)**2.2 for v in bytes.fromhex(code))+(1,)
def mat(code,glow=None):
    m=bpy.data.materials.new(code)
    m.use_nodes=True
    b=m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=rgb(code)
    b.inputs['Roughness'].default_value=.38
    if glow is not None:
        b.inputs['Emission Color'].default_value=rgb(code)
        b.inputs['Emission Strength'].default_value=glow
    return m
night=mat('142138')
steel=mat('365473')
ivory=mat('fff0ce')
gold=mat('df913e')

eye=mat('49ffff',4)
lamp=mat('ffae38',0)
def group(name,pos):
    o=bpy.data.objects.new(name,None)
    s.collection.objects.link(o)
    o.location=pos
    return o
def shape(pos,size,m,parent=None,kind='box',rounding=.035):
    if kind=='ball': bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20)
    elif kind=='tube': bpy.ops.mesh.primitive_cylinder_add(vertices=48)
    elif kind=='cone': bpy.ops.mesh.primitive_cone_add(vertices=8)
    else: bpy.ops.mesh.primitive_cube_add()
    o=bpy.context.object
    o.parent=parent
    o.location=pos
    for v in o.data.vertices:
        for j in range(3): v.co[j]*=size[j]/2
    o.data.materials.append(m)
    if kind=='ball':
        for f in o.data.polygons:f.use_smooth=True
    elif rounding:
        b=o.modifiers.new('Edge','BEVEL')
        b.width=rounding
        b.segments=4
        o.modifiers.new('Normals','WEIGHTED_NORMAL')
    return o
def light(pos,power,color,area=0):
    bpy.ops.object.light_add(type='AREA' if area else 'POINT',location=pos)
    o=bpy.context.object
    o.data.energy=power
    o.data.color=color
    if area:
        o.data.size=area
        o.rotation_euler=(Vector((0,0,1))-o.location).to_track_quat('-Z','Y').to_euler()
    else:o.data.shadow_soft_size=.45
    return o.data

import itertools
s.render.use_persistent_data=True
s.cycles.max_bounces=1
s.world.color=(.24,.37,.55)
keylight=light((-3,-5,7),900,(1,.8,.62),6)
rim=light((3,3,5),600,(.65,.8,1),4)
ink=mat('211928')
cream=mat('ffdeb0')
wood=mat('824438')
red=mat('c43c31')
leaf=mat('28776a')
mint=mat('62aa69')
sun=mat('ffce68',2)
def ball(o,pos,size,m):return shape(pos,size,m,o,'ball')
def box(o,pos,size,m,r=.04):return shape(pos,size,m,o,'box',r)
def cone(o,pos,size,m):return shape(pos,size,m,o,'cone')
def character(a):
    o=group(a['name'],(0,0,0));k=a['kind'];c=mat(a['paint'])
    animal=k in ['fox','rabbit','bear','cat','dog','owl']
    bot=k=='robot'
    ball(o,(0,0,.67),(.88,.75,1.04),c)
    ball(o,(0,-.28,.72),(.55,.22,.69),ivory if animal else c)
    if bot:
        box(o,(0,0,1.47),(1.24,.98,1),c,.24)
        box(o,(0,-.45,1.46),(1.06,.24,.66),night,.1)
        box(o,(0,0,2.08),(.06,.06,.3),steel)
        ball(o,(0,0,2.25),(.2,)*3,sun)
    else:
        ball(o,(0,0,1.47),(1.32,1.13,1.19),c if animal else cream)
        if animal:
            ball(o,(0,-.44,1.28),(.74,.36,.43),ivory)
            ball(o,(0,-.635,1.36),(.17,.13,.12),ink)
            ball(o,(0,.39,.58),(.52,.56,.53),ivory)
        else:
            ball(o,(0,.12,1.69),(1.36,1.12,1),wood)
            ball(o,(-.18,-.37,1.91),(.97,.43,.32),wood)
            ball(o,(0,-.54,1.3),(.16,.05,.06),wood)
            if k in ('wizard','princess','knight'):cone(o,(0,0,2.42),(1.17,1.17,1),gold if k=='princess' else c)
    arms=[];feet=[]
    for d in [-1,1]:
        if animal:
            h={'rabbit':1.05,'dog':.74,'bear':.42}.get(k,.62)
            ear=cone if k in ('cat','fox','owl') else ball
            z=1.5 if k=='dog' else 1.87+h*.22
            ear(o,(d*.46,0,z),(.44,.42,h),wood if k=='dog' else c).rotation_euler.y=d*.24
            if k=='rabbit':ball(o,(d*.46,-.15,z),(.23,.15,.79),mat('f7a698')).rotation_euler.y=d*.24
        ball(o,(d*.257,-.538,1.51),(.142,.113,.202),eye if bot else ink)
        ball(o,(d*.24,-.591,1.56),(.048,)*3,ivory)
        arm=group('Arm',(d*.42,0,.94));arm.parent=o
        ball(arm,(d*.058,-.06,-.245),(.26,.32,.61),c)
        ball(arm,(d*.08,-.07,-.51),(.25,)*3,ivory if animal or bot else cream)
        arms.append(arm)
        feet.append(ball(o,(d*.23,-.08,.17),(.39,.57,.33),wood if not animal else c))
    shape((0,0,1.015),(.91,.83,.15),red if animal else gold,o,'tube')
    return o,arms,feet
def environment(k):
    o=group(k,(0,0,0))
    rng=random.Random(17)
    ground=mat(dict(shore='efbf75',village='95b36a',forest='73a25a',meadow='a4c962',snow='e2f5ff',space='68659b')[k])
    box(o,(0,0,-.24),(26,20,.46),ground)
    sky=mat('172443' if k=='space' else '82c8e3',.45)
    box(o,(0,9,5),(42,.1,16),sky)
    for i in range(11):
        x=i*2-10
        ball(o,(x,7,rng.uniform(-.8,.1)),(5,4,rng.uniform(3,6)),steel if k in ('snow','space','shore') else leaf)
    if k=='shore':
        box(o,(0,5,.01),(24,7,.06),mat('2b98b2'))
        for i in range(24):box(o,(rng.uniform(-8,8),rng.uniform(1.6,5),.065),(.65,.05,.01),ivory)
    elif k=='village':
        for i,x in enumerate([-6,-3,0,3,6]):
            y=5.5 if not x else 4.5
            box(o,(x,y,.89),(2.38,2,1.78),[gold,cream,steel][i%3])
            cone(o,(x,y,2.18),(3.8,3.8,1.22),red)
            box(o,(x,y-1,.65),(.64,.15,1.3),wood)
            for d in [-1,1]:box(o,(x+d*.8,y-1,1.35),(.43,.16,.64),sun)
    elif k=='space':
        ball(o,(3,6,3.8),(2.4,)*3,red)
        for i in range(70):ball(o,(rng.uniform(-10,10),7,rng.uniform(1,7)),(.055,)*3,sun)
    else:
        for i in range(15):
            x=rng.uniform(-8,8);y=rng.uniform(2.5,6);h=rng.uniform(1.8,4.2)
            if k=='meadow' and abs(x)<4:continue
            box(o,(x,y,.8),(.34,.34,1.6),wood)
            for j in range(3):cone(o,(x,y,h*(.49+j*.22)),(2-j*.33,2-j*.33,h*.63),ivory if k=='snow' else [leaf,mint,leaf][j])
    for i in range(38):
        x=rng.uniform(-6,6);y=rng.uniform(-2,2)
        if abs(x)<3 and abs(y)<1:continue
        ball(o,(x,y,0),(.29,.26,.26),[gold,ivory,red][i%3] if k in ('forest','meadow','village') else steel)
    return o,sky.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength']
def item(k):
    o=group(k,(0,0,0))
    if k=='lantern':
        shape((0,0,0),(.32,.32,.43),sun,o,'tube')
        for d in [-1,1]:shape((0,0,d*.22),(.4,.4,.08),night,o,'tube')
        cone(o,(0,0,.34),(.38,.38,.22),gold)
    elif k=='star':
        for i in range(5):
            a=i*math.tau/5
            cone(o,(.17*math.sin(a),0,.17*math.cos(a)),(.32,.22,.44),sun).rotation_euler.y=a
    elif k=='ball':ball(o,(0,0,0),(.48,)*3,red)
    elif k=='flower':
        box(o,(0,0,-.15),(.06,.06,.46),leaf)
        for i in range(6):ball(o,(.16*math.sin(i*1.047),0,.16*math.cos(i*1.047)),(.2,)*3,red)
        ball(o,(0,-.08,0),(.21,)*3,gold)
    elif k=='key':
        ball(o,(0,0,.16),(.27,.1,.27),gold)
        box(o,(0,0,-.12),(.08,.1,.38),gold)
        box(o,(.07,0,-.24),(.21,.1,.08),gold)
    else:
        box(o,(0,0,0),(.48,.18 if k=='book' else .48,.5),red)
        box(o,(0,0,0),(.08,.2 if k=='book' else .49,.52),gold)
    return o
stars=group('Night sky',(0,0,0))
rng=random.Random(71)
for j in range(43):
    ball(stars,(rng.uniform(-7,7),2.7,rng.uniform(2.23,4.1)),(.043,)*3,sun)
actors=[character(a) for a in p['actors']]
sets={k:environment(k) for k in sorted({b['place'] for b in p['shots']})}
props={k:item(k) for k in sorted({b['prop']['kind'] for b in p['shots'] if b['prop']})}
bpy.ops.object.camera_add()
cam=s.camera=bpy.context.object
cam.data.lens=46
def key(o,prop,f,value):
    setattr(o,prop,value)
    o.keyframe_insert(data_path=prop,frame=f)
for i,b in enumerate(p['shots']):
    s.timeline_markers.new(str(i+1)+' '+b['place']+' / '+b['action'],frame=b['first'])
    for f in (b['first'],b['last']):
        for k,(o,em) in sets.items():
            key(o,'location',f,(0,0,0 if k==b['place'] else -60))
            key(em,'default_value',f,.014 if b['night'] else .58)
        key(stars,'location',f,(0,0,0 if b['night'] else -32))
        key(keylight,'energy',f,275 if b['night'] else 980)
        key(s.world,'color',f,(.022,.04,.12) if b['night'] else (.27,.34,.44))
    for f in range(b['first'],b['last']+1):
        t=(f-b['first'])/(b['last']-b['first']);u=t*t*(3-2*t)
        n=len(b['cast']);stride=math.sin(t*math.tau*3)
        for j,(o,arms,feet) in enumerate(actors):
            if j not in b['cast']:
                key(o,'location',f,(0,0,-40));continue
            x=(b['cast'].index(j)-(n-1)/2)*1.94
            act=b['action'] if j==b['focus'] or b['text'].lower().startswith('they ') else 'idle'
            walk=act=='walk'
            if walk:x+=(u-1)*(.65 if n>1 else 1.4)
            z=.025+.022*math.sin(f*.31)+(.11*abs(stride) if walk else .66*math.sin(math.pi*t) if act=='jump' else 0)
            key(o,'location',f,(x,0,z))
            key(o,'rotation_euler',f,(.38*math.sin(math.pi*t) if act=='bow' else 0,.038*math.sin(t*math.tau),u*math.tau if act=='dance' else .27 if walk else -.15*x))
            for h,d in enumerate([-1,1]):
                key(arms[h],'rotation_euler',f,(d*stride*.52 if walk else 0,-d*(2.18+.44*stride if act=='wave' and h==0 else .16),0))
                key(feet[h],'location',f,(d*.23,-.08+(.18*d*stride if walk else 0),.17))
        prop=b['prop']
        for k,o in props.items():
            pos=(0,0,-32)
            if prop and k==prop['kind']:
                if prop['owner']!=None:pos=actors[prop['owner']][0].location+Vector((.55,-.52,.65))
                elif prop['place']==b['place']:pos=(.75,-.73,.39)
            key(o,'location',f,pos)
        dist=max(8.15,3.15*n)+(.85 if i%2==0 else 0)-.54*u
        aim=Vector((-.42*(1-u) if n==1 and b['action']=='walk' else 0,0,1.27))
        pos=Vector(((-1)**i*(1.55-u),-dist,2.58+.38*u))
        key(cam,'location',f,pos)
        key(cam,'rotation_euler',f,(aim-pos).to_track_quat('-Z','Y').to_euler())
s.frame_set(1)
s.render.filepath='//frames/'
s.render.use_sequencer=False
if (root/'voice.wav').exists():s.sequence_editor_create().strips.new_sound('Narration',str(root/'voice.wav'),1,1)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.shading.color_type='MATERIAL'
        area.spaces.active.overlay.show_overlays=False
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=str(root/'studio.blend'))
if (root/'production.json').exists():
    import datetime
    path=root/'production.json'
    state=json.loads(path.read_text(encoding='utf8'))
    state['events'].append(dict(step=3,detail='Rendering shot previews first, then the remaining animation frames.',time=datetime.datetime.now().isoformat(timespec='seconds')))
    tmp=path.with_suffix('.writing')
    tmp.write_text(json.dumps(state),encoding='utf8')
    tmp.replace(path)
for f in p['frames']:
    s.frame_set(f)
    s.render.filepath=str(root/f'frames/{f:05}.png')
    bpy.ops.render.render(write_still=True)
    with open(root/'progress.txt','a') as log:print(f,file=log)
