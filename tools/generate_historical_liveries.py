"""Register historical exterior variants using the existing train models."""

import copy
import json
from math import sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ASSETS = Path(__file__).resolve().parents[1] / "train-pack/assets"
CATALOG = ASSETS / "mtr/mtr_custom_resources.json"
NAMESPACE = "kintetsuhistorical"
MARKER = "_historic_"
PAINT = {(243, 238, 227, 255), (147, 32, 54, 255)}
VARIANTS = {
    "touken": ("DH04", "刀剣乱舞ONLINE風", "932036"),
    "spain": ("DH01", "志摩スペイン村 宣伝列車風", "307AAE"),
    "tezukayama": ("DH01", "帝塚山大学号", "2364A3"),
    "debo": ("DH02", "デボ1形復刻塗装", "51332D"),
    "oshawott": ("VC66", "ミジュマルトレイン風", "8ACDE4"),
}


def resource(name):
    return ASSETS / name.replace(":", "/", 1)


def panel_art(style, car, face, driving_end):
    """Draw in vehicle coordinates so the artwork follows the panel UVs."""
    side = face in ("east", "west")
    width = 320 if side else 44
    white = "#f6f3e9"
    canvas = Image.new("RGB", (width, 44), white)
    pen = ImageDraw.Draw(canvas)
    if style == "debo":
        pen.rectangle((0, 0, width, 44), fill="#50312b")
        for y in (6, 31):
            pen.line((0, y, width, y), fill="#b99559")
        for x in (range(16, width, 48) if side else (22,)):
            pen.polygon([(x, 33), (x+3, 36), (x, 39), (x-3, 36)], outline="#d3ae66")
    elif style == "tezukayama":
        blue = "#2264a2"
        dark_car = car % 2 == 0
        pen.rectangle((0, 0, width, 44), fill=blue if dark_car else white)
        for x in range(-10, width, 48):
            pen.polygon([(x, 30), (x+12, 18), (x+24, 30), (x+12, 42)],
                        fill=white if dark_car else blue)
        if side:
            font = ImageFont.truetype(str(next(Path("/System/Library/Fonts").glob("* W6.ttc"))), 8)
            pen.text((160, 30), "帝塚山大学", font=font, anchor="mm",
                     fill=white if dark_car else blue, stroke_width=1,
                     stroke_fill=blue if dark_car else white)
    elif style == "spain":
        if driving_end and car == 0:
            pen.rectangle((0, 0, width, 44), fill="#267db3")
        elif driving_end or car % 2 == 0:
            colors = ("#f0c752", "#3279ab", "#f8f0df", "#54a69e", "#ce6352")
            for x in range(0, width, 7):
                for y in range(0, 44, 7):
                    pen.rectangle((x, y, x+5, y+5), fill=colors[(x//7+2*(y//7)+car) % 5])
        else:
            pen.rectangle((0, 0, width, 44), fill="#8ed0e2")
            for x in range(0, width, 14):
                y = 22 + ((x//14+car) % 4)*3
                pen.rectangle((x, y, x+11, 44), fill="#fae7bd")
                pen.polygon([(x-1, y), (x+5, y-5), (x+12, y)], fill="#bb573e")
                pen.rectangle((x+4, y+6, x+7, y+10), fill="#527e94")
    elif style == "oshawott":
        for x in range(width):
            crest = 28 + round(4*sin(x/18+car))
            pen.line((x, crest, x, 43), fill="#8bcfe6")
            pen.line((x, crest+10, x, 43), fill="#54abd0")
        for x in range(12, width, 31):
            pen.ellipse((x, 10+(x//31)%3*5, x+3, 14+(x//31)%3*5), outline="#70bfd9")
            pen.pieslice((x, 29, x+10, 40), 180, 360, fill="#f3db9b")
            pen.line((x+5, 30, x+5, 34), fill="#b59259")
    else:
        pen.rectangle((0, 9, width, 39), fill="#932036")
        colors = ("#efc775", "#81a899", "#c9a8ba", "#e6a489", "#a1b6d5", "#d4d9a4")
        for x in range(8, width, 28):
            y = 18 + (x//28+car)%3*4
            pen.ellipse((x, y, x+11, y+11), outline=colors[car])
            pen.line((x+2, y+9, x+9, y+2), fill="#fff4dc", width=2)
            pen.line((x+2, y+6, x+5, y+9), fill=colors[car])
    return canvas


def paint(model, original, style, car, number):
    texture = original.copy()
    source, target = original.load(), texture.load()
    end_signs = [e["origin"][2] for e in model["elements"] if e["name"] == "front_dest"]
    designs = {
        face: panel_art(style, car, face, any(z*sign > 0 for z in end_signs))
        for face, sign in (("east", 0), ("west", 0), ("north", -1), ("south", 1))
    }
    painted = set()
    for element in model["elements"]:
        name = element["name"]
        if name != "shell" and not name.startswith("door_"):
            continue
        x, y, z = element["from"]
        right, top, far = element["to"]
        if top <= 0 or y >= 43:
            continue
        for face, design in designs.items():
            if face not in element["faces"]:
                continue
            side = face in ("east", "west")
            if side and ((face == "east" and right < 20) or (face == "west" and x > -20)):
                continue
            if not side and (far < 148 if face == "south" else z > -148):
                continue
            uv = tuple(map(int, element["faces"][face]["uv"]))
            a, b, c, d = uv
            key = (face, uv)
            if key in painted:
                continue
            painted.add(key)
            art = design.load()
            low, high = (z, far) if side else (x, right)
            for j in range(min(b, d), max(b, d)):
                height = top - (top-y)*(j+.5-b)/(d-b)
                row = max(0, min(43, 43-int(height)))
                for i in range(min(a, c), max(a, c)):
                    if source[i, j] in PAINT:
                        u = (i+.5-a)/(c-a)
                        if face in ("east", "north"):
                            u = 1-u
                        offset = low + u*(high-low)
                        col = max(0, min(design.width-1, int(offset)+design.width//2))
                        target[i, j] = art[col, row] + (255,)
    if number is not None:
        for element in model["elements"]:
            x, y, z = element["from"]
            right, top, far = element["to"]
            if element["name"] != "shell":
                continue
            faces = ()
            if y == 32.4:
                faces = ("north", "south")
            elif (y, top, z, far) in ((5, 7, -3, 3), (3, 8, -8, 8)):
                faces = ("east", "west")
            for face in faces:
                a, b, c, d = map(int, element["faces"][face]["uv"])
                plate = Image.new("RGB", (52, 15), "#50312b" if style == "debo" else "#f5f1e6")
                ImageDraw.Draw(plate).text((26, 7), str(number), anchor="mm",
                                          font=ImageFont.load_default(size=15),
                                          fill="#e7c389" if style == "debo" else "#183956")
                texture.paste(plate.resize((c-a, d-b), Image.Resampling.LANCZOS), (a, b))
    return texture


def main():
    catalog = json.loads(CATALOG.read_text())
    vehicles = catalog["vehicles"]
    formations = catalog["train_formations"]
    vehicles[:] = [v for v in vehicles if MARKER not in v["id"]]
    formations[:] = [f for f in formations if MARKER not in f["prefix"]]
    original_formations = list(formations)
    output = ASSETS / NAMESPACE / "textures"
    output.mkdir(parents=True, exist_ok=True)

    for style, (unit, title, color) in VARIANTS.items():
        base_prefix = "kintetsu_1259_vc66_" if unit == "VC66" else "kintetsu_5800set_dh04_"
        base_vehicles = [v for v in vehicles if v["id"].startswith(base_prefix) and MARKER not in v["id"]]
        remap, textures = {}, set()
        for template in base_vehicles:
            vehicle = copy.deepcopy(template)
            ref = vehicle["models"][0]
            model = json.loads(resource(ref["modelResource"]).read_text())
            original_texture = ref["textureResource"]
            stem = resource(original_texture).stem
            number = None
            if unit == "VC66":
                car = int(any(flag in stem for flag in ("cab_b", "link_b")))
            else:
                old_number = int(stem.split("_")[-1])
                car = 58 - old_number//100
                number = old_number - 4 + int(unit[-2:])
                vehicle["name"] = vehicle["name"].replace(str(old_number), str(number))
            texture_name = f"{style}_{number if number is not None else stem}.png"
            if texture_name not in textures:
                with Image.open(resource(original_texture)) as original:
                    variant = paint(model, original.convert("RGBA"), style, car, number)
                variant.save(output / texture_name)
                textures.add(texture_name)
            ref["textureResource"] = f"{NAMESPACE}:textures/{texture_name}"
            old_id = template["id"]
            vehicle["id"] = old_id.replace(base_prefix, base_prefix.rstrip("_")+MARKER+style+"_")
            if number is not None:
                vehicle["id"] = vehicle["id"].removesuffix(str(old_number))+str(number)
            remap[old_id] = vehicle["id"]
            vehicle["tags"] = [
                tag.replace(base_prefix, base_prefix.rstrip("_")+MARKER+style+"_")
                for tag in vehicle["tags"]
            ]
            if unit == "VC66":
                vehicle["name"] = vehicle["name"].replace("VC66 標準塗装", f"VC66 {title}")
            else:
                vehicle["name"] = vehicle["name"].replace("DH04", f"{unit} {title}")
            vehicle["description"] = f"{unit} {title}"
            vehicle["color"] = color
            vehicles.append(vehicle)

        for template in original_formations:
            if not template["prefix"].startswith(base_prefix):
                continue
            formation = copy.deepcopy(template)
            key = formation["prefix"]
            formation["prefix"] = remap.get(
                key, key.replace(base_prefix, base_prefix.rstrip("_")+MARKER+style+"_")
            )
            for item in formation["items"]:
                item["id"] = remap[item["id"]]
            formations.append(formation)
        print(f"{unit} {title}: {len(remap)} entries, {len(textures)} textures")

    CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
