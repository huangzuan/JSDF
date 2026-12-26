"""Add VL35 and the VH26/27/29 liveries without changing existing sets.

Wrap illustrations are original simplified drawings, not photo texture copies.
"""
import base64
import copy
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw
from generate_1230 import ASSETS, CATALOG, paint_number, path_for
from generate_1422 import paint_gangways
from generate_1430 import Atlas, decal, update_vw32_front
from generate_5800_sets import mark, save
from train_floors import area, pixel

TARGET = ASSETS / 'kintetsu1026'
SETS = {
 'vl35': ([1035,1185,1085,1135], ['cab_1','trailer','trailer_m','cab_2'], 'A更新 LCD'),
 'vh26': ([1026,1176,1076,1196,1096,1126], ['cab_1','trailer','trailer_m','trailer','trailer_m','cab_2'], '台湾ラッピング風'),
 'vh27': ([1027,1177,1077,1197,1097,1127], ['cab_1','trailer','trailer_m','trailer','trailer_m','cab_2'], 'ならしかトレイン風'),
 'vh29': ([1029,1179,1079,1199,1099,1129], ['cab_1','trailer','trailer_m','trailer','trailer_m','cab_2'], 'ならしかトレイン風'),
}
PAINT = {(243,238,227,255),(147,32,54,255)}


def deer(draw, x, y, scale=1, grazing=False):
    def box(a,b,c,d): return (x+a*scale,y+b*scale,x+c*scale,y+d*scale)
    body='#a9774e'; edge='#77513d'
    draw.ellipse(box(0,0,40,21), fill=body, outline=edge)
    draw.polygon([(x+30*scale,y+11*scale),(x+34*scale,y-18*scale),(x+43*scale,y-17*scale),(x+40*scale,y+13*scale)],fill=body)
    draw.ellipse(box(32,-25,52,-13),fill=body,outline=edge)
    draw.polygon([(x+34*scale,y-22*scale),(x+28*scale,y-35*scale),(x+41*scale,y-26*scale)],fill=body)
    draw.ellipse(box(44,-22,46,-20),fill='#312a28')
    for a in (6,14,29,35): draw.line((x+a*scale,y+15*scale,x+(a-2)*scale,y+42*scale),fill=edge,width=max(1,round(3*scale)))
    for a,b in ((9,5),(18,4),(27,6),(13,11),(23,12)): draw.ellipse(box(a,b,a+3,b+2),fill='#f3e0bc')


def art(index, face):
    side=face in ('east','west'); w=1280 if side else 176
    im=Image.new('RGBA',(w,176)); d=ImageDraw.Draw(im)
    # Three paired scenes correspond to end, intermediate and inner cars.
    scene=min(index,5-index) if side else 0
    sky,land=(('#8fbbe0','#a3c06f'),('#caa8cf','#e3ad78'),('#8eb7b2','#c9b789'))[scene]
    from PIL import ImageColor
    import random
    rng=random.Random(1026+scene)
    rgb=ImageColor.getrgb(sky)
    for y in range(176):
        t=min(1,y/145)
        d.line((0,y,w,y),fill=tuple(int(v+(248-v)*t*.84) for v in rgb))
    for n in range(w//8):
        x=rng.randrange(w); y=rng.randrange(6,67)
        d.arc((x,y,x+rng.randrange(8,42),y+5),180,350,fill='#e6e7e3')
    for layer,col in enumerate(('#bacba1',land)):
        pts=[(x,142+layer*12+7*math.sin(x/102+index)) for x in range(0,w+9,8)]
        d.polygon(pts+[(w,176),(0,176)],fill=col)
    if scene:
        for x in range(65,w,210):
            d.rectangle((x,89,x+8,156),fill='#795c55')
            for n in range(95):
                dx=rng.randrange(-65,66); yy=rng.randrange(6,74)
                d.ellipse((x+dx,yy,x+dx+17,yy+17),fill=rng.choice(
                    ('#ce90b1','#f7cfda','#e9abc3') if scene==1 else ('#578f82','#91b69a','#669f9b')))
        for x in (193,816):
            d.rectangle((x,118,x+99,153),fill='#af6149')
            for level in range(3):
                y=119-level*16; inset=level*12
                d.polygon([(x-12+inset,y),(x+49,y-22),(x+114-inset,y)],fill='#714d50')
    for n in range(w//2):
        x=rng.randrange(w); y=rng.randrange(153,176)
        d.line((x,y,x+2,y-3),fill=rng.choice(('#acc580','#bfc988','#89a571')))
    if side:
        for x,scale in ((38,1.12),(266,1.52),(566,1.26),(924,1.43),(1146,1.05)):
            deer(d,x,171-42*scale,scale)
        for x,dress in ((417,'#3c7198'),(808,'#3e5251')):
            d.ellipse((x,40,x+25,69),fill='#544444')
            d.ellipse((x+4,48,x+23,67),fill='#edc09c')
            d.polygon([(x+6,68),(x+25,68),(x+34,109),(x-2,111)],fill='#eee5d8')
            d.polygon([(x+2,106),(x+32,105),(x+48,146),(x-18,148)],fill=dress)
            for dx in (3,19):d.line((x+dx,145,x+dx+2,167),fill='#6c5551',width=5)
    else:
        deer(d,4,127,1.04)
        d.ellipse((126,98,146,120),fill='#4d3732')
        d.polygon([(127,120),(144,120),(154,157),(118,157)],fill='#e8dbb9')
        d.polygon([(123,146),(149,146),(160,171),(116,171)],fill='#af4944')
    return im


def wrap_deer(model, texture, index):
    original=texture.copy(); source=original.load(); target=texture.load()
    designs={face:art(index,face) for face in ('east','west','north','south')}
    done=set()
    for e in model['elements']:
        if e['name']!='shell' and not e['name'].startswith('door_'): continue
        x,y,z=e['from']; X,Y,Z=e['to']
        if Y<=0 or y>=43: continue
        for face,design in designs.items():
            if face not in e['faces']: continue
            side=face in ('east','west')
            if side and ((face=='east' and X<20) or (face=='west' and x>-20)): continue
            if not side and (Z<148 if face=='south' else z>-148): continue
            a,b,c,d=map(int,e['faces'][face]['uv'])
            if (face,a,b,c,d) in done or a==c or b==d: continue
            done.add((face,a,b,c,d)); low,high=(z,Z) if side else (x,X)
            for j in range(min(b,d),max(b,d)):
                h=Y-(Y-y)*(j+.5-b)/(d-b); row=max(0,min(175,int((44-h)*4)))
                for i in range(min(a,c),max(a,c)):
                    if source[i,j] not in PAINT: continue
                    u=(i+.5-a)/(c-a)
                    if face in ('east','north'):u=1-u
                    offset=low+u*(high-low)
                    col=max(0,min(design.width-1,int((offset+(160 if side else 22))*4)))
                    target[i,j]=design.getpixel((col,row))
    # Spot pattern on the seat fabric, without recolouring frames or side panels.
    for e in model['elements']:
        if e['name']!='inside':continue
        x,y,z=e['from']; X,Y,Z=e['to']
        if not (abs(x+X)>=26 and ((y,Y)==(5,7) or (y,Y) in ((7,14),(7,16)))):continue
        # Keep the donor's priority-seat fabric distinct from the deer pattern.
        if abs(x+X) in (30, 36):
            continue
        for face in e['faces'].values():
            a,b,c,d=map(int,face['uv'])
            for j in range(min(b,d),max(b,d)):
                for i in range(min(a,c),max(a,c)):
                    texture.putpixel((i,j),((234,213,176,255) if (i%9,j%7) in ((2,2),(3,2),(6,5)) else (169,124,85,255)))


def deer_posters(model, texture):
    """Original shoji and deer illustrations for the hanging and door boards."""
    for e in model['elements']:
        if e['name'] != 'inside':
            continue
        x, y, z = e['from']
        X, Y, Z = e['to']
        if (x, y, X, Y) == (-9, 29, 9, 35):
            faces = ('north', 'south')
        elif (y, Y, Z-z) in ((33,36,16), (35,37,18)) and abs(x+X)>30:
            faces = ('east', 'west')
        else:
            continue
        for face in faces:
            a,b,c,d = map(int, e['faces'][face]['uv'])
            w,h = abs(c-a),abs(d-b)
            art = Image.new('RGBA', (w*10,h*10), '#f9e8c6')
            pen = ImageDraw.Draw(art)
            for col in range(0,w*10,30):
                pen.line((col,0,col,h*10), '#b68755', 3)
            for row in range(0,h*10,20):
                pen.line((0,row,w*10,row), '#b68755', 2)
            pen.ellipse((w*5-20,1,w*5+20,h*10-1), '#f8d8a1')
            pen.ellipse((w*5-14,h*5-10,w*5+14,h*5+11), '#8c4e2c')
            for side in (-1,1):
                cx = w*5 + side*10
                pen.line((cx,h*5-6,cx+side*8,2), '#61371e', 4)
                pen.ellipse((cx-2,h*5-2,cx+2,h*5+2), '#211a16')
            pen.ellipse((w*5-6,h*5+3,w*5+6,h*5+10), '#fff1d2')
            texture.paste(art.resize((w,h),Image.Resampling.LANCZOS), (min(a,c),min(b,d)))


def deer_handles(model, texture, number):
    # Separate artwork for the long handles over the benches.
    atlas = Atlas(model, texture)
    art = Image.new('RGBA', (16, 7))
    pen = ImageDraw.Draw(art)
    for x in (0, 8):
        pen.ellipse((x+1, 2, x+6, 6), fill='#aa7147')
        pen.point((x+2, 4), '#26211b')
        pen.point((x+5, 4), '#26211b')
        pen.rectangle((x+3, 5, x+4, 6), '#ffedce')
        for offset in (0, 7):
            pen.line((x+offset, 1, x+offset, 3), '#875132')
        pen.line((x+2, 0, x+2, 2), '#744124')
        pen.line((x+5, 0, x+5, 2), '#744124')
    u, v, _, _ = atlas.add(art)
    for e in list(model['elements']):
        if e['name'] != 'inside' or abs(e['from'][0]+e['to'][0]) != 17:
            continue
        if (e['from'][1], e['to'][1]) != (29, 32):
            continue
        x = sum((e['from'][0], e['to'][0])) / 2
        z = sum((e['from'][2], e['to'][2])) / 2
        if min(abs(z-center) for center in (-108,-36,36,108)) < 13:
            continue
        decal(model, 'inside', f'{number}/deer/{x}/{z}', [x, 25, z-4], [x, 32, z+4],
              'east', [u,v,u+8,v+7])
        grip = model['elements'][-1]
        grip.update(box_uv=True, uv_offset=[u,v-8])
        grip['faces']['west'] = {'uv':[u+8,v,u+16,v+7], 'texture':0}


def taiwan(model, texture, key, index):
    atlas=Atlas(model,texture)
    # VH26 has local panels over the original red/white livery, not a full wrap.
    colors=('#37a6bb','#d88054','#5fa589','#a47eb3','#bc963c','#cf708a')
    for panel,z in enumerate((-72,0,72)):
        bg=('#ec873d','#aac863','#61aed0','#ce869c','#dec76c','#73b8ab')[(panel+index)%6]
        p=Image.new('RGBA',(112,54),bg); d=ImageDraw.Draw(p)
        mark(p,(4,3,75,13),'台北へようこそ','#fff5e6')
        mark(p,(75,5,33,9),'TAIPEI','#fff5e6')
        for n in range(12):
            x=n*10; h=7+(n*7+panel*5)%14
            d.rectangle((x,50-h,x+8,52),fill=colors[(n+index)%6])
        for level in range(6):
            y=47-level*4;d.polygon([(78,y),(90,y),(89,y+4),(80,y+4)],fill='#427b87')
        d.line((84,16,84,26),fill='#476e75')
        uv=atlas.add(p)
        for side,face in ((1,'east'),(-1,'west')):
            x=22.09*side
            decal(model,'shell',key+f'/taiwan/{face}/{z}',[x,1,z-15],[x,15.5,z+15],face,uv)
    if any(e['name']=='front_dest' for e in model['elements']):
        e=next(e for e in model['elements'] if e['name']=='front_dest'); z=e['from'][2]+(-.08 if e['from'][2]<0 else .08)
        face='north' if z<0 else 'south'
        near_x=-13 if z<0 else 13
        for x,size,roundel in ((near_x,6,True),(-near_x,2,False)):
            badge=Image.new('RGBA',(48,48))
            pen=ImageDraw.Draw(badge)
            if roundel:
                pen.ellipse((1,1,46,46),fill='#fffaf2')
                pen.arc((8,12,39,34),12,162,fill='#3c93a7',width=4)
                mark(badge,(8,9,32,11),'台北','#586877')
            else:
                pen.rectangle((0,0,47,47),fill='#74c5dc')
                pen.polygon([(9,38),(22,10),(39,38)],fill='#faf1b3')
            decal(model,'shell',key+f'/badge/{x}',[x-size/2,10-size/2,z],
                  [x+size/2,10+size/2,z],face,atlas.add(badge))


def updated(model, texture, key, cab):
    atlas=Atlas(model,texture)
    if cab:update_vw32_front(model,atlas,key)
    button=Image.new('RGBA',(8,18),'#3c4547'); ImageDraw.Draw(button).ellipse((1,4,6,9),fill='#e4b84c')
    uv=atlas.add(button)
    for side,face in ((1,'east'),(-1,'west')):
        for z in (-108,-36,36,108):
            x=side*22.55
            for shift in (-14,13):decal(model,'shell',key+f'/button/{face}/{z}/{shift}',[x,14,z+shift],[x,17,z+shift+1.3],face,uv)
        camera=Image.new('RGBA',(24,12),'#f0ece1'); ImageDraw.Draw(camera).rectangle((7,3,16,9),fill='#242f33')
        cam_uv=atlas.add(camera)
        for z in (-126,124):
            x=side*23.05;decal(model,'shell',key+f'/camera/{face}/{z}',[x,35,z],[x,37,z+3],face,cam_uv)
        speaker=Image.new('RGBA',(24,12),'#aaa9a3'); d=ImageDraw.Draw(speaker)
        for x in range(3,22,3):d.line((x,2,x,9),fill='#4b5050')
        decal(model,'shell',key+f'/speaker/{face}',[side*20.6,43,-4],[side*20.6,45,4],face,atlas.add(speaker))
    if cab:
        # Visual second electrical contact tier. A flat face needs only one atlas slot.
        graphic=Image.new('RGBA',(32,12),'#393d40');d=ImageDraw.Draw(graphic)
        for x in range(3,30,4):d.rectangle((x,3,x+1,8),fill='#a5a29a')
        z=next(e for e in model['elements'] if e['name']=='front_dest')['from'][2]
        face='north' if z<0 else 'south'; z=math.copysign(159.1,z)
        decal(model,'shell',key+'/electric-coupler-upper',[-4,-3.8,z],[4,-1,z],face,atlas.add(graphic))


def save_model(model, texture_path, stem):
    ids={e['uuid'] for e in model['elements']}
    for group in model['outliner']:group['children']=[u for u in group['children'] if u in ids]
    model['name']=model['model_identifier']=stem
    model['textures'][0].update(name=texture_path.name,source='data:image/png;base64,'+base64.b64encode(texture_path.read_bytes()).decode())
    save(TARGET/'models'/f'{stem}.bbmodel',model)


def main():
    data=json.loads(CATALOG.read_text()); originals={v['id']:v for v in data['vehicles']}
    additions=[];formations=[]
    for code,(numbers,roles,title) in SETS.items():
        cars=[]
        for index,(number,role) in enumerate(zip(numbers,roles)):
            donor='kintetsu_1620_'+('vg23_' if code=='vl35' else '')+role
            v=copy.deepcopy(originals[donor]);ref=v['models'][0]
            model=json.loads(path_for(ref['modelResource']).read_text())
            texture=Image.open(path_for(ref['textureResource'])).convert('RGBA')
            prefix='kintetsu_1026_'+code
            kind='モ' if role in ('cab_1','trailer_m') else 'ク' if role=='cab_2' else 'サ'
            v.update(id=f'{prefix}_{number}',name=f'近鉄1026系 {code.upper()} {title} {kind}{number} ロング',
                     description=f'近鉄 奈良線系統 1026系 {code.upper()} {len(numbers)}両 {title}',width=2.8,
                     tags=[f'family:{prefix}','iso_3166:JP','doors:4',f'type:{role}'])
            if number==1096:model=json.loads((TARGET/'models/motor_dual.bbmodel').read_text())
            if code in ('vh27','vh29'):wrap_deer(model,texture,index)
            paint_number(model,texture,number)
            paint_gangways(model,texture,*(("#828488","#535559") if code in ('vh27','vh29') else ("#ae3046","#71182b")))
            for e in model['elements']:
                if area(e)=='floor':
                    a,b,c,d=map(int,e['faces']['up']['uv'])
                    for x in range(a-c):
                        for z in range(b-d):
                            color = pixel('A' if code=='vl35' else 'S', x, z)
                            if code in ('vh27','vh29'):
                                delta = (x*17+z*31)%13-6
                                color = (104+delta, 148+delta, 89+delta, 255)
                            texture.putpixel((c+x,d+z), color)
            if code=='vl35':
                palette={(147,32,54,255):(164,51,57,255),(243,238,227,255):(243,231,211,255)}
                for part in model['elements']:
                    if part['name']=='shell' or part['name'].startswith('door_'):
                        for face in part['faces'].values():
                            a,b,c,d=map(int,face['uv'])
                            for u in range(min(a,c),max(a,c)):
                                for vrow in range(min(b,d),max(b,d)):
                                    color=texture.getpixel((u,vrow))
                                    if color in palette:texture.putpixel((u,vrow),palette[color])
                updated(model,texture,str(number),role.startswith('cab'))
            if code in ('vh27','vh29'):
                deer_posters(model, texture)
                deer_handles(model, texture, number)
            if code=='vh26':taiwan(model,texture,str(number),index)
            texture_path=TARGET/'textures'/f'{number}.png'; texture.save(texture_path)
            ref['textureResource']=f'kintetsu1026:textures/{number}.png'
            # A single geometry serves all three two-pantograph middle cars.
            if number in (1096,1097,1099):ref['modelResource']='kintetsu1026:models/motor_dual.bbmodel'
            if code in ('vh27','vh29'):
                stem = f'deer_{number}'
                save_model(model,texture_path,stem)
                ref['modelResource']=f'kintetsu1026:models/{stem}.bbmodel'
            if code in ('vl35','vh26'):
                stem=f'{code}_{role}'+('_dual' if number==1096 else '')
                # VH26 has two trailers with distinct texture atlases but identical geometry.
                save_model(model,texture_path,stem);ref['modelResource']=f'kintetsu1026:models/{stem}.bbmodel'
            cars.append(v)
        items=[{'id':v['id'],'whitelisted_cars':str(i+1)} for i,v in enumerate(cars)]
        formations.extend({'prefix':v['id'],'items':copy.deepcopy(items)} for v in cars)
        additions.extend(cars)
    prefixes=tuple('kintetsu_1026_'+code+'_' for code in SETS)
    data['vehicles']=[v for v in data['vehicles'] if not v['id'].startswith(prefixes)]+additions
    data['train_formations']=[f for f in data['train_formations'] if not f['prefix'].startswith(prefixes)]+formations
    save(CATALOG,data)
    from add_door_buttons import apply_buttons
    apply_buttons(("kintetsu_1026_vl35_",))
    print(f'Added {len(additions)} cars: VL35 (4), VH26/VH27/VH29 (6 each).')

if __name__=='__main__':main()
