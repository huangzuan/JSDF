from zipfile import ZipFile
import json,sys
from collections import Counter
def resource(path):
    return jar.read('assets/'+path.replace(':','/'))
with ZipFile(sys.argv[1]) as jar:
    assert jar.testzip() is None
    from PIL import Image
    from io import BytesIO
    paint=Image.open(BytesIO(resource('kintetsu1252:textures/body.png')))
    catalog=json.loads(resource('mtr:mtr_custom_resources.json'))
    cars={v['id']:v for v in catalog['vehicles'] if v['id'].startswith('kintetsu_1252_')}
    assert len(cars)==16
    for key,car in cars.items():
        for ref in car['models']+car['bogie1Models']+car['bogie2Models']:
            for path in ref.values(): assert resource(path)
        ref=car['models'][0]
        model=json.loads(resource(ref['modelResource']))
        elems=model['elements']
        assert len(set(e['uuid'] for e in elems))==len(elems)
        counts=Counter(e['name'] for e in elems)
        assert sum(n for g,n in counts.items() if g.startswith('doorway_'))==8
        tobu='ve77' in key
        lcd='ve52' in key
        assert car['color']==('15569b' if tobu else 'b51d30' if lcd else '932036')
        assert ('LCD' if lcd else 'LED') in car['name']
        assert counts['next_station_lcd' if lcd else 'next_station_led']==4
        assert counts['k1620_ad']==counts['k1620_header']==(4 if lcd else 0)
        assert counts['floor_area']==1
        assert car['length']==20
        mc=key.endswith(('cab_1','link_a'))
        assert ('モ12' if mc else 'ク13')+key[16:18] in car['name'],car['name']
        assert len([e for e in elems if e['to'][1]==68])==(4 if mc else 0)
        # Verify both leaves at each door on both sides, including coupled cabs.
        panels=[e for e in elems if e['name'].startswith('door_') and max(abs(e['from'][0]),abs(e['to'][0]))>20.7
                and (e['from'][1],e['to'][1]) in ((1,10),(10,15),(30,32))]
        assert len(panels)==(32 if tobu else 48), (key,len(panels))
        for e in panels:
            x,y,u,v=e['faces']['east']['uv']
            rgb=paint.getpixel((int((x+u)/2),int((y+v)/2)))[:3]
            z=(e['from'][2]+e['to'][2])/2
            white=e['from'][1]==1 or (lcd and (z if not mc else -z)>75)
            expected=(243,238,227) if white else (181,29,48) if lcd else (147,32,54)
            if tobu: expected=(244,245,239)
            assert rgb==expected,(key,e['name'],rgb,expected)
        parts=json.loads(resource(ref['modelPropertiesResource']))['parts']
        assert any((p.get('displayType')=='NEXT_STATION' or p.get('displayDefaultText')=='kintetsu1620:stations') for p in parts)
        assert sum('doorZMultiplier' in p for p in parts)==32
    forms=[f for f in catalog['train_formations'] if f['prefix'] in cars]
    assert len(forms)==16
    for form in forms:
        assert len(form['items'])==(4 if '_link_' in form['prefix'] else 2)
        if form['prefix'] in cars:
            assert all(i['id'] in cars for i in form['items'])
    print('1252: 16 car models, doors, displays, collectors, references OK')
