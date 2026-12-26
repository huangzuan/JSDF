"""Generate the E-Liner inspection train and its narrow-gauge Kuwa 25."""
import base64
import copy
import json
from uuid import NAMESPACE_URL, uuid5

from PIL import Image, ImageDraw

from kuwa25 import build_kuwa25

from generate_1230 import ASSETS, CATALOG, path_for
from generate_5800_sets import mark, save

PREFIX = "kintetsu_24_hakarukun"
TARGET = ASSETS / "kintetsu24"
FACES = ("north", "south", "east", "west", "up", "down")
PALETTE = {
    "yellow": "#ffbd24", "orange": "#ed831c", "cream": "#fff6e4",
    "roof": "#8c8a81", "gear": "#464a50", "seal": "#20232a",
    "glass": "#384b58", "blue": "#34629b", "green": "#499774",
    "white": "#fff5cd", "red": "#c43837",
}


def build_body(number, template):
    measurement = number == 25
    sign = -1 if measurement else 1
    stem = f"hakarukun_{number}"
    texture = Image.new("RGBA", (1024, 1024) if measurement else (256, 128))
    draw = ImageDraw.Draw(texture)
    uv = {}
    for i, (name, color) in enumerate(PALETTE.items()):
        x = i * 8
        draw.rectangle((x, 0, x + 7, 7), fill=color)
        uv[name] = [x + 1, 1, x + 7, 7]
    draw.rectangle((0, 12, 159, 37), fill=PALETTE["cream"])
    mark(texture, (4, 15, 152, 18), "KINTETSU E-LINER", PALETTE["blue"])
    uv["wordmark"] = [0, 12, 160, 38]
    draw.rectangle((0, 44, 31, 59), fill=PALETTE["orange"])
    mark(texture, (5, 46, 22, 11), str(number), PALETTE["white"])
    uv["number"] = [0, 44, 32, 60]

    elements = []
    groups = {}

    def box(key, low, high, color, group="shell"):
        x, y, z = low
        xx, yy, zz = high
        lo, hi = sorted((z * sign, zz * sign))
        part = {
            "name": group, "uuid": str(uuid5(NAMESPACE_URL, f"{stem}/{key}")),
            "type": "cube", "from": [x, y, lo], "to": [xx, yy, hi],
            "origin": [0, 0, 0], "box_uv": False,
            "faces": {face: {"uv": uv[color].copy(), "texture": 0} for face in FACES},
        }
        elements.append(part)
        groups.setdefault(group, []).append(part["uuid"])
        return part

    if measurement:
        build_kuwa25(texture, uv, box)
    else:
        box("frame", [-20, -2, -157], [20, 2, 157], "gear")
        box("lower body", [-21, 2, -157], [21, 13, 157], "cream")
        box("orange belt", [-21.03, 13, -157.03], [21.03, 16, 157.03], "orange")
        box("upper body", [-21, 16, -157], [21, 38, 157], "yellow")
        box("roof edge", [-20.7, 38, -156], [20.7, 40, 156], "roof")
        box("roof crown", [-18.5, 40, -153], [18.5, 42, 153], "roof")
        box("nose dark window surround", [-18, 23, -157.6], [18, 36, -157.05], "seal")
        for i, (x, xx) in enumerate(((-16.5, -6), (-4.6, 4.6), (6, 16.5))):
            box(f"front window {i}", [x, 24.3, -157.7], [xx, 34.7, -157.62], "glass")
        box("cab number", [8, 18, -157.4], [16, 22, -157.2], "number")
        box("inner gangway rubber", [-6, 4, 157], [6, 32, 159], "seal")
        box("inner gangway door", [-4.5, 5, 159], [4.5, 30, 159.3], "gear")
        box("inner passage window", [-3, 19, 159.3], [3, 26, 159.5], "glass")
        for x in (-14, 14):
            box(f"lamp housing{x}", [x-2, 17, -157.7], [x+2, 21, -157], "seal")
            box(f"light{x}", [x-1.5, 18.7, -157.8], [x+1.5, 20.5, -157.71], "white", "headlamp")
            box(f"tail{x}", [x-1.5, 17.3, -157.8], [x+1.5, 18.4, -157.71], "red", "taillamp")
        for side in (-1, 1):
            def panel(key, y, yy, z, zz, color, depth=.12):
                x, xx = sorted((21 * side, (21 + depth) * side))
                box(f"{side}/{key}", [x, y, z], [xx, yy, zz], color)
            for z in (-143, 111):
                panel(f"crew door{z}", 4, 34, z, z+13, "orange")
                panel(f"crew glass{z}", 24, 32, z+2, z+11, "glass", .18)
            windows = (-102, -76, 47, 72) if measurement else (-99, -73, -47, 41, 67, 92)
            for z in windows:
                panel(f"window seal{z}", 22, 34, z, z+19, "seal")
                panel(f"window{z}", 23, 33, z+1, z+18, "glass", .18)
            panel("E-Liner", 4, 11, -48, 43, "wordmark", .18)
            for row in range(2):
                for col in range(7):
                    if (row + col) % 2 == 0:
                        z = -35 + col * 10
                        color = ("blue", "orange", "green")[(col // 2) % 3]
                        depth = .20 if number == 25 else .15
                        panel(f"check badge{row}/{col}", 16 + row*6, 22 + row*6, z, z+10, color, depth)
        for z in (-157, 157):
            box(f"coupler{z}", [-2.5, -3.5, z-4], [2.5, -.5, z+4], "gear")
        for z in (-62, -14, 34, 65):
            box(f"equipment{z}", [-14, -10, z-9], [14, -2, z+9], "gear")
        for z in (-67, 65):
            box(f"ventilator{z}", [-12, 42, z-19], [12, 45, z+19], "roof")
        pz = 106 if measurement else -107
        box("collector base", [-8, 42, pz-8], [8, 44, pz+8], "gear")
        for x in (-5, 5):
            for direction in (-1, 1):
                for y, z, slope in ((44, pz, direction), (51, pz+direction*6, -direction)):
                    beam = box(f"collector{x}/{direction}/{y}", [x-.45, y, z-.45],
                               [x+.45, y+9.22, z+.45], "gear")
                    beam.update(origin=[x, y, z*sign], rotation=[slope*40.6*sign, 0, 0])
        box("contact strip", [-14, 58, pz-1], [14, 59, pz+1], "gear")
    tex = TARGET / "textures" / f"{stem}.png"
    texture.save(tex)
    model = copy.deepcopy(template)
    model.update(name=stem, model_identifier=stem, resolution={"width": texture.width, "height": texture.height},
                 elements=elements, outliner=[
                     {"name": name, "origin": [0, 0, 0], "children": ids,
                      "uuid": str(uuid5(NAMESPACE_URL, f"{stem}/{name}"))}
                     for name, ids in groups.items()],
                 textures=[{"id": "0", "name": tex.name, "width": texture.width, "height": texture.height,
                            "source": "data:image/png;base64," + base64.b64encode(tex.read_bytes()).decode("ascii")}])
    save(TARGET / "models" / f"{stem}.bbmodel", model)
    return stem


def main():
    data = json.loads(CATALOG.read_text())
    cars = {v["id"]: v for v in data["vehicles"]}
    for name in ("models", "textures", "properties"):
        (TARGET / name).mkdir(parents=True, exist_ok=True)
    donor = "kintetsu_1435_vw35"
    template = json.loads(path_for(cars[donor + "_cab_1"]["bogie1Models"][0]["modelResource"]).read_text())
    additions = []
    for number, role, kind in ((24, "cab_1", "モワ"), (25, "cab_2", "クワ")):
        car = copy.deepcopy(cars[f"{donor}_{role}"])
        stem = build_body(number, template)
        ref = car["models"][0]
        props = json.loads(path_for(ref["modelPropertiesResource"]).read_text())
        props["parts"] = [part for part in props["parts"]
                          if set(part["names"]) <= {"shell", "headlamp", "taillamp"}]
        save(TARGET / "properties" / f"{stem}.json", props)
        ref.update(modelResource=f"kintetsu24:models/{stem}.bbmodel",
                   textureResource=f"kintetsu24:textures/{stem}.png",
                   modelPropertiesResource=f"kintetsu24:properties/{stem}.json")
        car.update(id=f"{PREFIX}_{number}", color="FFBD24",
                   name=f"近鉄24系 はかるくん MF24 {kind}{number}",
                   description="KINTETSU E-LINER 電気検測車・標準軌",
                   tags=[tag.replace(donor, PREFIX) for tag in car["tags"]])
        additions.append(car)
    narrow_group = PREFIX + "_tf25"
    narrow = copy.deepcopy(additions[-1])
    narrow.update(id=narrow_group + "_25", name="近鉄24系 はかるくん TF25 クワ25 狭軌",
                  description="KINTETSU E-LINER 電気検測車・狭軌台車",
                  tags=[tag.replace(PREFIX, narrow_group) for tag in narrow["tags"]])
    for key in ("bogie1Models", "bogie2Models"):
        for part in narrow[key]:
            part["modelResource"] = "kintetsu6400:models/bogie.bbmodel"
    data["vehicles"] = [v for v in data["vehicles"] if not v["id"].startswith(PREFIX + "_")] + additions + [narrow]
    data["train_formations"] = [f for f in data["train_formations"] if not f["prefix"].startswith(PREFIX)]
    for group, formation in ((PREFIX, additions), (narrow_group, [narrow])):
        data["train_formations"].append({"prefix": group, "fixed_only": True, "items": [
            {"id": car["id"], "whitelisted_cars": str(i)} for i, car in enumerate(formation, 1)
        ]})
    save(CATALOG, data)


if __name__ == "__main__":
    main()
