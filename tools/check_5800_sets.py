import json,sys,zipfile
z=zipfile.ZipFile(sys.argv[1])
key='assets/mtr/mtr_custom_resources.json'
d=json.loads(z.read(key))
cars={v['id']:v for v in d['vehicles']}
forms={f['prefix']:f['items'] for f in d['train_formations']}
if len(sys.argv)>2:
    old=zipfile.ZipFile(sys.argv[2])
    before=json.loads(old.read(key))
    for k in ('vehicles','train_formations'):
        assert all(v in d[k] for v in before[k])
    for p in old.namelist():
        if p!=key and not p.endswith('/'):assert old.read(p)==z.read(p),p
assert not any('5800set_df13_' in k for k in (*cars,*forms))
assert not any('/kintetsu5800sets/' in p and '/df13_' in p for p in z.namelist())
for code in ('dh03','dh04','dh05','df11','dg12'):
    nums=[a*100+int(code[-2:]) for a in ([58,57,56,53] if code=='dg12' else [58,57,56,55,54,53])]
    for mode in ('long','transverse'):
        group='kintetsu_5800set_'+code+'_'+mode
        assert [i['id'] for i in forms[group]]==[group+'_'+str(n) for n in nums]
        for j,n in enumerate(nums):
            v=cars[group+'_'+str(n)]
            assert (v['length'],v['hasGangway1'],v['hasGangway2'])==(20,j>0,j<len(nums)-1)
            wc=n in (5711,5712)
            assert v['name'].endswith(' WC')==wc
            m=json.loads(z.read('assets/'+v['models'][0]['modelResource'].replace(':','/')))
            es=m['elements']
            if j==1:
                assert sum(e['name']=='glass' for e in es)==(18 if wc else 20),n
            assert sum(e['name']=='next_station_led' for e in es)==4
            assert sum(g['name'].startswith('doorway_') for g in m['outliner'])==8
            assert sum(e['to'][1]==68 for e in es)=={58:2,56:2,54:4}.get(n//100,0),n
        print(group,'OK')
