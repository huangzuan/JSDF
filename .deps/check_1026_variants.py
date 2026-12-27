import json,zipfile
from pathlib import Path
from PIL import Image
root=Path('/Volumes/DATA/mtr_rope_platform_doors');assets=root/'train-pack/assets'
d=json.loads((assets/'mtr/mtr_custom_resources.json').read_text());cars={v['id']:v for v in d['vehicles']};forms={f['prefix']:f for f in d['train_formations']}
oldpack=Path('/Users/yuer/Library/Mobile Documents/com~apple~CloudDocs/versions/1.20.4-Fabric-MTR/resourcepacks/Kintetsu_Trains_MTR4.zip')
with zipfile.ZipFile(oldpack) as z:
 old=json.loads(z.read('assets/mtr/mtr_custom_resources.json'))
 assert all(cars[v['id']]==v for v in old['vehicles'])
 assert all(forms[f['prefix']]==f for f in old['train_formations'])
from generate_1026_variants import SETS
for code,(numbers,roles,_) in SETS.items():
 ids=[f'kintetsu_1026_{code}_{n}' for n in numbers]
 for idx,(number,role) in enumerate(zip(numbers,roles)):
  v=cars[ids[idx]];ref=v['models'][0]; resolve=lambda s: assets/s.replace(':','/',1)
  m=json.loads(resolve(ref['modelResource']).read_text());p=json.loads(resolve(ref['modelPropertiesResource']).read_text())
  assert v['length']==20 and Image.open(resolve(ref['textureResource'])).size==(1024,1024)
  assert sum(e['name'].startswith('doorway_') for e in m['elements'])==8
  assert sum('doorZMultiplier' in part for part in p['parts'])==32
  assert sum(e['to'][1]==68 for e in m['elements'])==(4 if number in (1096,1097,1099) else 2 if role in ('cab_1','trailer_m') else 0)
  names=[e['name'] for e in m['elements']]
  assert names.count('next_station_lcd' if code=='vl35' else 'next_station_led')==4
  assert [i['id'] for i in forms[v['id']]['items']]==ids
  assert [i['whitelisted_cars'] for i in forms[v['id']]['items']]==list(map(str,range(1,len(ids)+1)))
  if code=='vl35':
   displays=[part['displayDefaultText'] for part in p['parts'] if part.get('names') in (['front_dest'],['side_dest'])]
   assert all(s.startswith('vc60:') for s in displays)
  uuids={e['uuid'] for e in m['elements']};assert len(uuids)==len(m['elements'])
  if code in ('vl35','vh26'):assert all(u in uuids for group in m['outliner'] for u in group['children'])
  for e in m['elements']:
   for face in e['faces'].values():assert all(0<=n<=1024 for n in face['uv'])
print('22 new cars: formation, pantographs, doors, four displays/car, 1024 UV and all previous catalog entries verified.')
