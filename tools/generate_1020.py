"""Generate original 1020 and one-man-converted 1021 four-car formations.

Shared 1620 geometry is an approximation for bogies and underfloor equipment.
Original 1020 interiors omit the later scrolling LED display.
"""
import copy
import json

from PIL import Image

from generate_1230 import ASSETS, CATALOG, paint_number, path_for
from generate_1422 import paint_gangways
from generate_5800_sets import save
from train_floors import area, pixel

ROLES = ("cab_1", "trailer", "trailer_m", "cab_2")


def main():
    catalog = json.loads(CATALOG.read_text())
    donors = {v['id']: v for v in catalog['vehicles']}
    vehicles, formations = [], []
    for series in (1020, 1021):
        target = ASSETS / f'kintetsu{series}'
        (target / 'models').mkdir(parents=True, exist_ok=True)
        for n in range(21, 26):
            prefix = f'kintetsu_{series}_vl{n}'
            cars = []
            for role, number, kind in zip(ROLES, (1000+n, 1150+n, 1050+n, 1100+n), ('モ', 'サ', 'モ', 'ク')):
                car = copy.deepcopy(donors[f'kintetsu_1620_{role}'])
                era = 'ワンマン改造後' if series == 1021 else 'ワンマン改造前'
                car.update(id=f'{prefix}_{number}',
                           name=f'近鉄{series}系 VL{n} {era} {kind}{number} ロング',
                           description=f'近鉄 {series}系 VL{n} 4両 {era}・車体/床下/台車は共用モデル近似',
                           tags=[f'family:{prefix}', 'iso_3166:JP', 'doors:4', f'type:{role}'], width=2.8)
                ref = car['models'][0]
                model = json.loads(path_for(ref['modelResource']).read_text())
                image = Image.open(path_for(ref['textureResource'])).convert('RGBA')
                paint_number(model, image, number)
                paint_gangways(model, image, '#828488', '#535559')
                for e in model['elements']:
                    if area(e) == 'floor':
                        a,b,c,d = map(int,e['faces']['up']['uv'])
                        for x in range(a-c):
                            for z in range(b-d):
                                image.putpixel((c+x,d+z),pixel('V',x,z))
                if series == 1020:
                    # Original-era variant has no later scrolling LED panels.
                    model['elements'] = [e for e in model['elements'] if e.get('name') != 'next_station_led']
                    ids = {e['uuid'] for e in model['elements']}
                    for group in model['outliner']:
                        group['children'] = [child for child in group['children'] if child in ids]
                    model['name'] = model['model_identifier'] = f'original_{role}'
                    save(target / 'models' / f'{role}.bbmodel', model)
                    ref['modelResource'] = f'kintetsu1020:models/{role}.bbmodel'
                texture_path = target / 'textures' / f'vl{n}_{number}.png'
                texture_path.parent.mkdir(parents=True,exist_ok=True)
                image.save(texture_path)
                ref['textureResource'] = f'kintetsu{series}:textures/{texture_path.name}'
                cars.append(car)
            vehicles.extend(cars)
            formations.append({'prefix':prefix,'items':[
                {'id':car['id'],'whitelisted_cars':str(i+1)} for i,car in enumerate(cars)]})
    prefixes = ('kintetsu_1020_', 'kintetsu_1021_')
    catalog['vehicles'] = [v for v in catalog['vehicles'] if not v['id'].startswith(prefixes)] + vehicles
    catalog['train_formations'] = [f for f in catalog['train_formations'] if not f['prefix'].startswith(prefixes)] + formations
    save(CATALOG,catalog)
    print('Added 1020/1021 VL21-VL25: 40 vehicles, 10 formations')


if __name__ == '__main__':
    main()
