import re, textwrap, subprocess,math,json
from runtime import BASE, BLENDER, FF, ff
SETS={'forest':'forest woods wood woodland trees jungle grove pine','village':'town village city street cottage house home castle school shop market','shore':'beach sea ocean coast shore island lighthouse harbor harbour pier river lake water','snow':'snow winter ice snowy frozen glacier','space':'space planet moon spaceship galaxy asteroid','meadow':'meadow field garden park valley hill flowers farm plains'}
SPECIES='fox rabbit bunny cat kitten dog puppy bear robot owl boy girl man woman child wizard knight princess explorer'.split()
COLORS={'red':'cd3a37','orange':'df652a','blue':'2872bc','green':'3f996a','yellow':'e9ae2b','purple':'9052bd','pink':'d45685','white':'eee3d6','black':'292337','brown':'975933'}
PROPS={'lantern':'lantern light lamp torch beacon','star':'star crystal gem jewel','box':'box treasure present parcel package','ball':'ball apple fruit','book':'book letter map note','flower':'flower rose blossom','key':'key'}
def hit(line,words):
    return re.search(r'\b(?:'+words.replace(' ','|')+r')\b',line,re.I)
def split(text):
    lines=[]
    for chunk in re.split(r'(?<=[.!?。！？])\s+|[\r\n]+|(?<=[。！？])',text.strip()):
        if chunk.strip():lines.extend(textwrap.wrap(chunk.strip(),100,break_on_hyphens=False))
    if not lines:raise ValueError('Enter a story first.')
    return lines
def cast(lines):
    actors={}
    for line in lines:
        for m in re.finditer(r'\b([A-Z][a-z]+)\b',line):
            name=m[1]
            if name in actors or hit(name,'a an the they it she he we you i his her its one on in out into at to by two three then after before later finally when once as that there this their suddenly soon next now meanwhile and but so from with under near beyond every all together far for high deep last each outside back across through morning night') or hit(name,' '.join(SPECIES)) or any(hit(name,v) for v in SETS.values()):continue
            if name.lower() in COLORS:continue
            tail=line[m.end():].replace(', ', ' ',1).split(' and ')[0][:34]
            desc=tail if re.match(r'^ (?:the |a |was |is |an )',tail) else line[max(0,m.start()-28):m.start()]
            actors[name]=desc
    for line in lines:
        for m in re.finditer(r'\b('+'|'.join(SPECIES)+r')\b',line,re.I):
            if any(hit(d,m[1]) for d in actors.values()):continue
            actors.setdefault(m[1].title(),line[max(0,m.start()-20):m.end()])
    result=[]
    for i,(name,desc) in enumerate(list(actors.items())[:4] or [('Hero','child')]):
        kind=next((k for k in SPECIES if hit(desc,k)),'child')
        kind={'bunny':'rabbit','kitten':'cat','puppy':'dog'}.get(kind,kind)
        paint=next((c for k,c in COLORS.items() if hit(desc,k)),{'fox':'e96626','rabbit':'ede1d2','bear':'985d3a','dog':'b67245','owl':'a26746'}.get(kind,['2797ab','ca4676','eca72c','7350b7'][i]))
        result.append(dict(name=name,kind=kind,paint=paint))
    return result
def direct(lines,actors):
    place='meadow'; dark=False; seen=[]; focus=0; prop=None; shots=[]
    for i,line in enumerate(lines):
        matches=[(m.start(),k) for k,words in SETS.items() for m in [hit(line,words)] if m]
        if matches:place=max(matches)[1]
        if hit(line,'night midnight dusk dark moonlight evening stars sunset'):dark=True
        if hit(line,'day daylight morning dawn sunrise noon sunny'):dark=False
        mentioned=[j for j,a in enumerate(actors) if hit(line,a['name']+' '+a['kind'])]
        named=sorted((match.start(),j) for j,a in enumerate(actors) if (match:=hit(line,a['name'])))
        if named:mentioned=[j for _,j in named]+[j for j in mentioned if all(j!=h for _,h in named) and actors[j]['kind']==actors[j]['name'].lower()]
        if mentioned:focus=mentioned[0]
        for j in mentioned or [focus]:
            if j not in seen:seen.append(j)
        item=next((k for k,words in PROPS.items() if hit(line,words)),None)
        if item and (not prop or prop['kind']!=item):prop=dict(kind=item,owner=focus,place=None)
        if prop:
            prop=prop.copy()
            if hit(line,'gave handed passed gives hands offered') and len(mentioned)>1:prop.update(owner=mentioned[-1],place=None)
            if hit(line,'dropped placed left lost buried set'):prop.update(place=place,owner=None)
            if hit(line,'picked took held carried grabbed found'):prop.update(place=None,owner=focus)
        act=next((k for k,w in [('jump','jumped jumps leapt hopped bounced flew flies soared'),('wave','waved waves greeted hello'),('bow','bowed bent found picked looked searched slept sad'),('walk','walked walks went ran runs raced traveled crossed carried approached entered returned arrived followed headed'),('dance','danced spun twirled') ] if hit(line,w)),'idle')
        shots.append(dict(text=line,place=place,night=dark,cast=seen.copy(),focus=focus,prop=prop,action=act))
    return shots
def cmd(args,root):
    with open(root/'process.log','a') as log:
        subprocess.run(args,cwd=root,stdin=subprocess.DEVNULL,check=True,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
def clock(t):
    h,r=divmod(round(t*1000),3600000);m,r=divmod(r,60000);s,ms=divmod(r,1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'
