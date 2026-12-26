"""1259 series with rollsigns and an interior LED."""
import json
from generate_1249 import build, src, save
from train_floors import area, pixel


def customize(model, vehicle, target, code):
    vehicle["name"] = vehicle["name"].replace("更新仕様 LCD", "標準塗装 車内LED")
    vehicle["description"] = f"近鉄 名古屋線・山田線・鳥羽線・志摩線系統 1259系 {code.upper()}"
    if code in ("vc67", "vc68"):
        chapter = "なみの章" if code == "vc67" else "うみの章"
        vehicle["name"] = vehicle["name"].replace("標準塗装", f"とばしまメモリー {chapter}")
        vehicle["description"] += f" とばしまメモリー {chapter}"
        vehicle["color"] = "2489B2" if code == "vc67" else "78ABB8"
    ref = vehicle["models"][0]
    template = ref["modelPropertiesResource"].split("/")[-1].replace("ve52", "ve58")
    props = json.loads((src / "properties" / template).read_text())
    properties = target / "properties"
    properties.mkdir(exist_ok=True)
    name = template.replace("ve58", code)
    save(properties / name, props)
    ref["modelPropertiesResource"] = f"{target.name}:properties/{name}"


def paint_floor(model, texture, code):
    kind = "S" if code == "vc59" else "V"
    for element in model["elements"]:
        if area(element) != "floor":
            continue
        a, b, c, d = map(int, element["faces"]["up"]["uv"])
        for x in range(a-c):
            for y in range(b-d):
                shade = pixel(kind, x, y)
                if code in ("vc67", "vc68"):
                    import math
                    wave = math.sin(x / 4 + y / 11)
                    base = (63, 132, 157) if code == "vc67" else (133, 167, 177)
                    shade = tuple(round(v + 6 * wave) for v in base) + (255,)
                texture.putpixel((c+x, d+y), shade)


if __name__ == "__main__":
    for suffix in ("59", "65", "66", "67", "68", "69"):
        build("1259", suffix, red=False)
