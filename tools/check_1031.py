"""Regression checks for VL32 roof replacement and VL34 lighting."""
import json
import math

from PIL import Image

from generate_1230 import CATALOG, path_for


def main():
    catalog = json.loads(CATALOG.read_text())
    cars = {car['id']: car for car in catalog['vehicles']}
    for number, donor, side in ((1032, 'cab_a', 1), (1082, 'motor', -1)):
        original = json.loads(path_for(f'kintetsu1620:models/{donor}.bbmodel').read_text())
        ref = cars[f'kintetsu_1031_vl32_{number}']['models'][0]
        model = json.loads(path_for(ref['modelResource']).read_text())
        by_id = {element['uuid']: element for element in model['elements']}
        for element in original['elements']:
            z0, z1 = sorted((element['from'][2], element['to'][2]))
            roof_collector = (element['name'] == 'shell' and element['from'][1] >= 44
                              and side*110-12 <= z0 <= z1 <= side*110+12)
            if roof_collector:
                assert element['uuid'] not in by_id
            else:
                assert by_id.get(element['uuid']) == element, (number, element['uuid'])
        assert sum(e['name'] == 'next_station_led' for e in model['elements']) == 4
        arms = [e for e in model['elements'] if e.get('rotation') and e['from'][1] >= 50]
        assert len(arms) == 3
        for arm in arms:
            length = arm['to'][1] - arm['from'][1]
            angle = math.radians(arm['rotation'][0])
            y = arm['from'][1] + length * math.cos(angle)
            z = arm['origin'][2] + length * math.sin(angle)
            expected = (59, side*102) if arm['from'][1] == 50 else (66, side*110)
            assert math.isclose(y, expected[0]) and math.isclose(z, expected[1])
        assert len({e['uuid'] for e in model['elements']}) == len(model['elements'])
        children = [child for group in model['outliner'] for child in group['children']]
        assert set(children) == set(by_id)
        assert len(children) == len(set(children))
        print(f'VL32 {number}: all original non-collector elements restored, 4 LED panels, single lower arm and upper fork')

    for number in (1034, 1134):
        ref = cars[f'kintetsu_1031_vl34_{number}']['models'][0]
        model = json.loads(path_for(ref['modelResource']).read_text())
        lights = [e for e in model['elements'] if e['name'] == 'headlamp']
        assert len(lights) == 8
        assert sum(e['name'] == 'next_station_led' for e in model['elements']) == 4
        image = Image.open(path_for(ref['textureResource'])).convert('RGBA')
        for light in lights:
            face = next(iter(light['faces'].values()))
            a,b,c,d = face['uv']
            assert image.getpixel((int((a+c)/2), int((b+d)/2)))[:3] == (242,251,255)
        properties = json.loads(path_for(ref['modelPropertiesResource']).read_text())
        condition = 'ON_ROUTE_FORWARDS' if number == 1034 else 'ON_ROUTE_BACKWARDS'
        assert any('headlamp' in part['names'] and part['condition'] == condition
                   and part['renderStage'] == 'ALWAYS_ON_LIGHT' for part in properties['parts'])
        children = [child for group in model['outliner'] for child in group['children']]
        assert len(children) == len(set(children))
        assert set(children) == {e['uuid'] for e in model['elements']}
        print(f'VL34 {number}: 8 white LED optics, direction-controlled lighting, complete part groups')


if __name__ == '__main__':
    main()
