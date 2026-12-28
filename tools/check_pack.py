import json, sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as z, zipfile.ZipFile(sys.argv[2]) as mod:
    assert not any(s.startswith('assets/kintetsu') or s in (
        'assets/mtr/mtr_custom_resources.json', 'assets/mtr/rope_train_presets.json'
    ) for s in mod.namelist())
    assert not any(s.endswith('.class') or '/._' in s for s in z.namelist())
    assert json.loads(z.read('pack.mcmeta'))['pack']['pack_format']==15
    data=json.loads(z.read('assets/mtr/mtr_custom_resources.json'))
    audio = "assets/kintetsu_audio/"
    events = json.loads(z.read(audio + "sounds.json"))
    config = z.read(audio + "sounds/fleet/sound.cfg").decode()
    for line in config.splitlines():
        if line.endswith(".wav"):
            clip = line.split("=")[1].strip()[:-4]
            assert events["fleet_" + clip]["sounds"] == ["kintetsu_audio:fleet/" + clip]
            assert z.read(audio + "sounds/fleet/" + clip + ".ogg").startswith(b"OggS")
    assert "DoorCloseSoundLength = 1.0" in config
    for clip in ("open_b", "close_b", "open_7000", "close_7000"):
        assert events["fleet_" + clip]["sounds"] == ["kintetsu_audio:fleet/" + clip]
        assert z.read(audio + "sounds/fleet/" + clip + ".ogg").startswith(b"OggS")
    assert z.read(audio + "sounds/fleet/train.dat").count(b"#MOTOR_") == 4
    ids=set()
    for car in data['vehicles']:
        assert car['bveSoundBaseResource'] == 'kintetsu_audio:fleet'
        assert car['id'] not in ids
        ids.add(car['id'])
        for k in ('models','bogie1Models','bogie2Models'):
            for ref in car[k]:
                for v in ref.values():
                    if isinstance(v,str) and v.startswith('kintetsu'):
                        assert 'assets/'+v.replace(':','/') in z.namelist(),v
    for f in data['train_formations']:
        assert all(i['id'] in ids for i in f['items'])
    print(len(ids),'vehicles,',len(data['train_formations']),'formations, separate pack OK')
