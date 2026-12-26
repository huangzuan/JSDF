import sys,json,zipfile
z=zipfile.ZipFile(sys.argv[1])
def read(path):return json.loads(z.read('assets/'+path.replace(':','/')))
d=read('mtr:mtr_custom_resources.json')
for series,code in [('1249','VE49'),('1233','VE33'),('1233','VE34')]+[('1233',c) for c in ('VE35','VE41','VE38','VE37','VC43')]:
    cars={v['id']:v for v in d['vehicles'] if v['id'].startswith('kintetsu_'+series+'_'+code.lower())}
    assert len(cars)==4
    for k,v in cars.items():
        assert v['length']==20 and code in v['name']
        r=v['models'][0]
        m=read(r['modelResource'])
        parts=read(r['modelPropertiesResource'])['parts']
        assert {g['name'] for g in m['outliner']}=={n for p in parts for n in p['names']}
        assert sum('doorZMultiplier' in p for p in parts)==32
        assert sum(e['name']=='next_station_lcd' for e in m['elements'])==4
        assert sum(e['name'].startswith('doorway_') for e in m['elements'])==8
        assert any((p.get('displayType')=='NEXT_STATION' or p.get('displayDefaultText')=='kintetsu1620:stations') for p in parts)
        f=next(f for f in d['train_formations'] if f['prefix']==k)
        assert all(i['id'] in cars for i in f['items'])
        assert len(f['items'])==(4 if '_link_' in k else 2)
        if series=='1233':
            from PIL import Image
            from io import BytesIO
            tex=Image.open(BytesIO(z.read('assets/'+r['textureResource'].replace(':','/'))))
            es=m['elements']
            assert sum(e['uv_offset']==[300,285] for e in es)==(4 if code=='VE37' else 0)
            screens=[e for e in es if e['name']=='next_station_lcd']
            assert all(e['to'][0]-e['from'][0]==9 for e in screens)
            cases=[e for e in es if e['uv_offset'] in ([652,312],[704,285])]
            assert len(cases)==8
            for case in cases:
                a,b,c,h=case['faces']['west']['uv']
                r,g,b=tex.getpixel((int((a+c)/2),int((b+h)/2)))[:3]
                assert (r-b==62 if code in ('VE33','VE34') else (r,g,b)==(244,244,240)),(code,r,g,b)
            if code=='VC43':
                assert v['color']=='59bcef' and '名泗' in v['name']
                assert sum(e['uv_offset'][1]==680 for e in es)==6
            if code=='VE37' and '_cab_' in k:
                assert any(e['uv_offset']==[482,369] and e['to'][1]==-12 for e in es)
            mc=k.endswith(('cab_1','link_a'))
            assert ('モ12' if mc else 'ク13')+code[-2:] in v['name']
            assert sum(e['from'][1]==58 for e in es)==((2 if code=='VE38' else 8) if mc else 0)
            if '_cab_' in k:
                assert sum(e['uv_offset']==[438,369] for e in es)==(2 if code=='VE37' else 0)
                e=next(e for e in es if e['from'][:2]==[-7,1] and e['to'][1]==34)
                a,b,c,h=e['faces']['north' if mc else 'south']['uv']
                rgb=tex.getpixel((int((a+c)/2),int((b+h)/2)))[:3]
                assert rgb==((174,48,70) if code in ('VE33','VE37','VE41') else (130,132,136)),(k,rgb)
    print(code,'checks OK')
