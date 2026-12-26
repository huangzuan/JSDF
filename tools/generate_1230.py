"""Generate the renewed VC31 two-car set and its coupled cab models."""

import base64
import copy
import json
from pathlib import Path

from PIL import Image

from generate_5800_sets import mark, save


ASSETS = Path(__file__).resolve().parents[1] / "train-pack/assets"
CATALOG = ASSETS / "mtr/mtr_custom_resources.json"
DONOR = "kintetsu_1249_ve49"
VC31 = "kintetsu_1230_vc31"
DESTINATION = ASSETS / "kintetsu1230"
ROLES = {"cab_1": 1231, "cab_2": 1331, "link_a": 1231, "link_b": 1331}


def path_for(resource):
    return ASSETS / resource.replace(":", "/", 1)


def paint_number(model, texture, number):
    for element in model["elements"]:
        _, y, z = element["from"]
        _, _, far = element["to"]
        if element["name"] != "shell":
            continue
        if y == 32.4:
            faces = ("north", "south")
        elif (y, z, far) == (5, -5, 5):
            faces = ("east", "west")
        else:
            continue
        for face in faces:
            a, b, c, d = element["faces"][face]["uv"]
            texture.paste("#f3eee3", (a, b, c, d))
            mark(texture, (a, b, c-a, d-b), str(number), "#531322")


def make_vehicle(donor, role, number):
    vehicle = copy.deepcopy(donor)
    vehicle.update(
        id=f"{VC31}_{role}",
        name=f"近鉄1230系 VC31 A更新 LCD {'モ' if number == 1231 else 'ク'}{number} ロング"
             + (" 併結" if role.startswith("link_") else ""),
        description="近鉄 名古屋線・山田線・鳥羽線・志摩線系統 1230系 VC31 A更新 LCD",
        tags=[tag.replace(DONOR, VC31) for tag in donor["tags"]],
    )

    ref = vehicle["models"][0]
    model_path = path_for(ref["modelResource"])
    model = json.loads(model_path.read_text())
    # The donor retained outliner references to already removed fall guards.
    element_ids = {element["uuid"] for element in model["elements"]}
    for group in model["outliner"]:
        group["children"] = [child for child in group["children"] if child in element_ids]

    stem = model_path.stem.replace("ve49", "vc31")
    model["name"] = model["model_identifier"] = stem
    texture_name = f"{stem}.png"
    with Image.open(path_for(ref["textureResource"])) as original:
        texture = original.convert("RGBA")
    paint_number(model, texture, number)
    texture_path = DESTINATION / "textures" / texture_name
    texture.save(texture_path)
    model["textures"][0].update(
        name=texture_name,
        source="data:image/png;base64," + base64.b64encode(texture_path.read_bytes()).decode("ascii"),
    )
    save(DESTINATION / "models" / f"{stem}.bbmodel", model)
    ref.update(modelResource=f"kintetsu1230:models/{stem}.bbmodel",
               textureResource=f"kintetsu1230:textures/{texture_name}")
    return vehicle


def main():
    catalog = json.loads(CATALOG.read_text())
    vehicles = catalog["vehicles"]
    formations = catalog["train_formations"]
    by_id = {vehicle["id"]: vehicle for vehicle in vehicles}
    for directory in ("models", "textures"):
        (DESTINATION / directory).mkdir(parents=True, exist_ok=True)

    additions = [make_vehicle(by_id[f"{DONOR}_{role}"], role, number)
                 for role, number in ROLES.items()]
    donor_formations = [formation for formation in formations if formation["prefix"].startswith(DONOR+"_")]
    new_formations = []
    for row in donor_formations:
        formation = copy.deepcopy(row)
        formation["prefix"] = formation["prefix"].replace(DONOR, VC31)
        for item in formation["items"]:
            item["id"] = item["id"].replace(DONOR, VC31)
        new_formations.append(formation)

    vehicles[:] = [v for v in vehicles if not v["id"].startswith(VC31+"_")] + additions
    formations[:] = [f for f in formations if not f["prefix"].startswith(VC31+"_")] + new_formations
    save(CATALOG, catalog)
    print(f"VC31: {len(additions)} models, {len(new_formations)} formation entries")


if __name__ == "__main__":
    main()
