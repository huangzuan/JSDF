"""Build renewed VW22 and VW27 sets using the existing four-door LCD train rig."""

import copy
import json

from PIL import Image

from generate_1230 import ASSETS, CATALOG, paint_number, path_for
from generate_5800_sets import save


DONOR = "kintetsu_1430_vw32"
TARGET = ASSETS / "kintetsu1422"
SETS = {"vw22": 22, "vw27": 27}
ROLES = {"cab_1": 1400, "cab_2": 1500, "link_a": 1400, "link_b": 1500}


def paint_gangways(model, texture, front="#828488", side="#535559"):
    for part in model["elements"]:
        x, y, z = part["from"]
        right, top, _ = part["to"]
        if part["name"] != "shell" or abs(z) <= 145:
            continue
        is_side = x in (-7, 6) and y == 1 and top == 34 or x in (-9, 7) and y == 0 and top == 33
        is_crossbar = x == -7 and right == 7 and y in (0, 33) or x == -9 and right == 9 and y == 33
        if is_side or is_crossbar:
            for face, data in part["faces"].items():
                a, b, c, d = data["uv"]
                texture.paste(front if face in ("north", "south") else side,
                              (min(a, c), min(b, d), max(a, c), max(b, d)))


def paint_vw27(model, texture):
    for part in model["elements"]:
        x, y, z = part["from"]
        right, top, far = part["to"]
        if part["name"] != "shell":
            continue
        # Use the upper section of the existing three-high side indicator for the yellow cover.
        if abs(x) > 21 and (y, top) == (24, 27) and far - z == 2:
            for face in ("east", "west", "north", "south"):
                a, b, c, _ = map(int, part["faces"][face]["uv"])
                texture.paste("#d7b653", (min(a, c), b, max(a, c), b + 1))
        # Expose the original auxiliary-cabinet surface beneath the donor's SIV decal.
        if abs(x) == 17.05 and (y, top, z, far) == (-11, -4, -40, -14):
            for face in part["faces"].values():
                a, b, c, d = map(int, face["uv"])
                texture.paste((0, 0, 0, 0), (min(a, c), min(b, d), max(a, c), max(b, d)))


def make_vehicle(template, role, number, code):
    prefix = f"kintetsu_1422_{code}"
    vehicle = copy.deepcopy(template)
    coupled = " 併結" if role.startswith("link_") else ""
    vehicle.update(
        id=f"{prefix}_{role}",
        name=f"近鉄1422系 {code.upper()} A更新 LCD {'モ' if number < 1500 else 'ク'}{number} ロング{coupled}",
        description=f"近鉄 大阪線 1422系 {code.upper()} A更新・灰色幌・車外LED・車内LCD",
        tags=[tag.replace(DONOR, prefix) for tag in template["tags"]],
        width=2.8,
    )
    ref = vehicle["models"][0]
    model = json.loads(path_for(ref["modelResource"]).read_text())
    stem = path_for(ref["modelResource"]).stem.replace("vw32", code)
    with Image.open(path_for(ref["textureResource"])) as source:
        texture = source.convert("RGBA")
    paint_number(model, texture, number)
    paint_gangways(model, texture)
    if code == "vw27":
        paint_vw27(model, texture)
    texture_path = TARGET / "textures" / f"{stem}.png"
    texture.save(texture_path)
    ref["textureResource"] = f"kintetsu1422:textures/{texture_path.name}"
    return vehicle


def main():
    catalog = json.loads(CATALOG.read_text())
    original = {vehicle["id"]: vehicle for vehicle in catalog["vehicles"]}
    (TARGET / "textures").mkdir(parents=True, exist_ok=True)
    for code, suffix in SETS.items():
        prefix = f"kintetsu_1422_{code}"
        additions = [
            make_vehicle(original[f"{DONOR}_{role}"], role, base + suffix, code)
            for role, base in ROLES.items()
        ]
        formations = []
        for row in catalog["train_formations"]:
            if not row["prefix"].startswith(DONOR + "_"):
                continue
            formation = copy.deepcopy(row)
            formation["prefix"] = formation["prefix"].replace(DONOR, prefix)
            for item in formation["items"]:
                item["id"] = item["id"].replace(DONOR, prefix)
            formations.append(formation)
        catalog["vehicles"] = [
            vehicle for vehicle in catalog["vehicles"] if not vehicle["id"].startswith(prefix + "_")
        ] + additions
        catalog["train_formations"] = [
            formation for formation in catalog["train_formations"] if not formation["prefix"].startswith(prefix + "_")
        ] + formations
        print(f"1422 {code.upper()}: {len(additions)} vehicle entries and {len(formations)} formation definitions")
    save(CATALOG, catalog)


if __name__ == "__main__":
    main()
