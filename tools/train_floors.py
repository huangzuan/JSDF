"""Generate native 16 texel/meter floor surfaces in each train's 1024 atlas."""
import base64, json, math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'train-pack/assets'
def kind(series,name):
    if series=='1253':return {'vc60':'S','vc61':'V'}.get(name[-4:],'A')
    if series=='1233': return 'A'
    if series=='5800': return 'S'
    if name.endswith(('_vg23','_ve52','_ve49','_ve33','_ve34')): return 'A'
    if name.endswith('_ve58'): return 'V'
    return 'B'

def pixel(k,x,z):
    rng=random.Random(410*x+z%32)
    if k=='A':
        # Subtle concentric rings in alternate rows of the renewed flooring.
        r=math.hypot((x+4+8*(z//8%2))%16-7.5,z%8-3.5)
        n=rng.randint(-3,3)+(12 if min(abs(r-1.55),abs(r-3.48))<.36 else 0)
        base=(85,78,72)
    elif k=='B':
        # Cocoa centre fading into light brown squares with grouped pale flecks.
        d=abs(x-19.5)
        t=max(0,min(1,(9-d)/6))
        base=tuple(round(a-t*b) for a,b in zip((164,143,123),(50,46,39)))
        n=random.Random(x//2*100+z//2).randint(-7,7)+rng.randint(-2,2)
        if 4<d<9: n+=8 if (x+z)%2 else -8
        if (x%13,z%16) in ((3,4),(3,6),(5,4)): n+=25
        if d==11.5:n-=10
    elif k=='V':
        base=(150,64,63)
        n=rng.randint(-1,1)
    else:
        base=(170,168,159)
        n=rng.randint(-8,8)+(rng.choice([-17,15]) if rng.random()<.13 else 0)
    return tuple(v+n for v in base)+(255,)

def area(e):
    x,y,z=e['from']; X,Y,Z=e['to']
    if e['name']=='shell' and (x,y,X,Y)==(-20,-2,20,0):return 'floor'
    if e['name']=='inside' and y==0 and Y==1 and abs(x+X)==35 and X-x==3 and Z-z==24:return 'entry'

def apply(series):
    folder=ASSETS/('kintetsu'+series)
    path=folder/'textures/body.png'
    im=Image.open(path).convert('RGBA')
    assert im.size==(1024,1024)
    models={}
    tiles={}
    for f in sorted((folder/'models').glob('*.bbmodel')):
        if f.name.startswith('.'):continue
        m=models[f]=json.loads(f.read_text())
        k=kind(series,f.stem)
        for e in m['elements']:
            part=area(e)
            if not part:continue
            if part=='entry':
                # Isolate thresholds from all other materials, including shared yellow handles.
                u,v=700+('ABVS'.index(k)*64),960
                x0,y0=e['uv_offset']
                for face in e['faces'].values():
                    face['uv']=[a+(v-y0 if i%2 else u-x0) for i,a in enumerate(face['uv'])]
                e['uv_offset']=[u,v]
                for x in range(54):
                    for z in range(25):
                        n=(x*13+z*7)%15-7
                        col=(231+n,189+n,48+n,255) if k in 'AB' else pixel(k,x%40,z)
                        im.putpixel((u+x,v+z),col)
            else:
                r,b,l,t=map(int,e['faces']['up']['uv'])
                assert r-l==40 and b-t==e['to'][2]-e['from'][2]
                assert tiles.setdefault((l,t,r,b),k)==k
    for (l,t,r,b),k in tiles.items():
        for x in range(40):
            for z in range(b-t):
                im.putpixel((l+x,t+z),pixel(k,x,z))
    im.save(path)
    data='data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode()
    for f,m in models.items():
        m['textures'][0]['source']=data
        f.write_text(json.dumps(m,ensure_ascii=False,separators=(',',':')))
    print(series,len(models),len(tiles))

if __name__=='__main__':
    for series in ('1252','1620','5800'):apply(series)
