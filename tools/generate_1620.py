#!/usr/bin/env python3
"""Generate original Kintetsu 1620-inspired MTR 4 resources and editable models."""
from pathlib import Path
import json
import uuid, sys, copy
VE = "--1252" in sys.argv
NS = "kintetsu1252" if VE else "kintetsu1620"
from PIL import Image, ImageDraw, ImageFont

END_WINDOW_WIDTH = 12  # Each main pane is 14 model units wide.
DOOR_HALF_WIDTH = 12
BLOCK_UNITS = 16
LCD_TILT = 12  # degrees towards riders, approximate
DOOR_GROUPS = tuple(f'{side}{index}' for side in ('r', 'l') for index in range(4))
WALK_MARKERS = ('floor_area', 'door_sill_', 'doorway_')
ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / 'train-pack'
ASSETS = PACK / 'assets' / NS
MODELS = ASSETS / 'models'
PROPS = ASSETS / 'properties'
TEX = ASSETS / 'textures'
for directory in (MODELS, PROPS, TEX, PACK / 'assets' / 'mtr'):
    directory.mkdir(parents=True, exist_ok=True)

def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')

def uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, NS + '/' + name))

colors = {
    'cream': '#e8d7b4', 'cream_shadow': '#c6b595', 'maroon': '#8d2035',
    'maroon_dark': '#64182a', 'trim': '#b74a52', 'roof': '#9c9d97',
    'roof_dark': '#666b69', 'steel': '#8c9699', 'dark': '#30363b',
    'rubber': '#20262b', 'seat': '#517866', 'seat_edge': '#345247',
    'interior': '#e9e2ce', 'floor': '#77746b', 'gold': '#b59b65',
    'lamp': '#fff0b1', 'tail': '#df3d35',
    'white': '#f5f1df', 'blue': '#4d7798', 'black': '#151b21',
}
from PIL import ImageColor
import math,base64,io
colors.update(cream='#f3eee3',maroon='#932036',maroon_dark='#651828',roof='#b9babb',glass=(45,79,93,40),wind=(17,41,54,85),seat='#9e4656',seat_edge='#673644',silver='#ced0cb',gasket='#45353a',amber='#e4b350',frame='#515559')
UV_SIZE=1024
S=4  # Supersample lettering and edges before exporting one pixel per UV unit.
atlas=Image.new('RGBA',(UV_SIZE*S,UV_SIZE*S))
draw=ImageDraw.Draw(atlas)
font_path=next(Path('/System/Library/Fonts').glob('* W6.ttc'))
colors.update(board='#ffffff',padding='#c7bdb4',liner='#e7e5de',seat='#9f404a',arm='#4d3937',
              handle='#f5e8b5',priority='#507969',lampstrip='#fffdf2',duct='#adb1b1',threshold='#e6bd50',
              rack='#b2b7b8',ad='#f5f2df',ad2='#fbedd6',brushed='#b8b8b4')
colors.update(gauge='#182124',monitor='#192b34',desk='#40545a',chair='#314b60',
              indicator='#76ebbc',visor='#25414f',cabpane=(70,118,133,48))
colors.update(door_skin='#dedbd2',door_trim='#a2a19b',door_edge='#fdd535',decal='#198695')
colors['wc']='#214667'
colors.update(seat='#89848b',seat_edge='#504e59',priority='#507276',floor='#96918b',
              motor_no='#f3eee3',trailer_no='#f3eee3')
numbers={'number':'1625','side_no':'1725','motor_no':'1675','trailer_no':'1775'}
variants = [('', 'LED', 'VG25'), ('_plain', '表示器なし 无屏', 'VG25'), ('_lcd', 'LCD', 'VG22'), ('_vg23', '更新車 ワイドLCD', 'VG23')]
if VE:
    variants = [('_ve52','更新仕様 LCD','VE52'),('_ve58','LED','VE58'),('_ve77','東武8000系 LED','VE77'),('_ve63','LED','VE63')]
    colors.update(jasmine='#f4f5ef',royal='#15569b',refresh='#52bada',tobu='#f4f5ef')
    colors.update(ve_paint='#b51d30',ve_red='#a43c49', ve_floor='#a8a39b', ve_floor_v='#968979')
    for suffix, _, formation in variants:
        for key, series in [('number','12'),('side_no','13')]:
            numbers[key+suffix]=series+formation[-2:]
            colors[key+suffix]=colors['cream']
for key, number in list(numbers.items()) if not VE else []:
    numbers[key+'_lcd'] = number[:-1]+'2'
    colors[key+'_lcd'] = colors['cream']
    numbers[key+'_vg23'] = number[:-1]+'3'
    colors[key+'_vg23'] = colors['cream']
colors.update(lcd_bg='#e8f4fa',lcd_band='#165589')
colors.update(blossom='#a6334d',orange_seat='#dc773e',new_floor='#b7a998',frost=(165,210,217,120))
cache={}
cursor=[1,1,0]
shelves=[]
def tile(mat,w,h,d):
    key=(mat,w,h,d)
    if key in cache:return cache[key]
    u,v,row=cursor
    W,H=2*(w+d),h+d
    if VE:
        # Reuse shelves of comparable height, reserving the destination UV area.
        shelf=min((r for r in shelves if r[2]>=H and r[0]+W<UV_SIZE),
                  key=lambda r:r[2],default=None)
        if shelf is None:
            shelf=[1,1+sum(r[2]+1 for r in shelves),H]
            shelves.append(shelf)
        u,v,row=shelf
        shelf[0]+=W+1
        cursor[:]=shelves[-1]
    else:
        if u+W>=UV_SIZE:u,v,row=1,v+row+2,0
        cursor[:]=[u+W+2,v,max(row,H)]
    if v+H>=UV_SIZE:raise ValueError((key,v))
    bg={'sign':'black','number':'cream','lc':'silver','accessible':'white','vent':'roof_dark','wheel':'dark','lamp_on':'cream','lamp_off':'cream','tail_on':'silver','tail_off':'silver','cabglass':'wind','side_no':'cream','stripe':'maroon','panel':'roof_dark'}.get(mat,mat)
    draw.rectangle(((u-1)*S,(v-1)*S,(u+W+1)*S-1,(v+H+1)*S-1),fill=colors[bg])
    rects={'east':[0,d,d,d+h],'north':[d,d,d+w,d+h],'west':[d+w,d,2*d+w,d+h],'south':[2*d+w,d,W,d+h],'up':[d+w,d,d,0],'down':[d+2*w,0,d+w,d]}
    for face,(x,y,r,b) in rects.items():
        if face in ['up','down']:continue
        a,t,L,Ht=(u+x)*S,(v+y)*S,(r-x)*S,(b-y)*S
        if L<6 or Ht<5:continue
        q=Image.new('RGBA',(L,Ht),colors[bg]); p=ImageDraw.Draw(q)
        def label(txt,box,color):
            i,j,k,l=box
            f=ImageFont.truetype(str(font_path),40)
            m=f.getbbox(txt); tmp=Image.new('L',(m[2]-m[0],m[3]-m[1]))
            ImageDraw.Draw(tmp).text((-m[0],-m[1]),txt,font=f,fill=255)
            q.paste(color,box,tmp.resize((k-i,l-j),Image.Resampling.LANCZOS))
        # MTR reads box UV only. Include a low-resolution header in its tile.
        if mat=='lcd_bg' and L>=6*S:
            p.rectangle((0,0,L-1,S-1),fill='#162e48')
            p.rectangle((0,0,2*S-1,S-1),fill='#0063ad')
        elif mat=='ad' and L==7*S and Ht==4*S:
            p.rectangle((0,0,L,Ht),fill='#07548b')
            p.ellipse((2,1,9,8),fill='#ffce65')
            p.polygon([(0,Ht),(8,7),(L,Ht)],fill='#58a9b1')
            label('伊勢',(11,2,27,11),'white')
        elif mat in ('ad','ad2') and L>=32 and Ht<=8:
            ink='#216a78' if mat=='ad' else '#ad4438'
            p.rectangle((0,0,L//3,Ht-1),fill=ink)
            p.ellipse((4,1,9,6),fill='#ffcf68')
            label('奈良' if mat=='ad' else '伊勢',(L//3+3,0,L-3,Ht),ink)
        elif mat in ('ad','ad2') and L>=32:
            ink='#216a78' if mat=='ad' else '#ad4438'
            p.rectangle((0,0,L-1,Ht-1),outline='#747573',width=2)
            p.rectangle((2,2,L//3,Ht-3),fill=ink)
            p.ellipse((6,4,16,14),fill='#ffcf68')
            p.polygon([(2,Ht-3),(L//5,9),(L//3,Ht-3)],fill='#89bca4')
            label('奈良' if mat=='ad' else '伊勢',(L//3+3,3,L-4,Ht-5),ink)
        elif mat=='duct':
            for k in range(4,L-2,8):p.line((k,1,k,Ht-2),fill='#525960',width=4)
        elif mat=='tobu' and L>=16:
            label('TOBU',(0,0,L,Ht),'#15569b')
        elif mat in numbers and L>=16:
            label(numbers[mat],(0,1,L,Ht-1),'#73162b')
        elif mat=='wc' and L>=24:
            label('WC',(3,5,L-3,Ht-5),'white')
        elif mat=='lc':
            p.rectangle((0,0,L-1,Ht-1),outline='#8f9292');label('L/C',(1,2,L-1,Ht-2),'#596072')
        elif mat=='accessible':
            p.ellipse((1,3,6,8),outline='#1959a6');p.line((3,1,3,5,6,5,7,7),fill='#1959a6')
        elif mat.startswith('lamp') and L==Ht:
            for pad,col in enumerate(['#473d35','#cec1a1','#554733','#ffcd63' if mat=='lamp_on' else '#757576','#fffbd8' if mat=='lamp_on' else '#969896']):
                p.ellipse((pad,pad,L-1-pad,Ht-1-pad),fill=col)
        elif mat.startswith('tail') and L>=20:
            p.rounded_rectangle((0,0,L-1,Ht-1),3,fill='#c7c9c6',outline='#494745')
            for i in range(3):p.rectangle((2+i*L//3,3,(i+1)*L//3-3,Ht-4),fill=('#f82726' if mat=='tail_on' else '#411420') if i==0 else '#68532c')
        elif mat in ('vent','panel'):
            p.rectangle((0,0,L-1,Ht-1),outline='#383f45')
            for k in range(3,L-2,4):p.line((k,2,k,Ht-3),fill='#242b30',width=2)
        elif mat=='wheel' and L==Ht:
            q=Image.new('RGBA',(L,Ht));p=ImageDraw.Draw(q)
            for pad,col in [(0,'#626263'),(2,'#232528'),(6,'#39383a'),(16,'#17191d'),(20,'#78797a')]:p.ellipse((pad,pad,L-1-pad,Ht-1-pad),fill=col)
        elif mat=='gauge' and L>=12 and Ht>=12:
            p.ellipse((1,1,L-2,Ht-2),fill='#0b1419',outline='#c5cecb',width=2)
            for i in range(9):
                rad=math.radians(145+31*i)
                p.line([(L/2+math.cos(rad)*k,Ht/2+math.sin(rad)*k) for k in (L*.29,L*.37)],fill='white',width=1)
            p.line((L/2,Ht/2,L*.27,Ht*.32),fill='#ff9461',width=2)
        elif mat=='monitor' and L>=16:
            p.rectangle((1,1,L-2,Ht-2),outline='#0d1416',width=2)
            for j in range(4,L-4,5):p.rectangle((j,4,j+2,7),fill='#81e2c5')
            p.line((4,Ht-5,L-5,Ht-5),fill='#e7b14e',width=2)
        elif mat in ('wind','glass','cabglass','cabpane'):
            p.rectangle((0,0,L-1,Ht-1),outline='#25292c',width=2)
            p.rectangle((2,2,L-3,5),fill=(18,35,49,100 if mat=="glass" else 150))
            p.polygon([(2,Ht*.68),(L-3,Ht*.18),(L-3,Ht*.29),(2,Ht*.79)],fill=(126,169,185,54 if mat=="glass" else 82))
            if mat=='cabglass':p.line((L*.42,Ht-1,L*.83,Ht*.78),fill='black',width=3)
        elif mat in ('blossom','orange_seat'):
            petal='#dc7582' if mat=='blossom' else '#ffbd75'
            for row in range(3,Ht,13):
                for col in range(3+row%8,L,14):
                    for dx,dy in ((0,-3),(3,0),(0,3),(-3,0)):
                        p.ellipse((col+dx-1,row+dy-1,col+dx+1,row+dy+1),fill=petal)
                    p.point((col,row),fill='#fff6d6')
        elif mat in ('seat','ve_red','priority','padding'):
            p.rectangle((0,0,L-1,Ht-1),outline='#575361' if mat=='seat' else '#827e78',width=2)
            p.line((2,2,L-3,2),fill='#b2aeb5' if mat=='seat' else '#ded9cf',width=2)
            if Ht>22:p.line((2,Ht-9,L-3,Ht-9),fill='#655f6a' if mat=='seat' else '#335948',width=2)
        atlas.paste(q,(a,t))
    cache[key]=([u,v],{f:{'uv':[u+x,v+y,u+r,v+b],'texture':0} for f,(x,y,r,b) in rects.items()})
    return cache[key]

class Model:
    def __init__(self, name):
        self.name, self.elements, self.groups = name, [], {}
    def box(self, group, lo, hi, material, face_materials=None):
        if any(a > b for a, b in zip(lo, hi)) or (lo[1]==hi[1] and not group.startswith(WALK_MARKERS)) or lo[0]==hi[0] or lo[2]==hi[2]:
            return
        if hi[2]-lo[2]>40 and group!='floor_area':
            for z in range(lo[2],hi[2],32):
                self.box(group,[*lo[:2],z],[*hi[:2],min(z+32,hi[2])],material)
            return
        key = uid(f'{self.name}/{len(self.elements)}')
        offset,faces=([0,0],{}) if group=='floor_area' else tile(material,*(max(1, round(b-a)) for a,b in zip(lo,hi)))
        self.elements.append({'name': group, 'uuid': key, 'type': 'cube', 'from': lo, 'to': hi,
            'origin': [0,0,0], 'uv_offset':offset,'box_uv':True, 'autouv': 0, 'faces': faces})
        self.groups.setdefault(group, []).append(key)
    def board(self,face,depth,y,width,*,height=4,offset_z=0):
        # A local +X points to the reader's left on the unrotated north face.
        yaw={'north':0,'south':180,'east':-90,'west':90}[face]
        nx,nz={'north':(0,-1),'south':(0,1),'east':(1,0),'west':(-1,0)}[face]
        wall='side' if nx else 'front'
        # Recess the destination blind in a dark surround with an alloy rim.
        rim = .5 if nx else 1
        for inset, border, material in [(.18,rim,'steel'),(.08,rim*.55,'rubber')]:
            reach=depth-inset
            transverse=width/2+border
            x,z=nx*(reach-.5),offset_z+nz*(reach-.5)
            dx,dz=(.5,transverse) if nx else (transverse,.5)
            self.box('shell',[x-dx,y-border,z-dz],[x+dx,y+height+border,z+dz],material)
        for role,a,b,paint,rect in [('dest',-width//2,width//2,'board',[8,820,488,932])]:
            w=b-a
            cx=nx*depth-nz*(a+b)/2
            cz=offset_z+nz*depth+nx*(a+b)/2
            x,z=cx-nx*.5,cz-nz*.5
            dx,dz=(1,w) if nx else (w,1)
            self.box('shell',[x-dx/2,y,z-dz/2],[x+dx/2,y+height,z+dz/2],paint)
            panel=self.elements[-1]
            if self.name.endswith(('_vg23','_ve52')):
                rect=[504,820,984,932]
                panel.update(uv_offset=tile('black',dx,height,dz)[0])
            panel['box_uv']=False
            panel['faces']={**panel['faces'],face:{'uv':rect,'texture':0}}
            # MTR uses the solid box UV beneath a separate live display plane.
            cx+=nx*.04
            cz+=nz*.04
            self.box(wall+'_'+role,[cx-w/2,y,cz],[cx+w/2,y+height,cz+1],paint)
            self.elements[-1].update(origin=[cx,y+height/2,cz],rotation=[0,yaw,0],visibility=False)
            self.elements[-1]['to'][2]=cz

    def write(self):

        outliner = [{'name': g, 'uuid': uid(self.name+'/'+g), 'origin': [0,0,0], 'rotation': [0,0,0],
                     'visibility':not g.startswith((*WALK_MARKERS, 'taillamp')),'export': True, 'children': children} for g, children in self.groups.items()]
        data = {'meta': {'format_version':'4.10','model_format':'modded_entity','box_uv':True},
                'name':self.name, 'model_identifier':self.name, 'modded_entity_version':'1.17_yarn',
                'modded_entity_flip_y':True, 'resolution':{'width':UV_SIZE,'height':UV_SIZE},
                'elements':self.elements, 'outliner':outliner,
                'textures':[{'id':'0','name':'body.png','width':UV_SIZE,'height':UV_SIZE,
                             'source':''}]}
        save(MODELS / (self.name+'.bbmodel'), data)

CAR_METRES = 20
HALF = CAR_METRES * 8
CONNECTED_END_INSET = 2  # Recess each connected end by 0.125 m.
GANGWAY_ANCHOR_INSET = 3 + CONNECTED_END_INSET

def body(name, cab_end=0, pantograph=False, suffix=''):
    toilet = name.startswith('trailer_wc')
    coupled = name.startswith('link_')
    m = Model(name+suffix)
    tobu = suffix=='_ve77'
    ve52 = suffix == '_ve52'
    updated = suffix in ('_vg23','_ve52')
    plate_suffix = suffix if suffix in ('_lcd','_vg23') else ''
    if VE: plate_suffix=suffix
    upholstery = 'blossom' if updated else 've_red' if suffix=='_ve58' else 'seat'
    end_seat = ('orange_seat' if updated else 'priority')
    # Keep each end fitting rigid. The outermost coupler sits at the car boundary.
    cab_shift = (174 + CONNECTED_END_INSET if coupled else 170) - HALF
    def shift(end):
        return cab_shift if cab_end == end else 166 + CONNECTED_END_INSET - HALF
    start, stop = -163 + shift(-1), 163 - shift(1)
    wrap = tobu
    def B(group, lo, hi, mat, faces=None):
        if wrap and mat in ('cream','maroon') and (group=='shell' or group.startswith('door_')):
            mat='jasmine'
        if VE and updated and mat=='maroon':
            mat='ve_paint'
        m.box(group,lo,hi,mat,faces)
    # Floor, ceiling and stepped roof. Coordinates are Blockbench units (16 = 1 m).
    B('shell', [-20,-2,start], [20,0,stop], 'new_floor' if updated else 've_floor_v' if suffix=='_ve58' else 've_floor' if VE else 'floor')
    # Four equal pitches about the car centre, with three metres between openings.
    pitch = 2 * DOOR_HALF_WIDTH + 3 * BLOCK_UNITS
    centers = [i * pitch // 2 for i in (-3, -1, 1, 3)]
    openings = [(z-DOOR_HALF_WIDTH,z+DOOR_HALF_WIDTH) for z in centers]
    eaves = [(start,stop,'cream')]
    if ve52:
        white_door = 0 if cab_end == -1 else len(openings)-1
        l,r = openings[white_door]
        eaves = [(start,l,'maroon'),(l,r,'cream'),(r,stop,'maroon')]
    for l,r,paint in eaves:
        B('shell', [-20,38,l], [20,40,r], paint)
    B('shell', [-19,40,start], [19,42,stop], 'roof')
    # Tangent strips share an axis, including across the split long boxes.
    for side in (-1,1):
        for angle in (15,45,75):
            left,right=sorted((side*20,side*22))
            first=len(m.elements)
            for l,r,paint in (eaves if angle==15 else [(start,stop,'roof')]):
                B('shell',[left,36,l],[right,40,r],paint)
            for strip in m.elements[first:]:
                strip.update(origin=[side*16,38,0],rotation=[0,0,side*angle])
    B('shell', [-16,42,start], [16,44,stop], 'roof')
    B('inside', [-20,37,start], [20,38,stop], 'interior')
    # Twin fluorescent strips with recessed housings and center air outlets.
    for x in (-11,8):
        B('inside',[x-1,36,start],[x+4,37,stop],'brushed')
        for z in range(-143,142,32):
            B('light',[x,35.8,z],[x+3,36.8,z+30],'lampstrip')
    for z in range(-120,121,40):
        B('inside',[-3,36,z-9],[3,37,z+9],'frame')
        for x in (-2,0,2):B('inside',[x-0.5,35.9,z-8],[x+.5,36.9,z+8],'duct')
    for z in [-70,0,70]:
        B('inside',[-10,35,z],[10,36,z+1],'steel')
        B('inside',[-9,29,z],[9,35,z+1],'ad' if z else 'ad2')

    # VG25 has a continuous central air-conditioning casing.
    B('shell',[-12,44,-88],[12,46,88],'roof_dark')
    for z in (-66,-22,22,66):
        B('shell',[-13,44,z-21],[13,47,z+21],'roof')
        B('shell',[-11,47,z-19],[11,48,z+19],'roof_dark')
        # Raised fan guards, service hatch and drip rails on the cooler.
        for fan in (z-11,z+11):
            B('shell',[-8,48,fan-7],[8,49,fan+7],'frame')
            for slat in range(-6,7,3):
                B('shell',[-7,49,fan+slat],[7,50,fan+slat+1],'steel')
        B('shell',[-10,48,z-3],[10,49,z+3],'roof')
        for edge in (-12,11):
            B('shell',[edge,47,z-20],[edge+1,48,z+20],'silver')
        for x in (-13,12):B('shell',[x,44,z-18],[x+1,47,z+18],'vent')
    for z in [-63,-27,16,50]:
        B('shell',[-16,-12,z-14],[16,-2,z+14],'frame')
        for x in (-17,16):B('shell',[x,-11,z-12],[x+1,-4,z+12],'panel')
        for sign in (-1,1):
            x=17 if sign>0 else -18
            for joint in (-12,0,11):
                B('shell',[x,-11,z+joint],[x+1,-4,z+joint+1],'steel')
            B('shell',[x,-12,z-13],[x+1,-11,z+13],'dark')
            B('shell',[x,-5,z-9],[x+1,-4,z-6],'silver')
    for x in (-20,19):
        B('shell',[x,-4,-80],[x+1,-2,80],'roof_dark')
        B('shell',[x,-6,-79],[x+1,-5,79],'steel')
        for z in range(-75,76,30):
            B('shell',[x,-7,z],[x+1,-3,z+2],'frame')
    for z in (-93,93):
        B('shell', [-17,-9,z-17], [17,-2,z+17], 'dark')
    B('shell', [-12,-8,-42], [12,-2,42], 'roof_dark')
    for z in range(-36,37,6):
        B('shell', [-13,-7,z], [-12,-3,z+2], 'steel')
        B('shell', [12,-7,z], [13,-3,z+2], 'steel')
    if pantograph:
        first_pantograph_part=len(m.elements)
        for x in [-8,8]:
            B('shell',[x,44,-25],[x+2,48,-5],'steel')
            for z in [-23,-7]:B('shell',[x,48,z],[x+2,51,z+2],'dark')
            B('shell',[x,50,-16],[x+2,52,-14],'frame')
            for sign in [-1,1]:
                B('shell',[x,58,-16+sign*10],[x+1,60,-14+sign*10],'frame')
                for y,angle in [(55,sign*52),(63,-sign*52)]:
                    mid=[x+.5,y,-15+sign*5]
                    B('shell',[x,y-6,-15.5+sign*5],[x+1,y+6,-14.5+sign*5],'dark')
                    m.elements[-1].update(origin=mid,rotation=[angle,0,0])
        for y in (49,66):
            B('shell',[-9,y,-16],[10,y+1,-15],'steel')
        for x in (-8,8):
            for z in (-23,-7):
                B('shell',[x-1,49,z-1],[x+3,50,z+3],'liner')
            B('shell',[x,66,-18],[x+1,67,-12],'frame')
        for z in [-17,-14]:B('shell',[-16,67,z],[16,68,z+1],'dark')

        # Mc has its collector at the rear, M at the leading end.
        offset = (110 if cab_end else -110) + 15
        for element in m.elements[first_pantograph_part:]:
            for point in ('from','to','origin'):
                element[point][2]+=offset
        if VE:
            # Two diamond collectors on the Mc, both clear of the cooler bank.
            for source in m.elements[first_pantograph_part:]:
                clone = copy.deepcopy(source)
                clone['uuid'] = uid(m.name+'/frontCollector/'+source['uuid'])
                for point in ('from','to','origin'):
                    clone[point][2] -= 220
                m.elements.append(clone)
                m.groups[clone['name']].append(clone['uuid'])
            for x in (-5,4):
                B('shell',[x,44,-137],[x+1,45,-85],'steel')
            B('shell',[-6,44,-141],[6,47,-133],'frame')
        B('shell',[-6,44,136],[6,47,145],'frame')
        for x in (-5,4):
            B('shell',[x,44,86],[x+1,45,143],'steel')
            B('shell',[x,47,137],[x+1,48,144],'rubber')

    for left, right in openings:
        assert (right-1)//BLOCK_UNITS - left//BLOCK_UNITS == 1
    if cab_end:
        assert centers[-1] + DOOR_HALF_WIDTH <= 136 - cab_shift
    bounds = [start] + [v for pair in openings for v in pair] + [stop]
    solid = [(bounds[i],bounds[i+1]) for i in range(0,len(bounds)-1,2)]
    for side in (-1,1):
        def sidebox(group, inner, outer, y0, y1, z0, z1, mat, faces=None):
            # Stop the outer skin at the tangent point of the end radius.
            if group=='shell' and outer==22 and inner>=20:
                if cab_end!=-1 and z0==start:
                    z0+=1
                if cab_end!=1 and z1==stop:
                    z1-=1
            x0,x1 = sorted((side*inner,side*outer))
            B(group,[x0,y0,z0],[x1,y1,z1],mat,faces)
        if ve52:
            # Only the door nearest this cab is all white, including its lintel.
            for left,right in zip([start]+[r for _,r in openings],[l for l,_ in openings]+[stop]):
                sidebox('shell',20,22,34,38,left,right,'maroon')
            for index,(left,right) in enumerate(openings):
                sidebox('shell',20,22,32,38,left,right,'cream' if index == white_door else 'maroon')
        else:
            sidebox('shell',20,22,34,38,start,stop,'cream')
        if not ve52: sidebox('shell',20,22,32,34,start,stop,'maroon')
        sidebox('shell',20,22,-2,0,start,stop,'maroon' if ve52 else 'cream')
        for a,b in solid:
            cab_bay = cab_end and (a==start and cab_end==-1 or b==stop and cab_end==1)
            if ve52:
                sidebox('shell',21,22,0,2,a,b,'maroon')
                sidebox('shell',21,22,2,10,a,b,'maroon' if cab_bay else 'cream')
                sidebox('shell',20,22,32,34,a,b,'maroon')
            else:
                sidebox('shell',21,22,0,10,a,b,'cream')
            if tobu:
                sidebox('shell',21,22,10,13,a,b,'royal')
                sidebox('shell',21,22,13,14,a,b,'refresh')
                sidebox('shell',21,22,14,16,a,b,'jasmine')
            else:
                sidebox('shell',21,22,10,16,a,b,'maroon')
            if cab_end and (a==start and cab_end==-1 or b==stop and cab_end==1):
                def driver(mat,l,r,y,Y,x=22):
                    # Cut the window out of each overlapping cab-door panel.
                    if mat in ('cream','frame') and l<=149 and r>=156 and y<=16 and Y>=31:
                        driver(mat,l,149,y,Y,x)
                        driver(mat,156,r,y,Y,x)
                        driver(mat,149,156,y,16,x)
                        driver(mat,149,156,31,Y,x)
                        return
                    if ve52 and mat=='cream': mat='maroon'
                    sidebox('glass' if mat=='wind' else 'shell',x,x+1,y,Y,*sorted([(l-cab_shift)*cab_end,(r-cab_shift)*cab_end]),mat)
                edge = min(abs(a),abs(b)) + cab_shift
                driver('maroon',edge,142,16,32,21)
                driver('liner',edge,137,0,37,18)
                driver('cream',142,163,10,34,21)
                driver('cream',142,163,0,34,21.06)
                driver('frame',146,158,1,33,22.1)
                driver('cream',147,157,2,32,22.2)
                if tobu:
                    driver('royal',142,163,10,13,22.32)
                    driver('refresh',142,163,13,14,22.32)
                driver('wind',149,156,16,31,21.55)
                # Recessed inside door lining, leaving the entire glass aperture open.
                for l,r,y0,y1 in [(137,149,16,32),(156,163,16,32),(149,156,31,32),
                                   (137,163,0,16),(137,163,32,37)]:
                    sidebox('inside',18,19,y0,y1,*sorted([(l-cab_shift)*cab_end,(r-cab_shift)*cab_end]),'liner')
                for l in (147,157):
                    sidebox('inside',17.9,18.9,15,32,*sorted([(l-cab_shift)*cab_end,(l+1-cab_shift)*cab_end]),'steel')
                driver('steel',146,149,14,15,22.4)
                driver('maroon',160,163,10,38,21.2)
                driver('accessible',edge,edge+2,24,27,21.15)

                continue
            if toilet and side==1 and a==start:
                # Opaque toilet bay. Neither the side nor the end contains hidden panes.
                sidebox('shell',21,22,16,32,a,b,'maroon')
                sidebox('inside',18,19,0,37,a,b,'liner')
                sidebox('inside',8,19,0,37,b-2,b,'liner')
                sidebox('inside',8,9,0,37,a,b-2,'liner')
                mid=(a+b)//2
                sidebox('inside',7.85,8.85,0,33,mid-10,mid+10,'frame')
                sidebox('inside',7.7,8.7,1,32,mid-9,mid+9,'brushed')
                sidebox('inside',7.5,8.5,21,27,mid-4,mid+4,'wc')
                sidebox('inside',7.3,8.3,12,17,mid+6,mid+7,'steel')
                sidebox('inside',7.5,8.5,3,8,mid-6,mid+6,'vent')
                sidebox('inside',7.5,8.5,29,30,mid-2,mid+2,'indicator')
                continue
            n=1 if a==start or b==stop else 2
            for j in range(n):
                l=a+(b-a)*j//n; r=a+(b-a)*(j+1)//n
                if n==1:
                    margin=(r-l-END_WINDOW_WIDTH)//2
                    u=min(l+margin,r-DOOR_HALF_WIDTH-END_WINDOW_WIDTH) if a==start else max(l+margin,l+DOOR_HALF_WIDTH)
                    v=u+END_WINDOW_WIDTH
                else:
                    # Reserve a full leaf width behind the opaque side panels.
                    u = r-12 if j==0 else l+1
                    v = u+11
                sidebox('shell',21,22,16,32,l,u,'maroon')
                sidebox('shell',21,22,16,32,v,r,'maroon')
                sidebox('shell',21,22,30,32,u,v,'maroon')
                sidebox('glass',21,22,16,30,u,v,'glass')
                for edge in (u,v-1):
                    sidebox('inside',18,19,16,30,edge,edge+1,'frame')
                for y in (16,29):
                    sidebox('inside',18,19,y,y+1,u+1,v-1,'steel')
                sidebox('inside',17,18,15,16,u,v,'silver')
                for l0,r0 in [(l,u),(v,r)]:
                    sidebox('inside',18,19,16,30,l0,r0,'liner')
                sidebox('inside',18,19,15,16,u,v,'steel')
            def fit(x,X,y,Y,z,Z,mat):
                sidebox('inside',x,X,y,Y,z,Z,mat)
            fit(18,19,0,15,a,b,'liner')
            fit(18,19,30,37,a,b,'liner')
            mid=(a+b)//2
            if n==1:
                # Fixed priority benches at the non-driving ends.
                fit(12,19,1,5,a+2,b-2,'frame')
                fit(11,19,5,7,a+2,b-2,end_seat if side==1 or not updated else upholstery)
                fit(17,19,7,16,a+2,b-2,end_seat if side==1 or not updated else upholstery)
            else:
                # Fixed longitudinal benches with seams, a kick panel and divider rails.
                fit(12,18,1,5,a+2,b-2,'frame')
                fit(10,18,4,5,a+2,b-2,'seat_edge')
                for j in range(a+2,b-2,6):
                    limit=min(j+6,b-2)
                    fit(10,18,5,7,j,limit,upholstery)
                    fit(16,18,7,14,j,limit,upholstery)
                for rail in (mid-8,mid+8):
                    fit(10,11,7,30,rail,rail+1,'steel')
                    fit(11,16,10,11,rail,rail+1,'silver')
            for z in [a+1,b-2]:
                fit(9,10,0,33,z,z+1,'steel')
                if updated:
                    fit(11,18,3,9,z,z+1,'door_skin')
                    sidebox('glass',11,17,9,19,z,z+1,'frost')
                    fit(17,18,9,19,z,z+1,'silver')
                else:
                    fit(11,18,3,14,z,z+1,'liner')
                fit(10,11,1,14,z,z+1,'frame')
                fit(11,18,1,3,z,z+1,'steel')
                fit(10,11,15,20,z,z+1,'silver')
                fit(11,17,19,20,z,z+1,'silver')
                fit(17,18,15,20,z,z+1,'silver')
                fit(10,19,14,15,z,z+1,'steel')
                fit(9,19,30,31,z,z+1,'steel')
                fit(9,10,33,36,z,z+1,'steel')
            for x in (11,13,15,17):fit(x,x+1,30,31,a,b,'rack')
            fit(10,11,30,31,a,b,'silver')
            fit(8,9,32,33,a,b,'steel')
            for brace in range(a+6,b-4,9):
                fit(11,18,29,30,brace,brace+1,'frame')
            for z in range(a+5,b-3,8):
                fit(8,9,29,32,z,z+1,'padding')
                if updated:
                    for offset in (-1,1):
                        fit(8,9,26,29,z+offset,z+offset+1,'white')
                        m.elements[-1]['inflate']=-.18
                    for y in (25.5,28.5):
                        fit(8,9,y,y+1,z-1,z+2,'white')
                        m.elements[-1]['inflate']=-.18
                    continue
                for sign in [-1,1]:
                    fit(8,9,26,30,z+sign,z+sign+1,'handle')
                    m.elements[-1].update(origin=[side*8.5,28,z+sign+.5],rotation=[-sign*30,0,0],inflate=-.19)
                fit(8,9,26,27,z-2,z+3,'handle')
                m.elements[-1]['inflate']=-.16

        for i,(start_z,end_z) in enumerate(openings):
            z=centers[i]
            door_id=f'{"r" if side==1 else "l"}{i}'
            sidebox('shell',19,22,0,1,start_z,end_z,'steel')
            sidebox('inside',16,19,0,1,start_z,end_z,'threshold')
            sidebox('inside',18,20,32,37,start_z,end_z,'liner')
            if VE and updated:
                # Exterior door request buttons and camera pods (visual only).
                for pos in (start_z-2,end_z+1):
                    sidebox('shell',21.3,22.3,14,17,pos,pos+1,'dark')
                    sidebox('shell',21.48,22.48,15,16,pos,pos+1,'threshold')
                if i in (0,3):
                    pos=start_z if i==0 else end_z-3
                    sidebox('shell',22,23,35,37,pos,pos+3,'cream')
                    sidebox('shell',22.1,23.1,35,36,pos+1,pos+2,'black')
            # Count both sides from the same end, staggering the LED panels.
            if suffix!='_plain' and i % 2 == (0 if side == 1 else 1):
                screen_z = z
                bottom = 32.25
                if updated or suffix == '_lcd':
                    # VG22: right-hand display only. Wide sign: 460 + ~582 mm.
                    ad_w, info_w, height = (7,9,4) if updated else (6,6,4)
                    half = (ad_w+info_w)/2
                    screen_half = info_w/2
                    screen_z = z + side*ad_w/2
                    bottom, top = 34.5-height/2, 34.5+height/2
                    sidebox('inside',17.25,18.25,32,37,z-12,z+12,'liner')
                    first_panel = len(m.elements)
                    pivot_y = bottom
                    sidebox('inside',17,18.85,bottom-.24,top+.24,z-half-.43,z+half+.43,'frame')
                    sidebox('inside',16.87,17.87,bottom-.22,top+.22,z-half-.27,z+half+.27,'black')
                    def panel(a,b,paint,uv=None):
                        l,r=sorted((z+side*a,z+side*b))
                        sidebox('inside',16.75,17.75,bottom,top,l,r,paint)
                        if uv:
                            elem=m.elements[-1]
                            elem['box_uv']=False
                            elem['faces']['west' if side==1 else 'east']={'uv':uv,'texture':0}
                    split = ad_w-half
                    if updated:
                        panel(-half,split,'ad',[8,936,150,1016])
                    else:
                        panel(-half,split,'liner')
                    panel(split,half,'lcd_bg',[160,936,338 if updated else 302,1016])
                    for cube in m.elements[first_panel:]:
                        cube.update(origin=[side*16.625,pivot_y,z],rotation=[0,0,side*LCD_TILT])
                    # MTR rounds display dimensions to integers. Give the
                    # header one full unit and the station name the other three.
                    def lcd_plane(name, center, width, lo, hi):
                        x = side*16.625
                        B(name,[x-width/2,lo,center],[x+width/2,hi,center+1],'black')
                        plane = m.elements[-1]
                        plane['to'][2] = center
                        plane.update(origin=[x,pivot_y,center], visibility=False,
                                     rotation=[0,90*side,side*LCD_TILT])
                    lcd_plane('k1620_header',screen_z,info_w,top-1,top)
                    if updated:
                        lcd_plane('k1620_ad',z-side*info_w/2,ad_w,bottom,top)
                    top -= 1
                    screen_name = 'next_station_lcd'
                else:
                    screen_half = 9
                    sidebox('inside',17,18.5,32,37,z-10,z+10,'frame')
                    sidebox('inside',16.75,17.75,32.25,34.75,z-9,z+9,'black')
                    sidebox('inside',16.75,17.75,35,37,z-9,z+9,'ad' if side==1 else 'ad2')
                    screen_name, top = 'next_station_led', 34.75
                screen_x = side * 16.625
                B(screen_name,[screen_x-screen_half,bottom,screen_z],
                  [screen_x+screen_half,top,screen_z+1],'black')
                m.elements[-1].update(origin=[screen_x,bottom,screen_z], rotation=[0,90*side,0], visibility=False)
                m.elements[-1]['to'][2] = screen_z
                if screen_name == 'next_station_lcd':
                    # Apply the same world Z rotation after the local display yaw.
                    m.elements[-1].update(origin=[screen_x,pivot_y,screen_z],
                                          rotation=[0,90*side,side*LCD_TILT])
            else:
                sidebox('inside',17.9,18.9,33,36,z-8,z+8,'ad')
            # MTR treats each marker group as one box. Match the stock floor-level markers.
            sidebox('door_sill_'+door_id,19,22,0,0,start_z,end_z,'floor')
            sidebox('doorway_'+door_id,22,26,0,0,start_z,end_z,'dark')
            for half in [-1,1]:
                group=('door_plus' if half==1 else 'door_minus')+'_'+door_id
                a,b=(z,end_z) if half==1 else (start_z,z)
                # The sliding pocket spans X=19..21 in local wall coordinates.
                def leaf(mat,y,Y,l=a,r=b,x=19):
                    depth = x + .86
                    if ve52 and i == white_door and mat=='maroon': mat='cream'
                    sidebox(group,depth,depth+1,y,Y,l,r,mat)
                # Split the inner lining at the meeting stile and lower the glazing.
                leaf('door_skin',1,15,a,b,18.65)
                leaf('door_skin',30,32,a,b,18.65)
                leaf('cream',1,10)
                if tobu:
                    leaf('royal',10,13)
                    leaf('refresh',13,14)
                    leaf('jasmine',14,15)
                else:
                    leaf('maroon',10,15)
                leaf('maroon',30,32)
                for edge in (a,b-1):
                    leaf('door_skin',15,30,edge,edge+1,18.65)
                    leaf('maroon',15,30,edge,edge+1)
                sidebox(group+'_glass',19.86,20.86,15,30,a+1,b-1,'glass')
                # Window reveal with stepped corners and a stainless sill.
                for edge in (a+.7,b-1.7):
                    leaf('door_trim',15,30,edge,edge+1,18.53)
                for y in (14.5,29.5):
                    leaf('silver',y,y+1,a+1,b-1,18.47)
                for edge in (a+1.4,b-2.4):
                    for y in (15,29):
                        leaf('door_trim',y,y+1,edge,edge+1,18.42)
                leaf('steel',1,2,a,b,18.44)
                # Offsets measured from the centre seam, mirrored for each leaf.
                def detail(material, y, top, offset, width, depth):
                    start = z+offset if half==1 else z-offset-width
                    leaf(material,y,top,start,start+width,depth)
                detail('door_edge',2,32,11,1,18.28)
                detail('frame',11,13,1.2,1,18.35)
                detail('silver',11,12,1.2,1,18.26)
                if half==1:
                    leaf('rubber',1,32,z,z+1,18.18)
                    leaf('gasket',1,32,a,a+1,19.05)
                detail('white',22,25,4,4,18.75)
                detail('decal',23,25,4,3,18.65)
                detail('blue',23,25,6,2,18.55)
                leaf('dark',3,5,a+4,a+5,19.1)
        # On either platform-facing side the blind sits over the left pane of the first pair.
        blind_z = side * ((centers[0] + centers[1]) // 2 - 6)
        m.board('east' if side>0 else 'west',22.48,34.5,12,height=3,offset_z=blind_z)
        if tobu:
            sidebox('shell',21.14,22.14,4,8,61,73,'tobu')
        plate={'cab_a':'number','cab_b':'side_no','motor':'motor_no','trailer':'trailer_no'}
        sidebox('shell',21.1,22.1,5,7,-5,5,plate[name.replace('link_','cab_')]+plate_suffix)

    B('floor_area',[-19,0,3-HALF],[19,0,HALF-3],'floor')
    for end in (-1,1):
        def endbox(group,x0,x1,y0,y1,z0,z1,mat,faces=None):
            a,b=sorted((end*(z0-shift(end)),end*(z1-shift(end))))
            B(group,[x0,y0,a],[x1,y1,b],mat,faces)
        # Only the driving end is wrapped. Preserve the maroon gangway end.
        wrap = tobu and end == cab_end
        # Sloped red crown over the end windows and destination display.
        crown_depth = 166 if end == cab_end else 165
        endbox('shell',-11,11,40,44,163,crown_depth,'maroon')
        endbox('shell',-15,15,40,42,163,crown_depth-.05,'maroon')
        for sign in (-1,1):
            for x,y,width,angle in [(13,42.5,6,12),(17.3,40.8,5,32),(19.8,38.7,3,58)]:
                endbox('shell',sign*x-width/2,sign*x+width/2,y-1,y+1,163,crown_depth+.08,'maroon')
                m.elements[-1].update(origin=[sign*x,y,end*(163-shift(end))],rotation=[0,0,-sign*angle])
        if end == cab_end:
            def E(group,x0,x1,y0,y1,z0,z1,mat):
                # Keep a 14-unit clear aisle through the two inactive cabs.
                if coupled and group in ('headlamp','taillamp'): return
                if coupled and y1>0 and y0<32 and x0<7 and x1>-7:
                    if x0 < -7: endbox(group,x0,-7,y0,y1,z0,z1,mat)
                    if x1 > 7: endbox(group,7,x1,y0,y1,z0,z1,mat)
                    if y0 < 0: endbox(group,max(-7,x0),min(7,x1),y0,0,z0,z1,mat)
                    if y1 > 32: endbox(group,max(-7,x0),min(7,x1),32,y1,z0,z1,mat)
                    return
                endbox(group,x0,x1,y0,y1,z0,z1,'black' if coupled and mat=='sign' else mat)
            if coupled:
                for x in [-9,7]:
                    endbox('shell',x,x+2,0,33,165,171,'rubber')
                endbox('shell',-9,9,32,34,165,171,'rubber')
                endbox('shell',-7,7,-1,0,163,171,'steel')
                endbox('shell',-2,2,-7,-5,170,173+CONNECTED_END_INSET,'frame')
                endbox('shell',-3,3,-8,-4,173+CONNECTED_END_INSET,174+CONNECTED_END_INSET,'dark')
                for x in [-5,4]:endbox('shell',x,x+1,-9,-8,165,174+CONNECTED_END_INSET,'rubber')
            def front(mat,x,X,y,Y,z=165,group='shell'):
                E(group,x,X,y,Y,z,z+1,mat)
            E('shell',-19,19,-2,10,163,165,'maroon' if ve52 else 'cream')
            E('shell',-19,19,10,16,163,165,'maroon')
            E('shell',-19,19,32,39,163,165,'maroon')
            for w,h in [(19,39),(18,40),(16,41),(13,42)]:
                E('shell',-w,w,h,h+1,163,166,'maroon')
            for side in [-1,1]:
                def F(mat,a,b,y,Y,z=165,group='shell'):
                    if ve52 and mat in ('cream','maroon','frame') and y>=16: mat='black'
                    front(mat,*sorted([side*a,side*b]),y,Y,z,group)
                # Wrap the front pillars around a three-unit corner radius.
                for low,high,paint in [(-2,10,'maroon' if ve52 else 'cream'),(10,38,'maroon')]:
                    for angle in (15,45,75):
                        left,right=sorted((side*20,side*22))
                        E('shell',left,right,low,high,162,164,paint)
                        m.elements[-1].update(origin=[side*19,0,end*(163-cab_shift)],
                                              rotation=[0,-side*end*angle,0])
                F('maroon',18,19,16,39,164.1)
                for corner_x in (9,17):
                    for corner_y in (17,30):
                        F('rubber',corner_x,corner_x+1,corner_y,corner_y+1,165.18)
                        m.elements[-1].update(origin=[side*(corner_x+.5),corner_y+.5,end*(165.68-cab_shift)],
                                              rotation=[0,0,45])
                F('maroon',7,8,16,35,164)
                if ve52: F('black',7,19,13,16,165.02)
                F('cream',8,19,32,38,165.03)
                F('cream',8,18,38,39,165.03)
                F('cream',8,14,39,40,165.03)
                F('cabglass',8,19,16,32,164,'glass')
                F('black',8,19,31,32)
                F('rubber',8,19,16,17,165.1)
                F('rubber',18,19,17,31,165.1)
                # Wiper spindle, parked arm and blade.
                F('steel',10,12,15,17,166.15)
                F('dark',11,12,17,20,165.35)
                F('dark',12,13,20,23,165.35)
                F('black',13,14,19,29,165.35)
                F('frame',13,19,32,38,165.1)
                F('steel',10,19,3,8,165.05)
                F('rubber',9,10,-10,-2,163)
                F('steel',10,18,-12,-11,166)
                F('dark',17,18,-11,-7,164)
                if updated:
                    F('tail_off',13,19,33,37,166)
                    F('tail_on',13,19,33,37,166.12,'taillamp')
                    for lamp_x in (11,15):
                        F('lamp_off',lamp_x,lamp_x+4,4,8,165.25)
                        F('lamp_on',lamp_x,lamp_x+4,4,8,165.4,'headlamp')
                else:
                    F('lamp_off',14,18,33,37,166)
                    F('lamp_on',14,18,33,37,166.12,'headlamp')
                    F('tail_off',11,19,4,7,165.25)
                    F('tail_on',11,19,4,7,165.4,'taillamp')
                F('rubber',6,7,1,34,165)
                F('steel',5,6,2,9,166)
                F('dark',5,19,-13,-9,164)
                F('frame',6,18,-13,-10,165)
                F('rubber',10,11,-10,-2,162)

            front(('number' if end<0 else 'side_no')+plate_suffix,8.1,13.1,32.4,34.4,166.1)

            if coupled:front('black',-6,6,35,39,166)
            else:m.board('north' if end<0 else 'south',167.4-shift(end),35,12)
            if not coupled:front('rubber',-7,7,33,34)
            front('rubber',-7,7,0,1)
            front('maroon' if ve52 else 'cream',-6,6,1,10)
            front('maroon',-6,6,10,17)
            front('maroon',-6,6,31,33)
            for x in [-6,4]:front('maroon',x,x+2,17,31)
            front('wind',-4,4,17,31,165,'glass')
            if ve52:
                if not coupled:
                    for level in (-12,-9):
                        E('shell',-4,4,level,level+2,165,169,'steel')
                        front('dark',-3,3,level,level+1,169)
            else:
                front('steel',-5,5,1,5,166)
                front('roof_dark',-4,4,5,7,166)
            if tobu:
                for l,r in [(-19,-7),(-6,6),(7,19)]:
                    front('royal',l,r,10,13,165.45)
                    front('refresh',l,r,13,14,165.45)
            front('silver',-6,-5,14,17,166)
            E('shell',-4,4,-9,-2,156,166,'black')
            E('shell',-3,3,-8,-4,166,169,'frame')
            front('black',-2,2,-7,-5,169)
            E('shell',-6,6,-13,-11,161,165,'frame')
            E('shell',-2,2,44,48,149,151,'dark')
            E('shell',-2,2,48,49,144,151,'steel')
            # Cab-local coordinates mirror the complete desk in the other driving end.
            def cab(x,X,y,Y,z,Z,mat,group='inside'):
                l,r=sorted((-end*x,-end*X))
                E(group,l,r,y,Y,z,Z,mat)
            for sidecab in (-1,1):
                def half(x,X,y,Y,z,Z,mat,group='inside'):
                    cab(*sorted((sidecab*x,sidecab*X)),y,Y,z,Z,mat,group)
                # Glazed partition between saloon and driving cab.
                half(7,19,0,14,136,137,'liner')
                half(7,19,30,37,136,137,'liner')
                half(7,8,14,30,136,137,'frame')
                half(18,19,14,30,136,137,'frame')
                half(8,19,14,15,136,137,'frame')
                half(8,19,29,30,136,137,'frame')
                half(8,18,15,29,136,137,'cabpane','glass')
                half(7,19,13,14,136,137.75,'steel')
                half(8,19,30,32,162,163,'visor')
                half(8,19,15,16,162,164,'rubber')
                half(9,19,33,36,159,163,'desk')
                half(10,18,34,35,158.8,159.8,'black')
                for k in (11,13,15,17):half(k,k+1,34,35,158.6,159.6,'indicator' if k==13 else 'steel')
                half(9,18,36,37,141,150,'lampstrip','light')
            if coupled:
                # The 14-unit partition door swings 90 degrees toward the driver's seat.
                # cab() mirrors the hinge with the desk. No panel on the opposite side.
                cab(-7,7,32,37,136,137,'brushed')
                cab(-8,-7,0,2,137,151,'steel')
                cab(-8,-7,2,14,137,151,'brushed')
                cab(-8,-7,30,32,137,151,'brushed')
                for z in (137,149):
                    cab(-8,-7,14,30,z,z+2,'brushed')
                cab(-8,-7,14,30,139,149,'cabpane','glass')
                cab(-9,-8,11,12,148,150,'dark')
                cab(-8.15,-7.15,5,9,141,147,'vent')
                for y in (3,24):
                    cab(-9,-8,y,y+3,137,138,'steel')
            else:
                cab(-7,7,0,2,136,137,'steel')
                cab(-7,7,2,14,136,137,'brushed')
                cab(-7,7,30,37,136,137,'brushed')
                for x in (-7,5):cab(x,x+2,14,30,136,137,'brushed')
                cab(-5,5,14,30,136,137,'cabpane','glass')
                cab(4,6,11,12,135,136,'dark')
                cab(-3,3,5,9,135.9,136.9,'vent')
            # Seat pedestal, adjustable back, headrest and arm supports.
            cab(-16,-10,0,1,138,146,'frame')
            cab(-14,-12,1,6,141,143,'steel')
            cab(-17,-9,6,8,139,146,'chair')
            cab(-17,-9,8,16,138,140,'chair')
            cab(-16,-10,16,19,138,140,'padding')
            for x in (-17,-10):cab(x,x+1,10,11,140,145,'dark')
            # Knee recess, treadle, gauge cluster and controller handles.
            cab(-19,-9,0,12,159,163,'desk')
            cab(-18,-10,0,1,151,159,'rubber')
            cab(-16,-12,1,2,154,157,'steel')
            cab(-19,-9,11,13,150,163,'desk')
            cab(-19,-9,13,18,158,162,'frame')
            for x in (-19,-14):cab(x,x+5,13,18,157.7,158.7,'gauge')
            for x in (-18,-11):
                cab(x-1,x+2,13,14,151,155,'black')
                cab(x,x+1,14,16,152,153,'steel')
                cab(x-1,x+2,16,17,152,153,'rubber')
            for i,mat in enumerate(['indicator','amber','tail','white']):
                cab(-16+i,-15+i,13,14,155,156,mat)
            cab(9,19,0,11,155,163,'desk')
            cab(9,19,11,12,153,163,'steel')
            cab(10,18,12,17,159,161,'monitor')
            cab(10,18,5,9,154.8,155.8,'vent')
            cab(10,18,2,3,154.8,155.8,'black')
            cab(11,17,12,13,154,157,'dark')
            for x in (11,13,15):cab(x,x+1,13,14,155,156,'white')

        else:
            # 14-unit gangway with two inset end windows and a red surround.
            for side in (-1,1):
                def jamb(x,X,y,Y,z,Z,mat,group='shell'):
                    l,r=sorted((side*x,side*X))
                    endbox(group,l,r,y,Y,z,Z,mat)
                jamb(7,19,-2,16,163,165,'maroon')
                jamb(7,19,30,39,163,165,'maroon')
                jamb(7,18,39,41,163,165,'maroon')
                # Rounded full-height wine-red return, centred at the end of the side skin.
                for angle in (15,45,75):
                    jamb(20,22,-2,38,161,163,'maroon')
                    m.elements[-1].update(origin=[side*19,38,end*(162-shift(end))],
                                          rotation=[0,-side*end*angle,0])
                jamb(18,20,37,40,162,165,'maroon')
                jamb(7,20,0,16,162.8,163.8,'liner','inside')
                jamb(7,20,30,37,162.8,163.8,'liner','inside')
                if toilet and end==-1 and side==1:
                    jamb(7,19,16,30,163,165,'maroon')
                    jamb(7,20,16,30,162.8,163.8,'liner','inside')
                else:
                    jamb(7,10,16,30,163,165,'maroon')
                    for l,r in [(10,11),(18,19)]:jamb(l,r,16,30,163,165,'rubber')
                    for y in (16,29):jamb(11,18,y,y+1,163,165,'rubber')
                    jamb(11,18,17,29,163.5,164.5,'cabpane','glass')
                    jamb(10,19,15,16,165,166,'steel')
                jamb(7,9,0,33,165,166,'rubber')
                jamb(7,8,0,32,162,163,'steel','inside')
            endbox('shell',-7,7,32,39,163,165,'maroon')
            endbox('shell',-7,7,39,41,163,165,'maroon')
            endbox('shell',-9,9,33,34,165,166,'rubber')
            endbox('shell',-7,7,-1,0,163,166,'steel')
            endbox('shell',-4,4,-6,-1,161,164,'frame')
            endbox('shell',-3,3,-8,-4,163,165,'frame')
            endbox('shell',-2,2,-7,-5,165,165+CONNECTED_END_INSET,'steel')
            endbox('shell',-3,3,-8,-4,165+CONNECTED_END_INSET,166+CONNECTED_END_INSET,'dark')
    m.write()

for suffix, _, _ in variants:
    body('cab_a',-1,True,suffix)
    body('cab_b',1,False,suffix)
    if VE:
        body('link_a',-1,True,suffix)
        body('link_b',1,False,suffix)
    else:
        body('motor',0,True,suffix)
        body('trailer',0,False,suffix)

bogie = Model('bogie')
for x in (-13,13):
    bogie.box('bogie',[x-2,-10,-28],[x+2,-3,28],'dark')
    for z in (-17,17):
        # Stepped wheel profile and an outboard axle box.
        for low,high,radius in [(-16,-15,3),(-15,-13,5),(-13,-5,7),(-5,-3,5),(-3,-2,3)]:
            bogie.box('bogie',[x-2,low,z-radius],[x+2,high,z+radius],'wheel')
        sign=1 if x>0 else -1
        def outboard(inner,outer,low,high,left,right,material):
            lo,hi=sorted((inner*sign,outer*sign))
            bogie.box('bogie',[lo,low,left],[hi,high,right],material)
        outboard(17,19,-11,-7,z-2,z+2,'frame')
        outboard(19,20,-10,-8,z-1,z+1,'steel')
        spring=z-(7 if z>0 else -7)
        outboard(15,18,-10,-3,spring-2,spring+2,'rubber')
        for y in (-9,-7,-5):
            outboard(18,19,y,y+1,spring-2,spring+2,'steel')
        bogie.box('bogie',[x-4,-12,z-3],[x+4,-6,z+3],'steel')
    outboard(15,18,-9,-4,-7,7,'frame')
    outboard(18,19,-8,-6,-6,6,'roof_dark')
    outboard(15,18,-4,-2,-6,6,'rubber')
bogie.box('bogie',[-13,-8,-22],[13,-3,22],'roof_dark')
bogie.write()

origin = {'positionDefinitions':[{'name':'origin','positions':[{}]}]}
# Static Blockbench labels occupy a separate area of the same 1024px atlas.
assert cursor[1]+cursor[2]<818, cursor
for x,w,bg,fg,jp,en in [(8,480,'white','#101820','回 送','NOT IN SERVICE'),(504,480,'#101820','white','回 送','NOT IN SERVICE')]:
    draw.rectangle((x*S,820*S,(x+w)*S-1,932*S-1),fill=bg)
    for text,size,y in [(jp,63,860),(en,20,914)]:
        draw.text(((x+w/2)*S,y*S),text,fill=fg,font=ImageFont.truetype(str(font_path),size*S),anchor='mm')
# LCD face UVs below the destination boards. Leave the live station field clear.
def lcd_art():
    im=Image.new('RGBA',(330,80),'#fafbfc')
    pen=ImageDraw.Draw(im)
    def txt(x,y,t,n,c):
        pen.text((x,y),t,font=ImageFont.truetype(str(font_path),n),fill=c,anchor='mm')
    pen.rectangle((0,0,141,79),fill='#07548b')
    pen.ellipse((10,9,45,44),fill='#ffce65')
    for x,y,c in [(0,31,'#58a9b1'),(24,44,'#167579'),(72,50,'#0b475b')]:
        pen.polygon([(0,80),(x,y),(142,72),(142,80)],fill=c)
    txt(94,27,'伊 勢',22,'white')
    txt(94,48,'ISE  SHIMA',9,'white')
    pen.rectangle((152,0,329,16),fill='#162e48')
    pen.rectangle((152,0,202,16),fill='#0063ad')
    txt(177,7,'つぎは',11,'white')
    txt(227,7,'NEXT',10,'white')
    pen.rectangle((152,72,329,79),fill='#e5e9ed')
    pen.rectangle((152,74,329,76),fill='#1365ae')
    for x in range(164,330,31):
        pen.ellipse((x-3,72,x+3,78),fill='white',outline='#174572')
    atlas.paste(im.resize((330*S,80*S),Image.Resampling.NEAREST),(8*S,936*S))
lcd_art()
from lcd_cards import generate
if not VE: generate(TEX / "lcd", font_path)
atlas.resize((UV_SIZE,UV_SIZE),Image.Resampling.BOX).save(TEX/"body.png")
# Keep each embedded texture identical to the final external atlas.
for path in MODELS.glob('*.bbmodel'):
    if path.name.startswith('.'): continue
    data=json.loads(path.read_text())
    data['textures'][0]['source']='data:image/png;base64,'+base64.b64encode((TEX/'body.png').read_bytes()).decode()
    save(path,data)
save(PROPS/'origin.json', origin)
def part(names, stage='EXTERIOR', kind='NORMAL', **extra):
    return dict(names=names, positionDefinitions=['origin'], condition='NORMAL', renderStage=stage, type=kind, **extra)
parts = [part(['shell']), part(['inside'],'INTERIOR'), part(['glass'],'INTERIOR_TRANSLUCENT'),
         part(['light'],'ALWAYS_ON_LIGHT'), part(['floor_area'],kind='FLOOR')]
for door_id in DOOR_GROUPS:
    parts.append(part(['door_sill_'+door_id], kind='FLOOR'))
    parts.append(part(['doorway_'+door_id], kind='DOORWAY'))
for side, multiplier in [('plus',DOOR_HALF_WIDTH),('minus',-DOOR_HALF_WIDTH)]:
    for suffix, stage in [('', 'EXTERIOR'),('_glass','INTERIOR_TRANSLUCENT')]:
        for wall in ['_r','_l']:
            for i in range(4):parts.append(part(['door_'+side+wall+str(i)+suffix],stage,doorZMultiplier=multiplier,doorAnimationType='STANDARD'))
# MTR stretches the connection surfaces between independently rotated cars.
for material,base,rib in [('bellows','#22252a','#474b50'),('lining','#a6a29b','#ccc9bd'),('plate','#777b7e','#aaadae')]:
    im=Image.new('RGB',(64,64),base)
    pen=ImageDraw.Draw(im)
    for x in range(0,64,8):pen.rectangle((x,0,x+2,63),fill=rib)
    im.save(TEX/(material+'.png'))
gangway=dict(gangwayWidth=.875,gangwayHeight=2,gangwayYOffset=1,gangwayZOffset=GANGWAY_ANCHOR_INSET/16)
for layer in ['Inner','Outer']:
    for surface in ['Side','Top','Bottom']:
        material='bellows' if layer=='Outer' else ('plate' if surface=='Bottom' else 'lining')
        gangway['gangway'+layer+surface+'Resource']=NS+':textures/'+material+'.png'
def displays(wall):
    return [part([wall+'_dest'],kind='DISPLAY',displayType='DESTINATION',displayDefaultText='回送',
                 displayXPadding=.24,displayYPadding=.18,displayColorCjk='101820',displayColor='101820',
                 displayCjkSizeRatio=2,displayMaxLineHeight=0,displayOptions=['UPPER_CASE'])]
parts.extend(displays('side'))
for suffix, _, _ in variants:
    variant_parts = [q.copy() for q in parts]
    if suffix!='_plain':
        lcd = suffix in ('_lcd','_vg23','_ve52')
        if lcd:
            for key in (['header','ad'] if suffix in ('_vg23','_ve52') else ['header']):
                variant_parts.append(part(['k1620_'+key],kind='DISPLAY',
                    displayType='ROUTE_COLOR', displayDefaultText='kintetsu1620:'+key,
                    displayXPadding=0, displayYPadding=0))
        ink = '102944' if lcd else 'FF9D24'
        variant_parts.append(part(
            ['next_station_lcd' if lcd else 'next_station_led'], kind='DISPLAY',
            displayType='ROUTE_COLOR' if lcd else 'NEXT_STATION', displayDefaultText='kintetsu1620:stations' if lcd else '回送', displayXPadding=0 if lcd else .45,
            displayYPadding=0 if lcd else .3, displayMaxLineHeight=0, displayCjkSizeRatio=1, displayColorCjk=ink, displayColor=ink,
            displayOptions=[] if lcd else ['SINGLE_LINE','SCROLL_NORMAL']))
    if suffix in ('_vg23','_ve52'):
        for q in variant_parts:
            if q.get('displayType')=='DESTINATION':
                q.update(displayColorCjk='FFFFFF',displayColor='FFFFFF')
    save(PROPS/('body'+suffix+'.json'), {'modelYOffset':1,'parts':variant_parts,**gangway})
    for cab, forward in [('body_a',True),('body_b',False)]:
        cab_parts = variant_parts + displays("front") + [part(['headlamp'],'ALWAYS_ON_LIGHT'), part(['taillamp'],'ALWAYS_ON_LIGHT')]
        if suffix in ('_vg23','_ve52'):
            cab_parts[-3].update(displayColorCjk='FFFFFF',displayColor='FFFFFF')
        cab_parts[-2]['condition'] = 'ON_ROUTE_FORWARDS' if forward else 'ON_ROUTE_BACKWARDS'
        cab_parts[-1]['condition'] = 'ON_ROUTE_BACKWARDS' if forward else 'ON_ROUTE_FORWARDS'
        save(PROPS/(cab+suffix+'.json'), {'modelYOffset':1,'parts':cab_parts,**gangway})
save(PROPS/'bogie.json', {'modelYOffset':1,'parts':[part(['bogie'])]})

def model_ref(model, prop):
    return {'modelResource':f'{NS}:models/{model}.bbmodel',
            'textureResource':NS+':textures/body.png',
            'modelPropertiesResource':f'{NS}:properties/{prop}.json',
            'positionDefinitionsResource':NS+':properties/origin.json'}
manifest=PACK/'assets/mtr/mtr_custom_resources.json'
resources=json.loads(manifest.read_text())
prefix='kintetsu_1252' if VE else 'kintetsu_1620'
vehicles=resources['vehicles']
vehicles[:]=[v for v in vehicles if not v['id'].startswith(prefix+'_')]
cars=[
    ('cab_1','cab_a','モ1625','body_a'),
    ('trailer','trailer','サ1775','body'),
    ('trailer_m','motor','モ1675','body'),
    ('cab_2','cab_b','ク1725','body_b'),
]
presets=resources['train_formations']
presets[:]=[p for p in presets if not p['prefix'].startswith(prefix)]
if VE:
    cars=[('cab_1','cab_a','モ12','body_a'), ('cab_2','cab_b','ク13','body_b'),
          ('link_a','link_a','モ12','body'), ('link_b','link_b','ク13','body')]
for suffix, label, formation in variants:
    prefix=('kintetsu_1252' if VE else 'kintetsu_1620')+suffix
    series='1252' if VE else '1620'
    line=('京都・奈良線 更新仕様' if suffix=='_ve52' else '京都・奈良線 更新前') if VE else '大阪線'
    if suffix=='_ve77': line='奈良線・阪神直通 東武ラッピング'
    for role,model,number,prop in cars:
        number = number+formation[-2:] if VE else number[:-1]+formation[-1]
        vehicles.append({
            'id':prefix+'_'+role, 'name':f'近鉄{series}系 {formation} {label} {number} ロング'+(' 併結' if role.startswith('link') else ''),
            'color':colors['royal' if suffix=='_ve77' else 've_paint' if suffix=='_ve52' else 'maroon'][1:],'transportMode':'TRAIN','length':20,'width':2.75,
            'bogie1Position':-6.9,'bogie2Position':6.9,'couplingPadding1':0,'couplingPadding2':0,
            'hasGangway1':role!='cab_1','hasGangway2':role!='cab_2',
            'hasBarrier1':False,'hasBarrier2':False,
            'tags':['family:'+prefix,'iso_3166:JP','doors:4','type:'+role],
            'description':f'近鉄{line} {series}系 {formation} {label}', 'models':[model_ref(model+suffix,prop+suffix)],
            'bogie1Models':[model_ref('bogie','bogie')], 'bogie2Models':[model_ref('bogie','bogie')],
            'bveSoundBaseResource':'a_train'})
    if VE:
        # Match the installed 5800 pair repetition grammar, with separate end cars.
        items=[{'id':prefix+'_cab_1','whitelisted_cars':'1'},
               {'id':prefix+'_cab_2','whitelisted_cars':'-1'},
               {'id':prefix+'_link_b','whitelisted_cars':'2%','blacklisted_cars':'2%+1,-2'},
               {'id':prefix+'_link_a','whitelisted_cars':'2%+1'}]
        fixed=[{'id':prefix+'_cab_1','whitelisted_cars':'1','blacklisted_cars':'-1'},
               {'id':prefix+'_cab_2','whitelisted_cars':'2'}]
        for item in items:
            presets.append({'prefix':item['id'],'items':items if '_link_' in item['id'] else fixed})
        continue
    # A short siding must never truncate the fixed consist before the rear cab.
    items = []
    for i,(role,*_) in enumerate(cars,1):
        item = {'id':prefix+'_'+role,'whitelisted_cars':str(i)}
        if i < len(cars):
            item['blacklisted_cars']='-1'
        items.append(item)
    presets.append({'prefix':prefix,'items':items})
save(manifest,resources)

# Reapply fleet-specific textures after regenerating a series.
from train_floors import apply
apply('1252' if VE else '1620')

if VE:
    from add_door_buttons import apply_buttons
    apply_buttons(("kintetsu_1252_ve52_",))
