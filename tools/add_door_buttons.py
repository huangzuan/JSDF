"""Decorative exterior door switches for confirmed fleet configurations."""
import base64
import json
from PIL import Image, ImageDraw
from generate_1230 import ASSETS, CATALOG, path_for
from generate_1430 import Atlas, decal
from generate_5800_sets import save, mark

SUPPORTED = ('kintetsu_1233_ve37_', 'kintetsu_1253_vc57_',
             'kintetsu_1252_ve52_', 'kintetsu_1026_vl35_')


def apply_buttons(prefixes=SUPPORTED):
    catalog = json.loads(CATALOG.read_text())
    updated = 0
    for vehicle in catalog['vehicles']:
        if not vehicle['id'].startswith(prefixes):
            continue
        reference = vehicle['models'][0]
        model_path = path_for(reference['modelResource'])
        model = json.loads(model_path.read_text())
        # Deterministic UUIDs make repeated generation safe.
        marker = 'door_switches_single_jamb_v3'
        if model.get(marker):
            continue
        if model.get('door_switches_single_jamb_v2'):
            from uuid import uuid5, NAMESPACE_URL
            switches = {
                str(uuid5(NAMESPACE_URL, f"kintetsu1430/{vehicle['id']}/inside-switch/{face}/{door}"))
                for face in ('east', 'west') for door in range(4)
            }
            for element in model['elements']:
                if element['uuid'] in switches:
                    side = 1 if element['from'][0] > 0 else -1
                    element['from'][2] += side * 2
                    element['to'][2] += side * 2
                    element['from'][1] = 19
                    element['to'][1] = 24
            model[marker] = True
            save(model_path, model)
            updated += 1
            continue
        texture = Image.open(path_for(reference['textureResource'])).convert('RGBA')
        # Remove the earlier flat switches and their small yellow inserts.
        # These bounds select only the two exterior jambs at each doorway.
        if vehicle['id'].startswith(SUPPORTED):
            removed = set()
            for element in model['elements']:
                x, y, z = element['from']
                far_x, top, far_z = element['to']
                if (element['name'] == 'shell'
                        and max(abs(x), abs(far_x)) > 21
                        and (y, top) in ((14, 17), (15, 16))
                        and far_z - z <= 1.6):
                    removed.add(element['uuid'])
            model['elements'] = [e for e in model['elements'] if e['uuid'] not in removed]
            for group in model['outliner']:
                group['children'] = [u for u in group['children'] if u not in removed]
        atlas = Atlas(model, texture)
        graphic = Image.new('RGBA', (12, 24), '#333b3c')
        draw = ImageDraw.Draw(graphic)
        draw.rounded_rectangle((1, 1, 10, 22), radius=2, outline='#b1b3a9')
        draw.ellipse((2, 6, 9, 13), fill='#ebc14c', outline='#faf1b2')
        uv = atlas.add(graphic)
        inside = Image.new('RGBA', (24, 52), '#d4d2c9')
        pen = ImageDraw.Draw(inside)
        pen.rounded_rectangle((1, 1, 22, 50), radius=3, outline='#707878', width=2)
        for y, color, label in ((9, '#e5c04b', '開'), (33, '#869fa1', '閉')):
            pen.ellipse((5, y, 18, y + 13), fill=color, outline='#414b4c')
            mark(inside, (7, y + 2, 10, 9), label, '#233235')
        inside_uv = atlas.add(inside)
        for side, face in ((1, 'east'), (-1, 'west')):
            for door in range(4):
                doorway = next(element for element in model['elements']
                               if element['name'] == f"doorway_{'r' if side == 1 else 'l'}{door}")
                # Exterior left, interior right when viewed from the respective side.
                z = doorway['from'][2] - 2 if side == 1 else doorway['to'][2] + 1
                x = side * 22.5
                decal(model, 'shell', f"{vehicle['id']}/single-switch/{face}/{door}",
                      [x, 14, z], [x, 17, z + 1.5], face, uv)
                x = side * 16.7
                inner_z = z - side * 2
                inner_face = 'west' if side == 1 else 'east'
                decal(model, 'inside', f"{vehicle['id']}/inside-switch/{face}/{door}",
                      [x, 19, inner_z - .4], [x, 24, inner_z + 1.9], inner_face, inside_uv)
        texture_path = model_path.parent.parent / 'textures' / (model_path.stem + '_buttons.png')
        texture.save(texture_path)
        namespace = reference['textureResource'].split(':')[0]
        reference['textureResource'] = f'{namespace}:textures/{texture_path.name}'
        model['textures'][0].update(
            name=texture_path.name,
            source='data:image/png;base64,' + base64.b64encode(texture_path.read_bytes()).decode())
        model[marker] = True
        save(model_path, model)
        updated += 1
    save(CATALOG, catalog)
    print(f'Door switches added to {updated} vehicle models.')


if __name__ == '__main__':
    apply_buttons()
