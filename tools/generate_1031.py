"""Generate the four-car 1031 series VL31-VL34 sets."""
import copy
import json
import math
from uuid import NAMESPACE_URL, uuid5
from PIL import Image

from generate_1230 import ASSETS, CATALOG, paint_number, path_for
from generate_1422 import paint_gangways
from generate_5800_sets import save
from train_floors import area, pixel
from generate_1430 import Atlas

TARGET = ASSETS / "kintetsu1031"
SETS = {
    "vl31": [1031, 1181, 1081, 1131],
    "vl32": [1032, 1182, 1082, 1132],
    "vl33": [1033, 1183, 1083, 1133],
    "vl34": [1034, 1184, 1084, 1134],
}
ROLES = ("cab_1", "trailer", "trailer_m", "cab_2")


def make_single_arm_model(template_name, output_name, pantograph_side):
    """Replace only the roof collector with an articulated single-arm frame."""
    model = json.loads(path_for(f"kintetsu1620:models/{template_name}.bbmodel").read_text())
    replace_collector(model, template_name, pantograph_side, expected=30)
    model["name"] = model["model_identifier"] = f"{template_name}_single_arm"
    destination = TARGET / "models" / output_name
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(model, ensure_ascii=False, indent=2) + "\n")
    return f"kintetsu1031:models/{output_name}"


def replace_collector(model, template_name, pantograph_side, expected=None):
    def collector(element):
        z0, z1 = sorted((element["from"][2], element["to"][2]))
        in_pan = (z0 >= 98 and z1 <= 122) if pantograph_side > 0 else (z0 >= -122 and z1 <= -98)
        return element['name'] == 'shell' and element['from'][1] >= 44 and in_pan
    old = [e for e in model['elements'] if collector(e)]
    assert old and (expected is None or len(old) == expected), (template_name, len(old))
    model['elements'] = [e for e in model['elements'] if not collector(e)]
    metal = old[0]
    dark = next(e for e in old if e.get('rotation'))
    added = []
    def box(key, low, high, source=metal):
        element = copy.deepcopy(source)
        element.pop('rotation', None)
        suffix = key if expected == 30 else f'{pantograph_side}/{key}'
        element.update(uuid=str(uuid5(NAMESPACE_URL, f'1031/{template_name}/single/{suffix}')),
                       origin=[0, 0, 0], **{'from': low, 'to': high})
        added.append(element)
        return element
    def beam(key, x, y0, z0, y1, z1, thickness):
        length = math.hypot(y1-y0, z1-z0)
        element = box(key, [x-thickness/2,y0,z0-thickness/2],
                      [x+thickness/2,y0+length,z0+thickness/2], dark)
        element.update(origin=[x,y0,z0], rotation=[math.degrees(math.atan2(z1-z0, y1-y0)),0,0])
    side = pantograph_side
    for x in (-7,7):
        box(f'base-{x}', [x-1,44,side*110-10], [x+1,46,side*110+10])
        for z in (103,117):
            box(f'insulator-{x}-{z}', [x-1,46,side*z-1], [x+1,49,side*z+1], dark)
    box('base-frame', [-8,49,side*110-8], [8,50,side*110+8])
    beam('lower-arm',0,50,side*118,59,side*102,1.8)
    box('elbow',[-4.7,58.3,side*102-.7],[4.7,59.7,side*102+.7])
    for x in (-4,4):
        beam(f'upper-arm-{x}',x,59,side*102,66,side*110,0.8)
    box('top-crossbar',[-6,66,side*110-1],[6,67,side*110+1])
    for z in (-1.5,1.5):
        box(f'contact-strip-{z}',[-16,67,side*110+z-.45],[16,68,side*110+z+.45],dark)
    model['elements'].extend(added)
    ids = {element["uuid"] for element in model['elements']}
    for group in model.get("outliner", []):
        group["children"] = [child for child in group.get("children", []) if child in ids]
        if group['name'] == 'shell':
            group['children'].extend(e['uuid'] for e in added)


def led_headlights(model, texture):
    """Give each existing lamp four white LED optics and a fixed dark backing."""
    atlas = Atlas(model, texture)
    off_uv = atlas.add(Image.new('RGBA',(4,4),'#64747b'))
    on_uv = atlas.add(Image.new('RGBA',(4,4),'#f2fbff'))
    additions = []
    lamps = [e for e in model['elements'] if e['name'] == 'headlamp']
    assert len(lamps) == 2
    for lamp in lamps:
        lamp['name'] = 'shell'
        for face in lamp['faces'].values():
            face['uv'] = off_uv[:]
        side = -1 if lamp['from'][2] < 0 else 1
        face = 'north' if side < 0 else 'south'
        z = lamp['from'][2]-.03 if side < 0 else lamp['to'][2]+.03
        for row in range(2):
            for col in range(2):
                x = lamp['from'][0]+.45+col*1.8
                y = lamp['from'][1]+.45+row*1.8
                optic = {'name':'headlamp','type':'cube',
                         'uuid':str(uuid5(NAMESPACE_URL,f"1031/vl34/{lamp['uuid']}/{row}/{col}")),
                         'from':[x,y,z], 'to':[x+1.3,y+1.3,z], 'origin':[0,0,0],
                         'box_uv':False,'autouv':0,'uv_offset':[0,0],
                         'faces':{face:{'uv':on_uv[:],'texture':0}}}
                additions.append(optic)
    model['elements'].extend(additions)
    ids = {element['uuid'] for element in model['elements']}
    for group in model['outliner']:
        group['children'] = [child for child in group['children'] if child in ids]
        if group['name'] == 'headlamp':
            group['children'] = [e['uuid'] for e in additions]
        elif group['name'] == 'shell':
            group['children'].extend(e['uuid'] for e in lamps)


def make_car(template, code, number, role, model_overrides=None):
    car = copy.deepcopy(template)
    kind = "モ" if role == "trailer_m" else "ク" if role == "cab_2" else "サ" if role == "trailer" else "モ"
    prefix = f"kintetsu_1031_{code}"
    car.update(
        id=f"{prefix}_{number}",
        name=f"近鉄1031系 {code.upper()} {kind}{number} ロング",
        description=f"近鉄 奈良線・京都線・橿原線・生駒線 1031系 {code.upper()} 4両 車内スクロールLED",
        tags=[f"family:{prefix}", "iso_3166:JP", "doors:4", f"type:{role}"],
        width=2.8,
    )
    ref = car["models"][0]
    model_resource = (model_overrides or {}).get(role, ref["modelResource"])
    ref["modelResource"] = model_resource
    model = json.loads(path_for(model_resource).read_text())
    texture = Image.open(path_for(ref["textureResource"])).convert("RGBA")
    paint_number(model, texture, number)
    if code == 'vl34':
        paint_gangways(model, texture, '#ae3046', '#71182b')
    else:
        paint_gangways(model, texture, "#828488", "#535559")
    if code == 'vl34' and role in ('cab_1', 'cab_2'):
        led_headlights(model, texture)
        model_path = TARGET / 'models' / f'vl34_{role}_led.bbmodel'
        model_path.parent.mkdir(parents=True, exist_ok=True)
        save(model_path, model)
        ref['modelResource'] = f'kintetsu1031:models/{model_path.name}'
    for part in model["elements"]:
        if area(part) == "floor":
            a, b, c, d = map(int, part["faces"]["up"]["uv"])
            for x in range(a - c):
                for z in range(b - d):
                    texture.putpixel((c + x, d + z), pixel("S", x, z))
    path = TARGET / "textures" / f"{code}_{number}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    texture.save(path)
    ref["textureResource"] = f"kintetsu1031:textures/{path.name}"
    return car


def main():
    catalog = json.loads(CATALOG.read_text())
    originals = {v["id"]: v for v in catalog["vehicles"]}
    additions = []
    formations = []
    for code, numbers in SETS.items():
        overrides = {}
        if code == "vl32":
            overrides = {
                "cab_1": make_single_arm_model("cab_a", "cab_a_single_arm.bbmodel", 1),
                "trailer_m": make_single_arm_model("motor", "motor_single_arm.bbmodel", -1),
            }
        cars = [make_car(originals[f"kintetsu_1620_{role}"], code, number, role, overrides)
                for number, role in zip(numbers, ROLES)]
        items = [{"id": car["id"], "whitelisted_cars": str(i + 1)}
                 for i, car in enumerate(cars)]
        formations.append({"prefix": f"kintetsu_1031_{code}", "items": items})
        additions.extend(cars)
    prefixes = tuple(f"kintetsu_1031_{code}" for code in SETS)
    catalog["vehicles"] = [v for v in catalog["vehicles"]
                            if not v["id"].startswith(prefixes)] + additions
    catalog["train_formations"] = [f for f in catalog["train_formations"]
                                   if not f["prefix"].startswith(prefixes)] + formations
    save(CATALOG, catalog)
    print("Added VL31-VL34, 16 cars and 4 fixed four-car formations")


if __name__ == "__main__":
    main()
