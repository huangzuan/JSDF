"""Add renewed 6400-series formations."""
import copy
import json
from collections import defaultdict

from PIL import Image

from generate_1230 import ASSETS, CATALOG, paint_number, path_for
from generate_5800_sets import save

DONOR = "kintetsu_1435_vw35"
TARGET = ASSETS / "kintetsu6400"
ROLES = ("cab_1", "cab_2", "link_a", "link_b")
BOGIE = "kintetsu6400:models/bogie.bbmodel"
LCD_PARTS = {"k1620_header", "k1620_ad", "next_station_lcd"}
SETS = (
    (6400, 1, False, True),
    (6400, 2, True, True),
    (6400, 3, False, True),
    (6407, 7, False, True),
    (6413, 13, False, False),
    (6419, 19, False, True),
    (6422, 30, False, False),
    (6432, 32, False, False),
)


def create_bogie(ref):
    bogie = json.loads(path_for(ref["modelResource"]).read_text())
    ratio = 1067 / 1435
    for element in bogie["elements"]:
        for key in ("from", "to", "origin"):
            if key in element:
                element[key][0] = round(element[key][0] * ratio, 4)
    bogie["name"] = bogie["model_identifier"] = "6400_narrow_gauge"
    save(path_for(BOGIE), bogie)


def paint_livery(model, texture, modern):
    # Only process coloured exterior faces on the shared UV atlas.
    regions = defaultdict(set)
    for part in model["elements"]:
        if part["name"] != "shell" and not part["name"].startswith(("door_minus_", "door_plus_")):
            continue
        if not 0 <= part["from"][1] < 36:
            continue
        for face in ("north", "south", "east", "west"):
            if face not in part["faces"]:
                continue
            a, b, c, d = map(int, part["faces"][face]["uv"])
            regions[(min(a, c), min(b, d), max(a, c), max(b, d))].add(face)
    palette = {(181, 29, 48): (197, 35, 52) if modern else (120, 24, 43),
               (147, 32, 54): (171, 28, 48) if modern else (100, 24, 40),
               (243, 238, 227): (246, 246, 240) if modern else (243, 238, 227)}
    source = texture.copy()
    for a, b, c, d in regions:
        for y in range(b, d):
            for x in range(a, c):
                r, g, blue, alpha = source.getpixel((x, y))
                replacement = palette.get((r, g, blue))
                if replacement is not None and alpha:
                    texture.putpixel((x, y), (*replacement, alpha))


def remove_lcd(model, ref, stem):
    model["elements"] = [part for part in model["elements"] if part["name"] not in LCD_PARTS]
    model["outliner"] = [group for group in model["outliner"]
                         if not isinstance(group, dict) or group["name"] not in LCD_PARTS]
    path = f"kintetsu6400:models/{stem}.bbmodel"
    save(path_for(path), model)
    ref["modelResource"] = path
    properties = json.loads(path_for(ref["modelPropertiesResource"]).read_text())
    properties["parts"] = [part for part in properties["parts"] if LCD_PARTS.isdisjoint(part["names"])]
    path = f"kintetsu6400:properties/{stem}.json"
    path_for(path).parent.mkdir(exist_ok=True)
    save(path_for(path), properties)
    ref["modelPropertiesResource"] = path


def main():
    catalog = json.loads(CATALOG.read_text())
    cars = {car["id"]: car for car in catalog["vehicles"]}
    (TARGET / "textures").mkdir(parents=True, exist_ok=True)
    (TARGET / "models").mkdir(exist_ok=True)
    create_bogie(cars[DONOR + "_cab_1"]["bogie1Models"][0])
    groups = tuple(f"kintetsu_{series}_mi{index:02}" for series, index, _, _ in SETS)
    catalog["vehicles"] = [car for car in catalog["vehicles"]
                           if not car["id"].startswith(tuple(group + "_" for group in groups))]
    catalog["train_formations"] = [row for row in catalog["train_formations"]
                                   if row["prefix"] not in groups
                                   and not row["prefix"].startswith(tuple(group + "_" for group in groups))]
    for series, index, modern, lcd in SETS:
        code = f"mi{index:02}"
        group = f"kintetsu_{series}_{code}"
        label = "6A風新塗装 LCD" if modern else "標準塗装 LCD" if lcd else "標準塗装 未更新"
        if series in (6419, 6432):
            label += " ワンマン対応車"
        for role in ROLES:
            motor = role in ("cab_1", "link_a")
            number = (6400 if motor else 6500) + index
            car = copy.deepcopy(cars[f"{DONOR}_{role}"])
            car.update(id=f"{group}_{role}",
                       name=f'近鉄{series}系 {code.title()} {label} {"電動車" if motor else "制御車"} {number}',
                       description=f"近鉄{series}系 南大阪線・{label}・狭軌台車モデル",
                       tags=[tag.replace(DONOR, group) for tag in car["tags"]])
            ref = car["models"][0]
            model = json.loads(path_for(ref["modelResource"]).read_text())
            with Image.open(path_for(ref["textureResource"])) as original:
                texture = original.convert("RGBA")
            paint_livery(model, texture, modern)
            paint_number(model, texture, number)
            stem = f"{code}_{role}"
            if not lcd:
                remove_lcd(model, ref, stem)
            texture.save(TARGET / "textures" / f"{stem}.png")
            ref["textureResource"] = f"kintetsu6400:textures/{stem}.png"
            for key in ("bogie1Models", "bogie2Models"):
                for bogie in car[key]:
                    bogie["modelResource"] = BOGIE
            catalog["vehicles"].append(car)
        catalog["train_formations"].append({"prefix": group, "items": [
            {"id": f"{group}_{role}", "whitelisted_cars": str(position)}
            for position, role in enumerate(("cab_1", "cab_2"), 1)
        ]})
    save(CATALOG, catalog)


if __name__ == "__main__":
    main()
