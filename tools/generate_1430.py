"""Build the two distinct 1430 series configurations from existing train rigs."""

import base64
import copy
import json
from random import Random
from uuid import NAMESPACE_URL, uuid5

from PIL import Image, ImageDraw

from generate_1230 import ASSETS, CATALOG, paint_number, path_for
from generate_5800_sets import mark, save
from train_floors import area, pixel


TARGET = ASSETS / "kintetsu1430"
ROLES = {"cab_1": True, "cab_2": False, "link_a": True, "link_b": False}
DONORS = {"vw31": "kintetsu_1440_vw40", "vw32": "kintetsu_1230_vc31"}
LABELS = {"vw31": "高安まなびやま", "vw32": "A更新 LCD"}
COLORS = {
    "blue": ("#e3eff4", "#235eaa", "#3f9bbb", "#6bc0cd", "#94b9d1"),
    "orange": ("#fbecd9", "#e67f37", "#f3b660", "#b46b49", "#9fa453"),
    "green": ("#e5eee2", "#316d49", "#559c46", "#91b564", "#438882"),
    "pink": ("#fae6e6", "#d06b8b", "#ea9bb7", "#eeaa70", "#b77479"),
}


def mosaic(theme):
    background, dark, mid, light, accent = COLORS[theme]
    panel = Image.new("RGBA", (138, 102), background)
    draw = ImageDraw.Draw(panel)
    rng = Random(theme)
    colors = (dark, mid, light, accent)
    for row in range(4):
        for col in range(12):
            x = 5 + col*11
            y = 9 + row*12
            color = rng.choice(colors)
            if (row+col) % 7 == 0:
                draw.ellipse((x, y, x+8, y+8), fill=color)
            elif (row+col) % 5 == 0:
                draw.polygon([(x, y+9), (x+9, y), (x+9, y+9)], fill=color)
            else:
                draw.rectangle((x, y, x+9, y+9), fill=color)
                draw.polygon([(x, y+9), (x+4, y+4), (x+9, y+9)], fill=light)
                if col % 3 == 0:
                    draw.point((x+7, y+2), fill="#fffae7")

    hill = Image.new("1", panel.size)
    ImageDraw.Draw(hill).pieslice((10, 57, 128, 137), 180, 360, fill=1)
    tiles = Image.new("RGBA", panel.size)
    brush = ImageDraw.Draw(tiles)
    for x in range(0, 138, 11):
        for y in range(55, 102, 11):
            brush.rectangle((x, y, x+9, y+9), fill=rng.choice(colors))
    panel.paste(tiles, mask=hill)
    draw.rounded_rectangle((34, 74, 104, 92), radius=3, fill=dark)
    mark(panel, (40, 78, 58, 10), "高安まなびやま", "#fffaf0")
    return panel


class Atlas:
    """Allocate decal pixels without touching existing model faces."""

    def __init__(self, model, texture):
        self.texture = texture
        self.used = Image.new("1", texture.size)
        self.occupancy = ImageDraw.Draw(self.used)
        for element in model["elements"]:
            for face in element["faces"].values():
                a, b, c, d = map(int, face["uv"])
                self.occupancy.rectangle((min(a, c), min(b, d), max(a, c), max(b, d)), fill=1)

    def add(self, graphic):
        width, height = graphic.size
        for y in range(600, self.texture.height-height-2, 4):
            for x in range(0, self.texture.width-width-2, 4):
                envelope = (x, y, x+width+2, y+height+2)
                if self.used.crop(envelope).getbbox() is not None:
                    continue
                self.occupancy.rectangle(envelope, fill=1)
                self.texture.paste(graphic, (x+1, y+1))
                return [x+1, y+1, x+1+width, y+1+height]
        raise ValueError("No room for 1430 decal in the 1024 atlas")


def decal(model, group, key, start, end, face, uv):
    uuid = str(uuid5(NAMESPACE_URL, f"kintetsu1430/{key}"))
    model["elements"].append({
        "name": group, "type": "cube", "uuid": uuid, "origin": [0, 0, 0],
        "from": start, "to": end, "box_uv": False, "autouv": 0, "uv_offset": [0, 0],
        "faces": {face: {"uv": uv, "texture": 0}},
    })
    next(entry for entry in model["outliner"] if entry["name"] == group)["children"].append(uuid)


def board(width, height, title):
    image = Image.new("RGBA", (width, height), "#e7c778")
    pen = ImageDraw.Draw(image)
    pen.rectangle((2, 2, width-3, height-3), fill="#285747")
    pen.line((5, height-6, width//3, height//2, width//2, height-6), fill="#accd94", width=2)
    mark(image, (width//2, 5, width//2-4, max(3, height//3)), title, "#f6f6da")
    return image


def front_headmark(model, atlas, motor, key):
    graphic = Image.new("RGBA", (36, 36))
    pen = ImageDraw.Draw(graphic)
    pen.ellipse((0, 0, 35, 35), fill="#4eadd0", outline="#f4f1e4")
    pen.ellipse((3, 3, 32, 32), fill="#f8efda")
    pen.polygon([(7, 24), (17, 11), (22, 18), (26, 14), (30, 24)],
                fill="#6baf6c" if motor else "#79b5cf")
    mark(graphic, (9, 25, 18, 5), "高安山", "#2e6370")
    front = next(e for e in model["elements"] if e["name"] == "front_dest")
    z = front["from"][2]
    face = "north" if z < 0 else "south"
    x = -14 if z < 0 else 14
    decal(model, "shell", f"{key}/headmark", [x-2,9,z], [x+2,13,z], face, atlas.add(graphic))


def configure_vw31(model, texture, motor, key):
    led_housing_uv = {(199, 510), (244, 510), (283, 510), (322, 510)}
    model["elements"] = [e for e in model["elements"] if e["name"] != "next_station_led"
                         and not (e["name"] == "inside" and tuple(e["uv_offset"]) in led_housing_uv)]
    model["outliner"] = [g for g in model["outliner"] if g["name"] != "next_station_led"]
    for element in model["elements"]:
        if area(element) == "floor":
            a, b, c, d = map(int, element["faces"]["up"]["uv"])
            for x in range(a-c):
                for z in range(b-d):
                    texture.putpixel((c+x, d+z), pixel("S", x, z))

    atlas = Atlas(model, texture)
    if key.startswith("cab_"):
        front_headmark(model, atlas, motor, key)
    themes = ((-72, "pink"), (72, "green")) if motor else ((-72, "orange"), (72, "blue"))
    for center, theme in themes:
        uv = atlas.add(mosaic(theme))
        for side, face in ((1, "east"), (-1, "west")):
            x = side*22.06
            decal(model, "shell", f"{key}/wrap/{center}/{face}", [x, .5, center-23],
                  [x, 34.5, center+23], face, uv)

    label = "高安山の自然" if motor else "高安山の歴史"
    upper = atlas.add(board(108, 22, label))
    lower = atlas.add(board(36, 42, "高安山"))
    for side_code, sign, interior_face in (("r", 1, "west"), ("l", -1, "east")):
        for index, center in enumerate((-108, -36, 36, 108)):
            x = sign*17.65
            decal(model, "inside", f"{key}/board/{side_code}{index}", [x, 32.5, center-9],
                  [x, 36.0, center+9], interior_face, upper)
            for direction, lo, hi in (("minus", center-11, center-1), ("plus", center+1, center+11)):
                group = f"door_{direction}_{side_code}{index}"
                x = sign*19.48
                decal(model, group, f"{key}/door/{group}", [x, 2, lo], [x, 14, hi], interior_face, lower)


def update_vw32_front(model, atlas, key):
    """Use the lower combination lamps and upper marker housings of the A update."""
    headlamps = [e for e in model["elements"] if e["name"] == "headlamp"]
    lower_lamps = [e for e in model["elements"] if e["name"] == "taillamp"]
    if not headlamps or not lower_lamps:
        return
    model["elements"] = [e for e in model["elements"] if e["name"] not in ("headlamp", "taillamp")]
    marker = Image.new("RGBA", (24, 24), "#e6e4db")
    draw = ImageDraw.Draw(marker)
    draw.ellipse((1, 1, 22, 22), fill="#d1d1c8", outline="#4b4a49")
    draw.rectangle((8, 9, 15, 14), fill="#66543a")
    marker_uv = atlas.add(marker)
    for index, element in enumerate(headlamps):
        x, y, near = element["from"]
        far_x, top, far = element["to"]
        z = min(near, far) - .05 if near < 0 else max(near, far) + .05
        face = "north" if z < 0 else "south"
        decal(model, "shell", f"{key}/marker/{index}", [x,y,z], [far_x,top,z], face, marker_uv)
    for index, element in enumerate(lower_lamps):
        x, y, near = element["from"]
        far_x, top, far = element["to"]
        z = min(near, far) - .06 if near < 0 else max(near, far) + .06
        face = "north" if z < 0 else "south"
        for group, color, offset in (("shell", "#62675c", 0), ("headlamp", "#fff8e1", .01),
                                     ("taillamp", "#f2433e", .02)):
            casing = Image.new("RGBA", (48, 17), "#dfdad0")
            draw = ImageDraw.Draw(casing)
            draw.rounded_rectangle((3, 4, 44, 12), radius=2, fill="#303132")
            for bulb in range(8):
                inner = (bulb >= 4) == ((x < 0) == (face == "north"))
                active = group == "headlamp" and inner or group == "taillamp" and not inner
                draw.ellipse((5+bulb*5, 6, 8+bulb*5, 10),
                             fill=color if active else "#62675c")
            plane = z - offset if z < 0 else z + offset
            decal(model, group, f"{key}/lamp/{index}/{group}", [x,y,plane],
                  [far_x,top,plane], face, atlas.add(casing))


def paint_siv(model, atlas, key):
    """Represent the replaced auxiliary cabinet on the Tc underframe."""
    cabinet = next(e for e in model["elements"] if e["name"] == "shell"
                   and e["from"] == [-16, -12, -41] and e["to"] == [16, -2, -13])
    z_min, z_max = cabinet["from"][2]+1, cabinet["to"][2]-1
    graphic = Image.new("RGBA", (84, 23), "#434749")
    pen = ImageDraw.Draw(graphic)
    pen.rectangle((1, 1, 82, 21), outline="#858987")
    for x in range(4, 27, 3):
        pen.line((x, 4, x, 18), fill="#252b2b", width=1)
    pen.rectangle((32, 3, 79, 19), outline="#686f6d")
    mark(graphic, (49, 8, 17, 6), "SIV", "#d8ded9")
    uv = atlas.add(graphic)
    for side, face in ((1, "east"), (-1, "west")):
        x = side*17.05
        decal(model, "shell", f"{key}/siv/{face}", [x, -11, z_min], [x, -4, z_max], face, uv)


def make_vehicle(template, donor_prefix, code, role, motor):
    prefix = f"kintetsu_1430_{code}"
    vehicle = copy.deepcopy(template)
    number = (1400 if motor else 1500) + int(code[2:])
    name = f"近鉄1430系 {code.upper()} {LABELS[code]} {'モ' if motor else 'ク'}{number} ロング"
    vehicle.update(id=f"{prefix}_{role}", name=name + (" 併結" if role.startswith("link_") else ""),
                   description=f"近鉄 大阪線・信貴線 1430系 {code.upper()} {LABELS[code]}",
                   tags=[tag.replace(donor_prefix, prefix) for tag in vehicle["tags"]])

    ref = vehicle["models"][0]
    source_model = path_for(ref["modelResource"])
    model = json.loads(source_model.read_text())
    with Image.open(path_for(ref["textureResource"])) as source_texture:
        texture = source_texture.convert("RGBA")
    stem = source_model.stem.rsplit("_", 1)[0]+f"_{code}"
    if code == "vw31":
        configure_vw31(model, texture, motor, stem)
        props_path = path_for(ref["modelPropertiesResource"])
        properties = json.loads(props_path.read_text())
        properties["parts"] = [p for p in properties["parts"] if "next_station_led" not in p["names"]]
        props_name = f"{props_path.stem.removesuffix('_vw40')}_vw31.json"
        save(TARGET / "properties" / props_name, properties)
        ref["modelPropertiesResource"] = f"kintetsu1430:properties/{props_name}"
    else:
        atlas = Atlas(model, texture)
        update_vw32_front(model, atlas, stem)
        if not motor:
            paint_siv(model, atlas, stem)
    paint_number(model, texture, number)

    # A few existing donor outliners contain references to removed elements.
    elements = {e["uuid"] for e in model["elements"]}
    for group in model["outliner"]:
        group["children"] = [child for child in group["children"] if child in elements]
    assert sorted(child for group in model["outliner"] for child in group["children"]) == sorted(elements)
    model["name"] = model["model_identifier"] = stem
    texture_path = TARGET / "textures" / f"{stem}.png"
    texture.save(texture_path)
    model["textures"][0].update(
        name=texture_path.name,
        source="data:image/png;base64," + base64.b64encode(texture_path.read_bytes()).decode("ascii"),
    )
    save(TARGET / "models" / f"{stem}.bbmodel", model)
    ref.update(modelResource=f"kintetsu1430:models/{stem}.bbmodel",
               textureResource=f"kintetsu1430:textures/{texture_path.name}")
    return vehicle


def main():
    catalog = json.loads(CATALOG.read_text())
    for directory in ("models", "textures", "properties"):
        (TARGET / directory).mkdir(parents=True, exist_ok=True)
    original = {v["id"]:v for v in catalog["vehicles"]}
    formations = catalog["train_formations"]
    for code, donor in DONORS.items():
        prefix = f"kintetsu_1430_{code}"
        additions = [make_vehicle(original[f"{donor}_{role}"], donor, code, role, motor)
                     for role, motor in ROLES.items()]
        catalog["vehicles"] = [v for v in catalog["vehicles"] if not v["id"].startswith(prefix+"_")] + additions
        new_formations = []
        for row in formations:
            if not row["prefix"].startswith(donor+"_"):
                continue
            formation = copy.deepcopy(row)
            formation["prefix"] = formation["prefix"].replace(donor, prefix)
            for item in formation["items"]:
                item["id"] = item["id"].replace(donor, prefix)
            new_formations.append(formation)
        formations[:] = [f for f in formations if not f["prefix"].startswith(prefix+"_")] + new_formations
        print(f"{code.upper()}: {len(additions)} entries, {len(new_formations)} formation definitions")
    save(CATALOG, catalog)


if __name__ == "__main__":
    main()
