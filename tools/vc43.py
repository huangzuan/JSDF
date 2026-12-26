"""VC43 sky and meadow wrap. Keep the door skins attached to their leaves."""
from PIL import Image,ImageDraw
from generate_5800_sets import mark
import uuid

def wrap(m,im):
    original=im.copy()
    paints={(243,238,227),(147,32,54)}
    for e in m['elements']:
        if e['name']!='shell' and not e['name'].startswith('door_'):continue
        x,y,z=e['from'];X,Y,Z=e['to']
        if Y<=0 or y>=44 or (max(abs(x),abs(X))<20 and max(abs(z),abs(Z))<148):continue
        for face,t in e['faces'].items():
            if face=='west' and x>19 or face=='east' and X<-19:continue
            a,b,c,d=map(int,t['uv'])
            for j in range(min(b,d),max(b,d)):
                h=Y-(Y-y)*(j+.5-b)/(d-b) if face not in ('up','down') else (Y if face=='up' else y)
                for i in range(min(a,c),max(a,c)):
                    if original.getpixel((i,j))[:3] not in paints:continue
                    col=(89,188,239) if h<32 else (106,198,245)
                    if h<9:col=(98,183,33) if h>4 else (64,155,31)
                    if h<7 and (i*7+j*23)%29==1:col=(179,213,54)
                    im.putpixel((i,j),col+(255,))
    shell=next(g['children'] for g in m['outliner'] if g['name']=='shell')
    # Painted strips between moving door pockets, leaving centre fleet number visible.
    for idx,center in enumerate((-72,0,72)):
        w,h=44,14
        u,v=10+idx*100,680
        art=Image.new('RGBA',(w,h),'#59bcef')
        p=ImageDraw.Draw(art)
        p.rectangle((0,5,43,13),fill='#62b721')
        p.rectangle((0,10,43,13),fill='#409b1f')
        for i in range(0,44,3):
            p.line((i,11,i+1,8+i%3),fill='#9ecf35')
            if i%2:p.point((i,8+i%3),fill='#fff9c6')
        for pos in (2,36):
            p.rectangle((pos+2,4,pos+3,9),fill='#925530')
            p.ellipse((pos,1,pos+5,6),fill='#24804b')
        if idx!=1:
            p.rectangle((8,2,34,8),fill='#fff8e3')
            mark(art,(9,3,25,5),'名泗コンサルタント','#c32d38')
        else:
            for pos in (9,29):
                p.rectangle((pos,5,pos+5,9),fill='#ffebba')
                p.polygon([(pos-1,5),(pos+2,1),(pos+6,5)],fill='#df6736')
                p.rectangle((pos+2,7,pos+3,9),fill='#885531')
        im.paste(art,(u,v+w));im.paste(art,(u+w+1,v+w))
        for side in (-1,1):
            x=21.025 if side>0 else -22.025
            coords={'east':[0,w,w,w+h],'north':[w,w,w+1,w+h],'west':[w+1,w,2*w+1,w+h],'south':[2*w+1,w,2*w+2,w+h],'up':[w+1,w,w,0],'down':[w+2,0,w+1,w]}
            faces={k:dict(uv=[a+u,b+v,c+u,d+v],texture=0) for k,(a,b,c,d) in coords.items()}
            uid=str(uuid.uuid5(uuid.NAMESPACE_URL,f'vc43/{side}/{idx}'))
            m['elements'].append(dict(name='shell',type='cube',uuid=uid,origin=[0,0,0],uv_offset=[u,v],box_uv=True,autouv=0,faces=faces,**{'from':[x,0,center-22],'to':[x+1,h,center+22]}))
            shell.append(uid)
