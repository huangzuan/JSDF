import sys,zipfile,json,io
from PIL import Image
z=zipfile.ZipFile(sys.argv[1])
def read(p):return z.read('assets/'+p.replace(':','/'))
d=json.loads(read('mtr:mtr_custom_resources.json'))
vs={v['id']:v for v in d['vehicles'] if v['id'].startswith('kintetsu_1253_')}
forms={f['prefix']:f['items'] for f in d['train_formations'] if f['prefix'] in vs}
assert len(vs)==len(forms)==20
for k,v in vs.items():
    code=k.split('_')[2]
    mc=k.endswith(('cab_1','link_a'))
    assert ('モ12' if mc else 'ク13')+code[-2:] in v['name']
    assert v['length']==20 and all(i['id'] in vs and code in i['id'] for i in forms[k])
    assert len(forms[k])==(4 if '_link_' in k else 2)
    r=v['models'][0]
    m=json.loads(read(r['modelResource']))
    es=m['elements']
    parts=json.loads(read(r['modelPropertiesResource']))['parts']
    assert {g['name'] for g in m['outliner']}=={n for p in parts for n in p['names']},k
    assert sum('doorZMultiplier' in p for p in parts)==32
    assert sum(e['name'].startswith('doorway_') for e in es)==8
    assert sum(e['to'][1]==68 for e in es)==(4 if mc else 0)
    assert sum(e['name']=='next_station_lcd' for e in es)==(0 if code=='vc60' else 4)
    assert any((p.get('displayType')=='NEXT_STATION' or p.get('displayDefaultText')=='kintetsu1620:stations') for p in parts)==(code!='vc60')
    if code!='vc61':
        signs={p['displayDefaultText'] for p in parts if p.get('displayDefaultText','').startswith('vc60:')}
        assert signs==({'vc60:side','vc60:front'} if '_cab_' in k else {'vc60:side'})
    elif code=='vc61':
        signs={p['displayDefaultText'] for p in parts if p.get('displayDefaultText','').startswith('kintetsu5800:rollsign_')}
        expected={'kintetsu5800:rollsign_side'}
        if '_cab_' in k:
            expected.add('kintetsu5800:rollsign_front')
        assert signs == expected, k
    assert not any(e['uv_offset']==[300,285] for e in es)
    if code in ('vc57','vc60'):
        tex=Image.open(io.BytesIO(read(r['textureResource'])))
        colors=dict((col,n) for n,col in tex.getcolors(1048576))
        assert colors[(52,87,136,255)]>10000 and (181,29,48,255) not in colors
        assert v['color']=='345788'
    if '_cab_' in k:
        assert sum(e['uv_offset']==[438,369] for e in es)==(2 if code=='vc57' else 0)
        tex=Image.open(io.BytesIO(read(r['textureResource'])))
        e=next(e for e in es if e['from'][:2]==[-7,1] and e['to'][1]==34)
        a,b,c,h=e['faces']['north' if mc else 'south']['uv']
        rgb=tex.getpixel((int((a+c)/2),int((b+h)/2)))[:3]
        assert rgb==((174,48,70) if code=='vc56' else (130,132,136)),(k,rgb)
print('1253: 20 models and formations OK')
