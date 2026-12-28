"""Four-car Minami Osaka line sets, with narrow-gauge bogies."""
import base64
import copy
import io
import json

from PIL import Image, ImageDraw

from generate_1031 import replace_collector
from generate_1230 import ASSETS, CATALOG, paint_number, path_for
from generate_1422 import paint_gangways
from generate_5800_sets import save
from generate_6400 import BOGIE
from train_floors import area, pixel

TARGET = ASSETS / "kintetsu6620"
SETS = {21: "S", 22: "S", 23: "V", 24: "V", 26: "B", 27: "B"}
ROLES = (
    ("cab_1", 6600, "モ"),
    ("trailer", 6750, "サ"),
    ("trailer_m", 6650, "モ"),
    ("cab_2", 6700, "ク"),
)


def round_headlights(model, texture):
    draw = ImageDraw.Draw(texture)
    for e in model["elements"]:
        x, y, z = e["from"]
        X, Y, Z = e["to"]
        if abs(z) < 150 or abs(x+X) != 32 or (y, Y) not in ((32, 38), (33, 37)):
            continue
        for face in ("north", "south"):
            a, b, c, d = e["faces"][face]["uv"]
            box = (a, b, c-1, d-1)
            if c-a == 6:
                draw.rectangle(box, fill="#d8d5cd")
                draw.ellipse(box, fill="#979895")
            else:
                draw.rectangle(box, fill=(0, 0, 0, 0))
                draw.ellipse(box, fill="#d6d1c3" if e["name"] == "headlamp" else "#efeee7")
                draw.rectangle((a+1,b+1,c-2,d-2), fill="#fff5d7" if e["name"] == "headlamp" else "#363638")


def make_car(vehicles, index, floor, role, number, kind):
    code = f"mt{index}"
    prefix = f"kintetsu_6620_{code}"
    plain = index in (23, 27)
    donor = f"kintetsu_1620_{'plain_' if plain else ''}{role}"
    if role == "trailer_m" and not plain:
        donor = "kintetsu_1031_vl31_1081"
    car = copy.deepcopy(vehicles[donor])
    display = "車内表示器なし" if plain else "車内スクロールLED"
    car.update(id=f"{prefix}_{role}", name=f"近鉄6620系 {code.upper()} {kind}{number} ロング",
               description=f"近鉄 南大阪線 6620系 {code.upper()} 4両 {display}",
               tags=[f"family:{prefix}", "iso_3166:JP", "doors:4", f"type:{role}"])
    for key in ("bogie1Models", "bogie2Models"):
        for bogie in car[key]:
            bogie["modelResource"] = BOGIE
    ref = car["models"][0]
    model = json.loads(path_for(ref["modelResource"]).read_bytes())
    texture = Image.open(ASSETS / "kintetsu1620/textures/body.png").convert("RGBA")
    stem = f"{code}_{role}"
    if index == 22 and role in ("cab_1", "trailer_m"):
        replace_collector(model, stem, 1 if role == "cab_1" else -1)
    round_headlights(model, texture)
    paint_number(model, texture, number)
    paint_gangways(model, texture)
    for e in model["elements"]:
        if area(e) == "floor":
            right, bottom, left, top = map(int, e["faces"]["up"]["uv"])
            for x in range(right-left):
                for z in range(bottom-top):
                    texture.putpixel((left+x, top+z), pixel(floor, x, z))
    png = io.BytesIO()
    texture.save(png, "PNG")
    (TARGET / "textures" / f"{stem}.png").write_bytes(png.getvalue())
    model["name"] = model["model_identifier"] = stem
    model["textures"][0].update(name=f"{stem}.png", source="data:image/png;base64," +
                                base64.b64encode(png.getvalue()).decode())
    save(TARGET / "models" / f"{stem}.bbmodel", model)
    ref.update(modelResource=f"kintetsu6620:models/{stem}.bbmodel",
               textureResource=f"kintetsu6620:textures/{stem}.png")
    return car


def main():
    for folder in ("models", "textures"):
        (TARGET / folder).mkdir(parents=True, exist_ok=True)
    catalog = json.loads(CATALOG.read_bytes())
    vehicles = {v["id"]: v for v in catalog["vehicles"]}
    prefixes = tuple(f"kintetsu_6620_mt{index}" for index in SETS)
    for field, key in (("vehicles", "id"), ("train_formations", "prefix")):
        catalog[field] = [v for v in catalog[field] if not v[key].startswith(prefixes)]
    for index, floor in SETS.items():
        cars = [make_car(vehicles, index, floor, role, base+index, kind)
                for role, base, kind in ROLES]
        catalog["vehicles"].extend(cars)
        catalog["train_formations"].append(dict(prefix=f"kintetsu_6620_mt{index}", items=[
            dict(id=car["id"], whitelisted_cars=str(i)) for i, car in enumerate(cars, 1)]))
    save(CATALOG, catalog)


if __name__ == "__main__":
    main()
