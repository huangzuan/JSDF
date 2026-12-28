"""Updated 1220 series: VC21–23, with compact LCD and A-pattern flooring."""
import base64
import copy
import io
import json

from PIL import Image, ImageColor

from generate_5800_sets import assets, mark, save
from train_floors import area, pixel

SOURCE = "kintetsu_1253_vc61"
TARGET = assets / "kintetsu1220"
ROLES = ("cab_1", "cab_2", "link_a", "link_b")


def partition_windows(model, texture):
    """Square observation windows with rounded seals, based on the VC22 interior."""
    offset = 352
    for e in model["elements"]:
        x, y, z = e["from"]
        X, Y, Z = e["to"]
        if e["name"] not in ("glass", "inside") or abs(z+Z) not in (241, 253) or Z-z != 1:
            continue
        if min(abs(x), abs(X)) < 7:
            continue
        if e["name"] == "glass" and (y, Y) == (15, 29):
            e["from"][1], e["to"][1] = 16, 27
        elif (y, Y) == (14, 15):
            e["from"][1], e["to"][1] = 15, 16
        elif (y, Y) == (29, 30):
            e["from"][1], e["to"][1] = 27, 28
        elif (y, Y) == (14, 30) and X-x == 1:
            e["from"][1], e["to"][1] = 15, 28
        elif (y, Y) == (0, 14):
            e["to"][1] = 15
        elif (y, Y) == (30, 37):
            e["from"][1] = 28
        else:
            continue
        w = X-x
        h = e["to"][1] - e["from"][1]
        a, b = offset, 990
        offset += 2*w+3
        assert offset <= texture.width and not texture.crop((a,b,offset,b+h+1)).getbbox()
        e["uv_offset"] = [a, b]
        for face, rect in {
            "east": (0,1,1,h+1), "north": (1,1,w+1,h+1),
            "west": (w+1,1,w+2,h+1), "south": (w+2,1,2*w+2,h+1),
            "up": (w+1,1,1,0), "down": (2*w+1,0,w+1,1),
        }.items():
            uv = e["faces"][face]["uv"]
            old = texture.crop((min(uv[0::2]), min(uv[1::2]), max(uv[0::2]), max(uv[1::2])))
            l,t,r,d = rect
            tile = old.resize((abs(r-l),abs(d-t)), 0)
            if e["name"] == "glass" and face in ("north", "south"):
                for i in (0,w-1):
                    for j in (0,h-1):
                        tile.putpixel((i,j), (65,66,64,255))
            texture.paste(tile,(a+min(l,r),b+min(t,d)))
            e["faces"][face]["uv"] = [a+l,b+t,a+r,b+d]


def paint(model, texture, number, red):
    partition_windows(model, texture)
    for element in model["elements"]:
        x, y, z = element["from"]
        X, Y, Z = element["to"]
        if area(element) == "floor":
            right, bottom, left, top = element["faces"]["up"]["uv"]
            for u in range(left, right):
                for v in range(top, bottom):
                    texture.putpixel((u, v), pixel("A", u-left, v-top))
        # The 1220's round lamp sits inside a light-coloured square recess.
        if tuple(element["uv_offset"]) in ((468, 510), (523, 363), (534, 363)):
            for face in ("north", "south"):
                a, b, c, d = element["faces"][face]["uv"]
                for u in range(a, c):
                    for v in range(b, d):
                        radius = ((u + .5 - (a+c)/2)**2 + (v + .5 - (b+d)/2)**2)**.5
                        if c-a == 6:
                            color = "#d8d5cd" if radius > 2.7 else "#888985"
                        elif radius > 1.9:
                            color = (0, 0, 0, 0)
                        elif element["name"] == "headlamp":
                            color = "#fff5d7" if radius < 1.3 else "#d4cbb5"
                        else:
                            color = "#353536" if radius < 1.3 else "#eeeeea"
                        texture.putpixel((u, v), ImageColor.getcolor(color, "RGBA") if isinstance(color, str) else color)
        if element["name"] != "shell":
            continue
        if y == 32.4 or (y == 5 and z == -5 and Z == 5):
            for face in ("north", "south") if y == 32.4 else ("east", "west"):
                a, b, c, d = element["faces"][face]["uv"]
                texture.paste("#f3eee3", (a, b, c, d))
                mark(texture, (a, b, c-a, d-b), number, "#531322")
        if abs(z) > 145 and ((x in (-7, 6) and y == 1 and Y == 34)
                             or (x == -7 and X == 7 and y in (0, 33))
                             or (x in (-9, 7) and y == 0 and Y == 33)
                             or (x == -9 and X == 9 and y == 33)):
            light, shade = ("#ae3046", "#71182b") if red else ("#828488", "#535559")
            for face, data in element["faces"].items():
                a, b, c, d = data["uv"]
                texture.paste(light if face in ("north", "south") else shade,
                              (min(a,c), min(b,d), max(a,c), max(b,d)))


def main():
    path = assets / "mtr/mtr_custom_resources.json"
    catalog = json.loads(path.read_bytes())
    vehicles = {v["id"]: v for v in catalog["vehicles"]}
    for folder in ("models", "textures", "properties"):
        (TARGET / folder).mkdir(parents=True, exist_ok=True)
    for suffix in ("21", "22", "23"):
        code = "vc" + suffix
        prefix = "kintetsu_1220_" + code
        for field, key in (("vehicles", "id"), ("train_formations", "prefix")):
            catalog[field] = [v for v in catalog[field] if not v[key].startswith(prefix + "_")
                              and v[key] != prefix]
        for role in ROLES:
            car = copy.deepcopy(vehicles[SOURCE + "_" + role])
            number = ("12" if role in ("cab_1", "link_a") else "13") + suffix
            car["id"] = prefix + "_" + role
            car["tags"] = [tag.replace(SOURCE, prefix) for tag in car["tags"]]
            car["name"] = car["name"].split(" 【")[0].replace("1253系", "1220系").replace(
                "VC61", code.upper()).replace("1261", number).replace("1361", number)
            car["description"] = "近鉄 大阪線 1220系 " + code.upper() + " 更新車 LCD"
            ref = car["models"][0]
            files = {}
            for key in ("modelResource", "textureResource", "modelPropertiesResource"):
                source = assets / ref[key].replace(":", "/", 1)
                dest = TARGET / source.parent.name / source.name.replace("vc61", code)
                files[key] = source, dest
                ref[key] = "kintetsu1220:" + str(dest.relative_to(TARGET))
            source, dest = files["modelResource"]
            model = json.loads(source.read_bytes())
            texture = Image.open(files["textureResource"][0]).convert("RGBA")
            paint(model, texture, number, suffix == "21")
            buffer = io.BytesIO()
            texture.save(buffer, "PNG")
            png = files["textureResource"][1]
            png.write_bytes(buffer.getvalue())
            model["name"] = model["model_identifier"] = dest.stem
            model["textures"][0].update(name=png.name, source="data:image/png;base64," +
                                        base64.b64encode(buffer.getvalue()).decode())
            save(dest, model)
            source, dest = files["modelPropertiesResource"]
            dest.write_bytes(source.read_bytes())
            catalog["vehicles"].append(car)
        catalog["train_formations"].append({"prefix": prefix, "items": [
            {"id": prefix + "_cab_1", "whitelisted_cars": "1"},
            {"id": prefix + "_cab_2", "whitelisted_cars": "2"}]})
    save(path, catalog)


if __name__ == "__main__":
    main()
