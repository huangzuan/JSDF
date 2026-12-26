"""VW35 renewed 1435 series, sharing the existing four-door LCD train rig."""
import copy
import json
from PIL import Image
from generate_1230 import ASSETS, CATALOG, paint_number, path_for
from generate_1422 import paint_gangways
from generate_5800_sets import save
from train_floors import area, pixel

DONOR = 'kintetsu_1430_vw32'
PREFIX = 'kintetsu_1435_vw35'
TARGET = ASSETS / 'kintetsu1435'


def main():
    catalog = json.loads(CATALOG.read_text())
    originals = {v['id']:v for v in catalog['vehicles']}
    (TARGET / 'textures').mkdir(parents=True,exist_ok=True)
    additions = []
    for role in ('cab_1','cab_2','link_a','link_b'):
        number = 1435 if role in ('cab_1','link_a') else 1535
        car = copy.deepcopy(originals[f'{DONOR}_{role}'])
        car.update(id=f'{PREFIX}_{role}',
                   name=f'近鉄1435系 VW35 A更新 LCD {"モ" if number==1435 else "ク"}{number} ロング'+(' 併結' if role.startswith('link') else ''),
                   description='近鉄1435系 VW35 A更新・灰幌・A床・車内LCD（床下・台車は共用モデル近似）',
                   tags=[t.replace(DONOR,PREFIX) for t in car['tags']],width=2.8)
        ref = car['models'][0]
        model = json.loads(path_for(ref['modelResource']).read_text())
        with Image.open(path_for(ref['textureResource'])) as source:
            texture = source.convert('RGBA')
        paint_number(model,texture,number)
        paint_gangways(model,texture)
        for element in model['elements']:
            if area(element)=='floor':
                a,b,c,d=map(int,element['faces']['up']['uv'])
                for x in range(a-c):
                    for z in range(b-d):
                        texture.putpixel((c+x,d+z),pixel('A',x,z))
        texture.save(TARGET / 'textures' / f'{role}.png')
        ref['textureResource']=f'kintetsu1435:textures/{role}.png'
        additions.append(car)
    formations=[]
    for original in catalog['train_formations']:
        if original['prefix'].startswith(DONOR+'_'):
            formation=copy.deepcopy(original)
            formation['prefix']=formation['prefix'].replace(DONOR,PREFIX)
            for item in formation['items']:
                item['id']=item['id'].replace(DONOR,PREFIX)
            formations.append(formation)
    assert len(formations)==4
    catalog['vehicles']=[v for v in catalog['vehicles'] if not v['id'].startswith(PREFIX+'_')]+additions
    catalog['train_formations']=[f for f in catalog['train_formations'] if not f['prefix'].startswith(PREFIX+'_')]+formations
    save(CATALOG,catalog)
    print('1435 VW35: 1435/1535, standard and coupled models; 4 formation definitions')


if __name__=='__main__':
    main()
