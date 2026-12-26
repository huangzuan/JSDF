"""Generate the renewed VW36 using the existing VW35 LCD body and floor."""
import copy
import json
from PIL import Image

from generate_1230 import ASSETS, CATALOG, paint_number, path_for
from generate_1422 import paint_gangways
from generate_1031 import replace_collector
from generate_5800_sets import save

DONOR = "kintetsu_1435_vw35"
PREFIX = "kintetsu_1436_vw36"
TARGET = ASSETS / "kintetsu1436"


def main():
    catalog = json.loads(CATALOG.read_text())
    cars = {car["id"]: car for car in catalog["vehicles"]}
    additions = []
    (TARGET / "models").mkdir(parents=True, exist_ok=True)
    for role in ("cab_1", "cab_2", "link_a", "link_b"):
        motor = role in ("cab_1", "link_a")
        number = 1436 if motor else 1536
        car = copy.deepcopy(cars[f"{DONOR}_{role}"])
        car.update(id=f"{PREFIX}_{role}",
                   name=f'近鉄1436系 VW36 更新仕様 LCD {"電動車" if motor else "制御車"} {number}',
                   description="近鉄1436系 VW36 更新仕様・赤幌・A床・車内LCD",
                   tags=[tag.replace(DONOR, PREFIX) for tag in car["tags"]])
        ref = car["models"][0]
        model = json.loads(path_for(ref["modelResource"]).read_text())
        with Image.open(path_for(ref["textureResource"])) as source:
            texture = source.convert("RGBA")
        paint_number(model, texture, number)
        paint_gangways(model, texture, front="#962d3d", side="#641e2b")
        if motor:
            for side in (-1, 1):
                replace_collector(model, f"vw36_{role}", side)
            model["name"] = model["model_identifier"] = f"vw36_{role}"
            save(TARGET / "models" / f"{role}.bbmodel", model)
            ref["modelResource"] = f"kintetsu1436:models/{role}.bbmodel"
        (TARGET / "textures").mkdir(parents=True, exist_ok=True)
        texture.save(TARGET / "textures" / f"{role}.png")
        ref["textureResource"] = f"kintetsu1436:textures/{role}.png"
        additions.append(car)
    catalog["vehicles"] = [car for car in catalog["vehicles"] if not car["id"].startswith(PREFIX + "_")] + additions
    catalog["train_formations"] = [row for row in catalog["train_formations"] if not row["prefix"].startswith(PREFIX)]
    catalog["train_formations"].append({"prefix": PREFIX, "items": [
        {"id": f"{PREFIX}_{role}", "whitelisted_cars": str(index)}
        for index, role in enumerate(("cab_1", "cab_2"), 1)
    ]})
    save(CATALOG, catalog)


if __name__ == "__main__":
    main()
