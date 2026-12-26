"""Generate the standard six-car VH28 set, reusing the existing four-door train rig."""

import base64
import copy
import json
from uuid import NAMESPACE_URL, uuid5

from PIL import Image

from generate_1230 import ASSETS, CATALOG, paint_number, path_for
from generate_1422 import paint_gangways
from generate_5800_sets import save
from train_floors import area, pixel


PREFIX = "kintetsu_1026_vh28"
TARGET = ASSETS / "kintetsu1026"
CARS = [(1028, "cab_1"), (1178, "trailer"), (1078, "trailer_m"),
        (1198, "trailer"), (1098, "trailer_m"), (1128, "cab_2")]


def dual_pantograph(model, texture_path):
    additions = []
    for element in model["elements"]:
        if (element["name"] != "shell" or element["from"][1] < 44
                or element["from"][2] < -122 or element["to"][2] > -98):
            continue
        part = copy.deepcopy(element)
        part["uuid"] = str(uuid5(NAMESPACE_URL, "kintetsu1026/dual/" + element["uuid"]))
        for key in ("from", "to", "origin"):
            part[key][2] += 220
        additions.append(part)
    assert sum(e["to"][1] == 68 for e in additions) == 2
    model["elements"].extend(additions)
    shell = next(group for group in model["outliner"] if group["name"] == "shell")
    shell["children"].extend(part["uuid"] for part in additions)
    ids = {part["uuid"] for part in model["elements"]}
    for group in model["outliner"]:
        group["children"] = [key for key in group["children"] if key in ids]
    model["name"] = model["model_identifier"] = "motor_dual"
    model["textures"][0].update(name=texture_path.name,
                              source="data:image/png;base64," + base64.b64encode(texture_path.read_bytes()).decode("ascii"))
    save(TARGET / "models/motor_dual.bbmodel", model)


def make_vehicle(template, number, role):
    vehicle = copy.deepcopy(template)
    car_type = "モ" if number in (1028, 1078, 1098) else "ク" if number == 1128 else "サ"
    vehicle.update(
        id=f"{PREFIX}_{number}",
        name=f"近鉄1026系 VH28 標準色 {car_type}{number} ロング",
        description="近鉄 奈良線・阪神直通 1026系 VH28 6両 標準色・赤幌・車内スクロールLED",
        tags=[f"family:{PREFIX}", "iso_3166:JP", "doors:4", f"type:{role}"],
        width=2.8,
    )
    ref = vehicle["models"][0]
    model = json.loads(path_for(ref["modelResource"]).read_text())
    with Image.open(path_for(ref["textureResource"])) as source:
        texture = source.convert("RGBA")
    paint_number(model, texture, number)
    paint_gangways(model, texture, "#ae3046", "#71182b")
    for part in model["elements"]:
        if area(part) == "floor":
            a, b, c, d = map(int, part["faces"]["up"]["uv"])
            for x in range(a-c):
                for z in range(b-d):
                    texture.putpixel((c+x, d+z), pixel("S", x, z))
    texture_path = TARGET / "textures" / f"{number}.png"
    texture.save(texture_path)
    ref["textureResource"] = f"kintetsu1026:textures/{number}.png"
    if number == 1098:
        dual_pantograph(model, texture_path)
        ref["modelResource"] = "kintetsu1026:models/motor_dual.bbmodel"
    return vehicle


def main():
    catalog = json.loads(CATALOG.read_text())
    original = {vehicle["id"]: vehicle for vehicle in catalog["vehicles"]}
    for directory in ("models", "textures"):
        (TARGET / directory).mkdir(parents=True, exist_ok=True)
    additions = [make_vehicle(original[f"kintetsu_1620_{role}"], number, role) for number, role in CARS]
    entries = [{"id": vehicle["id"], "whitelisted_cars": str(i+1)} for i, vehicle in enumerate(additions)]
    formations = [{"prefix": vehicle["id"], "items": copy.deepcopy(entries)} for vehicle in additions]
    catalog["vehicles"] = [v for v in catalog["vehicles"] if not v["id"].startswith(PREFIX + "_")] + additions
    catalog["train_formations"] = [
        row for row in catalog["train_formations"] if not row["prefix"].startswith(PREFIX + "_")
    ] + formations
    save(CATALOG, catalog)
    print("1026 VH28: six cars, six fixed-formation definitions, one adapted dual-pantograph model")


if __name__ == "__main__":
    main()
