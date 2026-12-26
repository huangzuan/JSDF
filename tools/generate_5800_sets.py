"""Build fixed L/C advertising sets from the independent pack's generic 5800 cars."""
import base64,copy,io,json,uuid
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageColor
ROOT=Path(__file__).resolve().parents[1]
assets=ROOT/'train-pack/assets'
base=assets/'kintetsu5800'
ns='kintetsu5800sets'
out=assets/ns
sets={
 'dh03':('奈良線・阪神直通 標準色 グレー幌',[5803,5703,5603,5503,5403,5303]),
 'dh04':('奈良線・阪神直通 標準色 赤幌',[5804,5704,5604,5504,5404,5304]),
 'dh05':('奈良線・阪神直通 KIPS',[5805,5705,5605,5505,5405,5305]),
 'df11':('大阪線 台北へ行こう！',[5811,5711,5611,5511,5411,5311]),
 'dg12':('名古屋線 カニエJAPAN・QTO',[5812,5712,5612,5312])}
hues=['#db688c','#efc539','#ed8541','#263971','#91bc50','#48b8d8']
prefix='kintetsu_5800set_'
fontfile=next(Path('/System/Library/Fonts').glob('* W6.ttc'))
def save(p,d):
    p.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')))
def role(n):
    return {58:'cab_a',57:'trailer_wc' if n in (5711,5712) else 'trailer',56:'motor',55:'trailer',54:'motor',53:'cab_b'}[n//100]
def mark(im,box,word,ink):
    font=ImageFont.truetype(str(fontfile),50)
    l,t,r,b=font.getbbox(word)
    mask=Image.new('L',(r-l,b-t))
    ImageDraw.Draw(mask).text((-l,-t),word,font=font,fill=255)
    x,y,w,h=box
    im.paste(ink,(x,y,x+w,y+h),mask.resize((w,h),Image.Resampling.LANCZOS))
def card(code,i,color,w,h):
    im=Image.new('RGBA',(w,h),color)
    p=ImageDraw.Draw(im)
    if code=='df11':
        # Original city, lantern, mountain and Taipei 101 motifs.
        p.ellipse((1,1,6,6),'#ffdf89')
        p.polygon([(0,h),(0,h-3),(w//3,h-6),(w,h-1),(w,h)],'#197b80')
        if w>20:
            for x in range(1,w,3):
                ht=(x*7+i)%4
                p.rectangle((x,h-ht-2,x+1,h-1),'#223558')
            mark(im,(9,0,23,5),'TAIPEI','white')
            p.rectangle((35,2,37,h-1),'#163455')
            for y in (2,4,6):p.line((34,y,38,y),'#73cdbd')
            p.point((36,1),'white')
        elif i%2:
            p.line((5,0,5,3),'#452342')
            p.ellipse((2,3,8,10),'#c63935')
            p.line((5,4,5,9),'#ffa850')
            p.line((5,11,5,12),'#f5cf67')
        else:
            p.line((5,1,5,h-1),'#183f63')
            for y in (4,7,10):
                p.rectangle((3,y,7,y+1),'#143e56')
                p.line((4,y+2,6,y+2),'#8cddd2')
    elif code=='dh05':
        p.rectangle((0,0,w-1,h-1),'#faf6eb')
        p.polygon([(0,h-1),(w-1,h-5),(w-1,h-1)],'#23549f')
        if w>20:mark(im,(3,1,17,5),'KIPS','#144a90')
        else:
            p.rectangle((1,2,8,6),['#2662a7','#b89641','#c54348'][i%3])
            p.line((2,4,7,4),'#fff1c6')
            mark(im,(1,8,8,3),'KIPS','#183665')
    else:
        p.rectangle((0,0,w-1,h-1),['#1b5788','#f8f2dc','#e26839'][i%3])
        p.ellipse((2,1,7,6),'#ffd05c')
        p.polygon([(5,1),(3,5),(6,5)],'#e34f32')
        mark(im,(1,8,8,4),'QTO' if i%3==1 else 'JAPAN','#173d62' if i%3==1 else 'white')
    return im

def build_model(code,n,index,cross):
    template=role(n)+cross
    m=json.loads((base/'models'/(template+'.bbmodel')).read_text())
    name=code+'_'+str(n)+cross
    m['name']=m['model_identifier']=name
    im=Image.open(base/'textures/body.png').convert('RGBA')
    color=hues[index] if code=='df11' else '#932036'
    if code=='df11':
        for old,new in [('#932036',color),('#f3eee3',color)]:
            mask=Image.new('L',im.size)
            original=ImageColor.getrgb(old)+(255,)
            mask.putdata([255 if px==original else 0 for px in (im.get_flattened_data() if hasattr(im,'get_flattened_data') else im.getdata())])
            im.paste(new,(0,0,*im.size),mask)
    es=m['elements']
    shell=next(g for g in m['outliner'] if g['name']=='shell')['children']
    def add(e):
        e['uuid']=str(uuid.uuid5(uuid.NAMESPACE_URL,name+'/'+str(len(es))))
        es.append(e);shell.append(e['uuid'])
    if role(n) in ('cab_a','motor'):
        start=next(i for i,e in enumerate(es) if e['from']==[-8,44,-25])
        end=max(i for i,e in enumerate(es) if e['to'][1]==68)+1
        collectors=es[start:end]
        assert len(collectors)==30
        for j,center in enumerate(([110] if n//100==58 else [-110,110] if n//100==54 else [-110])):
            for old in collectors:
                e=copy.deepcopy(old) if j else old
                delta=center-(-110 if j else -15)
                for key in ('from','to','origin'):e[key][2]+=delta
                if j:add(e)
    # Dedicated box UV slots, with separate artwork on either side of the coach.
    def panel(side,z,y,w,h,u,v,art):
        x=21.16 if side==1 else -22.16
        coords={'east':[0,w,w,w+h],'north':[w,w,w+1,w+h],'west':[w+1,w,2*w+1,w+h],
                'south':[2*w+1,w,2*w+2,w+h],'up':[w+1,w,w,0],'down':[w+2,0,w+1,w]}
        faces={k:{'uv':[a+u,b+v,c+u,d+v],'texture':0} for k,(a,b,c,d) in coords.items()}
        ImageDraw.Draw(im).rectangle((u,v,u+2*w+1,v+w+h-1),color)
        im.paste(art,(u,v+w));im.paste(art,(u+w+1,v+w))
        add({'name':'shell','type':'cube','from':[x,y,z-w/2],'to':[x+1,y+h,z+w/2],
             'origin':[0,0,0],'uv_offset':[u,v],'box_uv':True,'autouv':0,'faces':faces})
    # Paint only the bellows uprights and lintels, leaving doors and sill intact.
    if code in ('dh03','dh04'):
        shade,lit=('#535559','#828488') if code=='dh03' else ('#71182b','#ae3046')
        frames=0
        for e in es:
            if tuple(e['uv_offset']) not in {(639,344),(819,344),(453,401),(535,401)}:continue
            if e['from'][1]==0 and e['to'][1]==1:continue
            frames+=1
            for face,data in e['faces'].items():
                a,b,c,d=data['uv']
                im.paste(lit if face in ('north','south','up') else shade,(min(a,c),min(b,d),max(a,c),max(b,d)))
        assert frames==6,(name,frames)
    # Replace the original cab plates, keeping the front sign independent.
    for e in es:
        x,y,z=e['from'];X,Y,Z=e['to']
        if e['name']=='shell' and (y==32.4 or (y==5 and Y==7 and z==-3 and Z==3)):
            for face in (['north','south'] if y==32.4 else ['east','west']):
                a,b,c,d=e['faces'][face]['uv']
                im.paste(color if code=='df11' else '#f3eee3',(a,b,c,d))
                mark(im,(a,b,c-a,d-b),str(n),'white' if code=='df11' else '#63142b')
    for side in (-1,1):
        plate=Image.new('RGBA',(16,5),'#f4eddd' if code!='df11' else color)
        mark(plate,(1,0,14,5),str(n),'#6c1828' if code!='df11' else 'white')
        panel(side,0,3,16,5,8,670,plate)
        if code in ('dh03','dh04'):continue
        for i,z in enumerate((-90,-54,-18,18,54,90)):
            panel(side,z,17,10,14,60+26*i,670,card(code,i+index,color,10,14))
        if code!='dg12':
            for i,z in enumerate((-72,72)):
                panel(side,z,1,44,9,250+i*100,670,card(code,i+index,color,44,9))
    buf=io.BytesIO();im.save(buf,'PNG')
    png=buf.getvalue()
    tex=code+'_'+str(n)+'.png'
    if not cross:(out/'textures'/tex).write_bytes(png)
    else:assert (out/'textures'/tex).read_bytes()==png
    m['textures'][0].update(name=tex,source='data:image/png;base64,'+base64.b64encode(png).decode())
    save(out/'models'/(name+'.bbmodel'),m)
    return name,tex

def main():
    for sub in ('models','textures'):(out/sub).mkdir(parents=True,exist_ok=True)
    path=assets/'mtr/mtr_custom_resources.json'
    d=json.loads(path.read_text())
    vs=d['vehicles'];forms=d['train_formations']
    vs[:]=[v for v in vs if not v['id'].startswith(prefix)]
    forms[:]=[f for f in forms if not f['prefix'].startswith(prefix)]
    lookup={v['id']:v for v in vs}
    for code,(label,nums) in sets.items():
        for cross in ('','_cross'):
            group=prefix+code+('_transverse' if cross else '_long')
            items=[]
            for i,n in enumerate(nums):
                model,tex=build_model(code,n,i,cross)
                v=copy.deepcopy(lookup['kintetsu_5800_'+role(n)+cross])
                ref=v['models'][0]
                ref.update(modelResource=ns+':models/'+model+'.bbmodel',textureResource=ns+':textures/'+tex)
                title='近鉄5800系 '+code.upper()+' '+('クロス' if cross else 'ロング')+' '+('モ' if n//100 in (58,56,54) else 'ク' if n//100==53 else 'サ')+str(n)
                v.update(id=group+'_'+str(n),name=title+(' WC' if role(n)=='trailer_wc' else ''),description=label,
                         tags=['family:'+group,'iso_3166:JP','doors:4'],color={'dh03':'932036','dh04':'932036','df11':'db688c','dh05':'23549f','dg12':'932036'}[code])
                vs.append(v)
                item=dict(id=v['id'],whitelisted_cars=str(i+1))
                if i+1<len(nums):item['blacklisted_cars']='-1'
                items.append(item)
            forms.append(dict(prefix=group,items=items))
    save(path,d)
if __name__=='__main__':main()
