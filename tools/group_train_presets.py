"""Publish selector groups and fixed formations while retaining every vehicle ID."""
import copy
import uuid
import json
import re
from collections import defaultdict
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / 'train-pack/assets'


def readable_name(name):
    name = re.sub(r'\s*【(?:车头·A端|车头·B端|中间车|重联驾驶室|先頭車・A端|先頭車・B端|中間車|併結用先頭車(?:・[AB]端)?)】$', '', name)
    for japanese, chinese in (('先頭電動車', '动力驾驶车'),
                              ('中間電動車', '中间动力车'),
                              ('先頭付随車', '驾驶拖车'),
                              ('中間付随車', '中间拖车'),
                              ('ロング', '纵排座椅'), ('クロス', '横排座椅'),
                              ('併結用', '重联用'), ('併結', '重联'),
                              ('トイレ付', '带厕所'), ('近鉄', '近铁')):
        name = name.replace(japanese, chinese)
    for symbol, label in (('モ', '动力车 '), ('ク', '驾驶拖车 '), ('サ', '拖车 ')):
        name = re.sub(symbol + r'(?=\d)', label, name)
    name = re.sub(r'\bWC\b', '带厕所', name)
    name = name.replace('带厕所 带厕所', '带厕所')
    for chinese, japanese in (('动力驾驶车', '制御電動車'),
                              ('中间动力车', '中間電動車'),
                              ('驾驶拖车', '制御車'),
                              ('中间拖车', '中間付随車'),
                              ('动力车', '電動車'), ('拖车', '付随車')):
        name = name.replace(chinese, japanese)
    return name


def linked_model(ref):
    namespace, path = ref.split(':')
    source = ASSETS / namespace / path
    target = source.with_name(source.stem + '_joined.bbmodel')
    model = json.loads(source.read_text())
    ends = [e['from'][2] for e in model['elements'] if e['name'] == 'front_dest']
    if not ends:
        raise ValueError(f'Missing cab end: {ref}')
    sign = 1 if ends[0] > 0 else -1
    replacements = {}
    elements = []
    for e in model['elements']:
        lo, hi = e['from'], e['to']
        # Open the centre passage through transverse cab panels. Preserve the
        # roof, floor, side walls and parts outside the driving compartment.
        if (min(sign*lo[2], sign*hi[2]) > 113 and hi[1] > 2 and lo[1] < 31
                and hi[0] > -6 and lo[0] < 6 and hi[2]-lo[2] < 18):
            pieces = []
            for axis, low, high in [(0,lo[0],-6),(0,6,hi[0]),(1,lo[1],2),(1,31,hi[1])]:
                lower, upper = lo.copy(), hi.copy()
                lower[axis], upper[axis] = max(lo[axis],low), min(hi[axis],high)
                if axis == 1:
                    lower[0], upper[0] = max(lo[0],-6), min(hi[0],6)
                if all(a < b for a,b in zip(lower,upper)):
                    part = copy.deepcopy(e)
                    part.update(uuid=str(uuid.uuid5(uuid.NAMESPACE_URL, str((ref,e['uuid'],lower,upper)))), **{'from':lower,'to':upper})
                    pieces.append(part)
            elements.extend(pieces)
            replacements[e['uuid']] = [part['uuid'] for part in pieces]
        else:
            elements.append(e)
    def children(nodes):
        result = []
        for node in nodes:
            if isinstance(node,dict):
                node['children'] = children(node.get('children',[]))
                result.append(node)
            else:
                result.extend(replacements.get(node,[node]))
        return result
    model.update(elements=elements,outliner=children(model['outliner']))
    target.write_text(json.dumps(model,ensure_ascii=False,separators=(',',':')))
    return namespace + ':' + str(target.relative_to(ASSETS / namespace))


def main():
    catalog = json.loads((ASSETS / 'mtr/mtr_custom_resources.json').read_text())
    catalog['vehicles'] = [v for v in catalog['vehicles'] if not v['id'].endswith(('_joined_a','_joined_b'))]
    models = {}
    units = {}
    groups = defaultdict(list)
    for car in catalog['vehicles']:
        car['name'] = readable_name(car['name'])
        group = next(tag[7:] for tag in car['tags'] if tag.startswith('family:'))
        if group == 'kintetsu_5800':
            group += '_cross' if car['id'].endswith('_cross') else '_long'
        if 'vc66_historic_oshawott' in car['id']:
            group = 'kintetsu_1259_vc66_historic_oshawott'
        groups[group].append(car)

    formations = {row['prefix']: row for row in catalog['train_formations'] if not row['prefix'].endswith('_coupled')}
    output = {'vehicles': {}, 'train_formations': []}
    for group, cars in groups.items():
        by_id = {car['id']: car for car in cars}
        if group.startswith('kintetsu_5800_'):
            suffix = '_cross' if group.endswith('_cross') else ''
            ids = [f'kintetsu_5800_{role}{suffix}' for role in
                   ('cab_a', 'trailer_wc', 'motor', 'trailer', 'motor', 'cab_b')]
        elif group in formations:
            ids = [item['id'] for item in formations[group]['items']]
        else:
            # Existing two-car sets include separate coupled-cab choices.
            front = next((car['id'] for car in cars if car['id'].endswith('_cab_1')), None)
            rear = next((car['id'] for car in cars if car['id'].endswith('_cab_2')), None)
            if front is not None and rear is not None:
                ids = [front, rear]
            else:
                source = next(row for key, row in formations.items()
                              if key.startswith(group + '_')
                              and all(item['id'] in by_id for item in row['items']))
                ids = [item['id'] for item in source['items']]
        fixed_only = formations.get(group, {}).get('fixed_only', False)
        assert len(ids) in ((1, 2, 4, 6) if fixed_only else (2, 4, 6)), (group, ids)
        assert all(car_id in by_id for car_id in ids), group
        output['train_formations'].append({'prefix': group, 'items': [
            {'id': car_id, 'whitelisted_cars': str(index + 1)}
            for index, car_id in enumerate(ids)]})
        links = []
        for end, idx in ([] if fixed_only else [('a',0),('b',-1)]):
            link = next((v for v in cars if re.search('_link_'+end+'(?:_cross)?$',v['id'])),None)
            if link is None:
                link = copy.deepcopy(by_id[ids[idx]])
                link['id'] += '_joined_' + end
                link['hasGangway1'] = link['hasGangway2'] = True
                body = link['models'][0]
                ref = body['modelResource']
                if ref not in models:
                    models[ref] = linked_model(ref)
                body['modelResource'] = models[ref]
                catalog['vehicles'].append(link)
                cars.append(link)
            links.append(link['id'])
        if fixed_only:
            output['train_formations'][-1]['fixed_only'] = True
        else:
            units[group] = (ids,links)
        for car in cars:
            car_id = car['id']
            if car_id == ids[0]:
                kind, shape, order = 'cab_1', 'FRONT', 0
            elif car_id == ids[-1]:
                kind, shape, order = 'cab_2', 'REAR', 99
            elif car_id in links:
                kind, shape, order = 'cab_3', 'DOUBLE', 98
            else:
                kind, shape = 'trailer', 'TRAILER'
                order = ids.index(car_id) if car_id in ids else 97
            label = str(order + 1) if shape == 'TRAILER' else ''
            role_label = {'FRONT': '先頭車・A端', 'REAR': '先頭車・B端',
                          'TRAILER': '中間車', 'DOUBLE': '併結用先頭車'}[shape]
            if car_id in links:
                role_label += '・' + ('A端' if car_id == links[0] else 'B端')
            car['name'] += f' 【{role_label}】'
            output['vehicles'][car_id] = dict(prefix=group, type=kind, shape=shape,
                                              label=label, order=order)

    vc_units = ("kintetsu_1220_vc21", "kintetsu_1220_vc22", "kintetsu_1220_vc23")
    for group, unit in units.items():
        combinations = [[unit,unit]]
        if len(unit[0]) == 2:
            combinations += [[unit]*3,[unit]*4]
        else:
            combinations += [[unit,units['kintetsu_1252_ve58']]]
        if group == vc_units[0] and all(key in units for key in vc_units):
            combinations.append([units[key] for key in vc_units])
        for sets in combinations:
            sequence = []
            for i,(base,ends) in enumerate(sets):
                cars = base.copy()
                if i:
                    cars[0] = ends[0]
                if i+1 < len(sets):
                    cars[-1] = ends[1]
                sequence.extend(cars)
            layout = '+'.join(str(len(base)) for base,_ in sets)
            if group == vc_units[0] and len(sets) == 3 and sets[1] != unit:
                layout = 'VC21+VC22+VC23'
            prefix = group + '_' + layout.replace('+','x') + '_coupled'
            output['train_formations'].append(dict(prefix=prefix,items=[
                dict(id=id,whitelisted_cars=str(i+1)) for i,id in enumerate(sequence)]))
    destination = ASSETS / 'mtr/rope_train_presets.json'
    destination.write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n')
    # FangSu reads formation rules from the standard MTR catalog.
    formations.update({row['prefix']: row for row in output['train_formations']})
    catalog['train_formations'] = list(formations.values())
    (ASSETS / 'mtr/mtr_custom_resources.json').write_text(
        json.dumps(catalog, ensure_ascii=False, separators=(',', ':')))
    print(f"Selector groups: {len(groups)}, vehicles: {len(output['vehicles'])}")


if __name__ == '__main__':
    main()
