"""1253 series, November 2026 configurations. Reuse 1252 model rig and bogies."""
import json
from generate_1249 import build,src,save
from train_floors import area,pixel
from variants_1233 import paint_housing

def customize(m,lcd,code,v,dst):
    newpaint=code in ('vc57','vc60')
    if newpaint:
        m.update(lcd)
    omit={(300,285),(309,285),(290,285),(295,285)}
    remove=set()
    if code=='vc60':
        remove={'k1620_ad','k1620_header','next_station_lcd'}
        omit.update({(652,312),(704,285),(743,285),(780,285),(797,285),(438,369),(728,363)})
    if code=='vc61':remove={'k1620_ad'}
    discard={e['uuid'] for e in m['elements'] if tuple(e['uv_offset']) in omit or e['name'] in remove}
    m['elements']=[e for e in m['elements'] if e['uuid'] not in discard]
    m['outliner']=[g for g in m['outliner'] if g['name'] not in remove]
    for g in m['outliner']:g['children']=[c for c in g['children'] if c not in discard]
    for e in m['elements']:
        if e['uv_offset']==[482,369] and e['from'][1]==-13:
            e['to'][1]=-12 if code=='vc57' else -11
        if code=='vc61':
            # Compact early LCD, fixed left panel and active route/station half.
            plane=e['name'] in ('next_station_lcd','k1620_header')
            if plane or (e['name']=='inside' and e['uv_offset'] in ([704,285],[743,285],[780,285],[797,285])):
                c=min((-108,-36,36,108),key=lambda a:abs(a-e['origin'][2]))
                side=1 if e['origin'][0]>0 else -1
                for key in ('from','to','origin'):
                    pt=e[key]
                    offset=(pt[2]-c)*side
                    pt[2]=c+side*((offset+1)* (6/7 if offset < -1 else 6/9))
                    if plane:pt[0]=e['origin'][0]+(pt[0]-e['origin'][0])*2/3
    if remove:
        ref=v['models'][0]
        f=ref['modelPropertiesResource'].split('/')[-1]
        props=json.loads((src/'properties'/f).read_text())
        props['parts']=[p for p in props['parts'] if not remove.intersection(p['names'])]
        if code=='vc60':
            for p in props['parts']:
                if p.get('displayType')=='DESTINATION':
                    p.update(displayType='ROUTE_COLOR',displayDefaultText='vc60:'+p['names'][0].split('_')[0],
                             displayXPadding=0,displayYPadding=0)
        (dst/'properties').mkdir(exist_ok=True)
        f=f.replace('ve52',code)
        save(dst/'properties'/f,props)
        ref['modelPropertiesResource']='kintetsu1253:properties/'+f
    label={'vc57':'1A塗装 更新車 LCD','vc60':'1A塗装 車内表示器なし 車外LED','vc61':'標準色 LCD'}.get(code,'標準色 更新車 LCD')
    v['name']=v['name'].replace('更新仕様 LCD',label)
    v['description']='近鉄 大阪線・名古屋線系統 1253系 '+code.upper()+' '+label
    if newpaint:v['color']='345788'

def paint(m,im,code):
    if code in ('vc57','vc60'):
        # Dedicated exterior paint in the shared 1A body atlas.
        from PIL import Image
        mask=Image.new('L',im.size)
        mask.putdata([255 if px==(181,29,48,255) else 0 for px in (im.get_flattened_data() if hasattr(im,'get_flattened_data') else im.getdata())])
        im.paste('#345788',(0,0,*im.size),mask)
    if code not in ('vc60','vc61'):
        paint_housing(m,im,code)
        return
    kind='S' if code=='vc60' else 'V'
    for e in m['elements']:
        part=area(e)
        if part:
            a,b,c,d=map(int,e['faces']['up']['uv'])
            for x in range(a-c):
                for y in range(b-d):im.putpixel((c+x,d+y),pixel(kind,x,y))
        if code=='vc60' and e['uv_offset'] in ([994,285],[643,363]):
            for face in e['faces'].values():
                a,b,c,d=face['uv']
                im.paste('#11151b',(min(a,c),min(b,d),max(a,c),max(b,d)))

if __name__=='__main__':
    for suffix in ('55','56','57','60','61'):
        build('1253',suffix,red=suffix=='56')

if __name__ == "__main__":
    from add_door_buttons import apply_buttons
    apply_buttons(("kintetsu_1253_vc57_",))
