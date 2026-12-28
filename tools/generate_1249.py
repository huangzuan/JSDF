"""VE49 uses the traditional body and the renewed LCD interior."""
from generate_5800_sets import assets,save,mark
from train_floors import area
from PIL import Image
import json,base64,io
src=assets/'kintetsu1252'

def build(series,suffix,red=True):
    code=('vc' if series in ('1253','1254','1259') or (series=='1233' and suffix=='43') else 've')+suffix
    vw=series in ('1437','1440')
    if vw:
        code='vw'+suffix
    number_a,number_b=(str(1400+int(suffix)),str(1500+int(suffix))) if vw else ('12'+suffix,'13'+suffix)
    lit,shade=('#ae3046','#71182b') if red else ('#828488','#535559')
    dst=assets/('kintetsu'+series)

    for sub in ['models','textures']:(dst/sub).mkdir(parents=True,exist_ok=True)
    path=assets/'mtr/mtr_custom_resources.json'
    d=json.loads(path.read_text())
    old='kintetsu_1252_ve52'
    new=f'kintetsu_{series}_{code}'
    for field,key in [('vehicles','id'),('train_formations','prefix')]:
        rows=d[field]
        rows[:]=[r for r in rows if not r[key].startswith(new)]
        copies=[json.loads(json.dumps(r).replace(old,new)) for r in rows if r[key].startswith(old)]
        if field == "train_formations":
            # Grouped catalogs also have family and coupled presets, rebuilt by trainPack.
            copies = [r for r in copies if r[key] in {new + "_" + role for role in
                                                     ("cab_1", "cab_2", "link_a", "link_b")}]
        assert len(copies)==4
        rows.extend(copies)
    for v in d['vehicles']:
        if not v['id'].startswith(new):continue
        for k in ['name','description']:
            v[k]=v[k].replace('1252系',series+'系').replace('VE52',code.upper()).replace('1252',number_a).replace('1352',number_b)
        if code=='vc43':
            v['description']=v['description'].replace('京都・奈良線','名古屋線')+' 名泗コンサルタント'
        v['color']='932036'
        ref=v['models'][0]
        f=ref['modelResource'].split('/')[-1]
        num=number_a if '_a_' in f else number_b
        assert num in v['name'],v['name']
        m,lcd=[json.loads((src/'models'/f.replace('ve52',code)).read_text()) for code in ('ve58','ve52')]
        groups={'inside','next_station_led','k1620_header','k1620_ad','next_station_lcd'}
        if series != '1259' and not vw:
            for field in ('outliner','elements'):
                m[field]=[e for e in m[field] if e['name'] not in groups]+[e for e in lcd[field] if e['name'] in groups]
        floors={tuple(e['from']):e for e in lcd['elements'] if area(e)=='floor'}
        if series=='1233':
            from variants_1233 import customize
            customize(m,lcd,code,num)
        if series=='1253':
            from generate_1253 import customize,paint
            customize(m,lcd,code,v,dst)
        if series=='1254':
            from generate_1254 import customize
            customize(m,v,dst)
        if series=='1259':
            from generate_1259 import customize, paint_floor
            customize(m,v,dst,code)
        if vw:
            from generate_1437 import customize, paint_floor
            customize(m,v,dst,code)
        es=m['elements']
        assert len({e['uuid'] for e in es})==len(es)
        if code == "vw45":
            ids = {e["uuid"] for e in es}
            for group in m["outliner"]:
                group["children"] = [uid for uid in group["children"] if uid in ids]
        assert sorted(c for g in m['outliner'] for c in g['children'])==sorted(e['uuid'] for e in es)
        im=Image.open(src/'textures/body.png').convert('RGBA')
        for e in es:
            x,y,z=e['from'];X,Y,Z=e['to']
            if area(e)=='floor' and series!='1259' and not vw:
                tile=floors[tuple(e['from'])]
                for k in ('faces','uv_offset'):e[k]=tile[k]
            if e['name']!='shell':continue
            if y==32.4 or (y==5 and z==-5 and Z==5):
                for face in (['north','south'] if y==32.4 else ['east','west']):
                    a,b,c,h=e['faces'][face]['uv']
                    im.paste('#f3eee3',(a,b,c,h))
                    mark(im,(a,b,c-a,h-b),num,'#531322')
            if abs(z)>145 and ((x in (-7,6) and y==1 and Y==34) or (x==-7 and X==7 and y in (0,33)) or (x in (-9,7) and y==0 and Y==33) or (x==-9 and X==9 and y==33)):
                for face,t in e['faces'].items():
                    a,b,c,h=t['uv']
                    im.paste(lit if face in ('north','south') else shade,(min(a,c),min(b,h),max(a,c),max(b,h)))
        if series=='1233':
            from variants_1233 import paint_housing
            paint_housing(m,im,code)
        if code=='vc43':
            from vc43 import wrap
            wrap(m,im)
            v['color']='59bcef'
            v['name']+=' 名泗コンサルタント'
        if series=='1253':paint(m,im,code)
        if series=='1259':paint_floor(m,im,code)
        if vw:paint_floor(m,im,code)
        if code == "vw45":
            from generate_1437 import small_partition_windows
            small_partition_windows(m, im, f)
        name=f.split('.')[0].replace('ve52',code)
        if series=='1259' and code in ('vc67','vc68'):
            from wrap_1259 import paint_wrap
            paint_wrap(m,im,code,'_a_' in name)
        m['name']=m['model_identifier']=name
        buf=io.BytesIO();im.save(buf,'PNG')
        tex=name+'.png'
        (dst/'textures'/tex).write_bytes(buf.getvalue())
        m['textures'][0].update(name=tex,source='data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode())
        save(dst/'models'/(name+'.bbmodel'),m)
        ref.update(modelResource=dst.name+':models/'+name+'.bbmodel',textureResource=dst.name+':textures/'+tex)
    save(path,d)

if __name__=='__main__':
    build('1249','49')
