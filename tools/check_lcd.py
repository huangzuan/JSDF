from zipfile import ZipFile
import json,sys
with ZipFile(sys.argv[1]) as jar:
    assert jar.testzip() is None
    base='assets/kintetsu1620/'
    for card in ('ise','nara','yoshino','osaka','toba','asuka','kyoto','nagoya','ikoma','coffee','books','audio','8a','1a','6a','hinotori','header','current','off_route'):
        assert jar.read(base+'textures/lcd/'+card+'.png').startswith(b'\x89PNG')
    mod=ZipFile(sys.argv[2]) if len(sys.argv)>2 else jar
    for mix in ('LcdPartAccess','LcdDisplayMixin'):
        assert mix in json.loads(mod.read('rope-platform-doors.mixins.json'))['client']
        assert mod.read('dev/ropeplatform/mixin/'+mix+'.class')
    for suffix in ('_lcd','_vg23'):
        keys={'next_station_lcd':'ROUTE_COLOR','k1620_header':'ROUTE_COLOR'}
        if suffix=='_vg23': keys['k1620_ad']='ROUTE_COLOR'
        for name in ('cab_a','cab_b','motor','trailer'):
            model=json.loads(jar.read(base+'models/'+name+suffix+'.bbmodel'))
            for key in keys:
                planes=[e for e in model['elements'] if e['name']==key]
                assert len(planes)==4
                for side in (-1,1):
                    assert sum(e['rotation']==[0,90*side,12*side] for e in planes)==2
            if suffix=='_lcd': assert not any(e['name']=='k1620_ad' for e in model['elements'])
        for name in ('body_a','body_b','body'):
            props=json.loads(jar.read(base+'properties/'+name+suffix+'.json'))
            for key,kind in keys.items():
                part,=[p for p in props['parts'] if key in p['names']]
                assert part['type']=='DISPLAY' and part['displayType']==kind
                if kind=='ROUTE_COLOR': assert part['displayDefaultText']=='kintetsu1620:'+('stations' if key=='next_station_lcd' else key[6:])
print('PASS: 8 models, 6 property sets, 32 station planes, 16 ad planes, 19 textures, client mixins')
