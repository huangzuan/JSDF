from pathlib import Path
from zipfile import ZipFile
import json,sys
with ZipFile(sys.argv[1]) as jar:
 assert jar.testzip() is None
 root='assets/mtr_rope_platform_doors/'
 items={Path(path).stem for path in jar.namelist() if path.startswith(root+'models/item/') and path.endswith('.json')}
 assert len(items)==48,len(items)
 for lang in ['zh_cn','zh_tw','zh_hk','ja_jp','en_us']:
  translations=json.loads(jar.read(root+'lang/'+lang+'.json'))
  assert len({translations['item.mtr_rope_platform_doors.'+name] for name in items})==48
 for name in items:
  model=json.loads(jar.read(root+'models/item/'+name+'.json'))
  if 'elements' not in model:
   model=json.loads(jar.read(root+'models/'+model['parent'].split(':')[1]+'.json'))
  assert any(face.get('tintindex')==0 for element in model['elements'] for face in element['faces'].values())
 print('48 item models and 5 locales verified')
