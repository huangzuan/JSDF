import sys,io,json,base64,zipfile,collections
from train_floors import ROOT,area,kind
from PIL import Image,ImageDraw,ImageFont
z=zipfile.ZipFile(sys.argv[1])
def resource(key):return z.read('assets/'+key.replace(':','/'))
samples={}
counts=collections.Counter()
textures={}
for vehicle in json.loads(resource('mtr:mtr_custom_resources.json'))['vehicles']:
    r=vehicle['models'][0]; name=r['modelResource']
    m=json.loads(resource(name))
    path=r['textureResource']
    if path not in textures:
        textures[path]=Image.open(io.BytesIO(resource(path)))
    im=textures[path]
    assert base64.b64decode(m['textures'][0]['source'].split(',')[1])==resource(path)
    k=kind(path[8:12],name.split('/')[-1].split('.')[0])
    counts[k]+=1
    floors=[]; entries=[]
    for e in m['elements']:
        a=area(e)
        if not a:
            for f in e['faces'].values():
                l,t,r,b=f['uv']
                assert max(t,b)<=960 or min(t,b)>=985 or max(l,r)<=700 or min(l,r)>=946,(name,e['name'],f)
            continue
        x,y,u,v=e['faces']['up']['uv']
        patch=im.crop((u,v,x,y))
        if a=='entry':
            assert patch.size==(3,24)
            entries.append(patch)
            assert (patch.getpixel((1,8))[0]>200)==(k in 'AB')
        else:
            floors.append(patch)
            assert len(patch.getcolors(2000))>=3
    assert len(entries)==8 and len(floors)==10,(name,len(entries),len(floors))
    tile=floors[0]
    if k in samples: assert tile.tobytes()==samples[k][0].tobytes()
    samples[k]=(tile,entries[0])
print(counts)
canvas=Image.new('RGB',(940,392),'#f6f5f2')
d=ImageDraw.Draw(canvas)
for i,(k,label) in enumerate([('A','1233, VC55–57, VE49/52, VG23'),('B','VE63 / VE77 / VG22 / VG25'),('V','VE58 / VC61'),('S','5800 L/C / VC60')]):
    tile,door=samples[k]
    strip=Image.new('RGB',(40,64))
    for off in (0,32):strip.paste(tile,(0,off))
    for off in (1,36):strip.paste(door,(off,20))
    x=20+i*230
    canvas.paste(strip.resize((200,320),Image.Resampling.NEAREST),(x,50))
    d.text((x,17),label,fill='#223549',font=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',14))
canvas.save(ROOT/'docs/floor-comparison.png')
