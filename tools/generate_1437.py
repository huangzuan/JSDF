"""Selected 1437/1440 series formations in the standard paint."""
import json
from generate_1249 import build, src, save
from train_floors import area, pixel

LCD_SETS = {"vw39", "vw41"}


def customize(model, vehicle, target, code):
    has_lcd = code in LCD_SETS
    label = "標準塗装 車内LCD" if has_lcd else "標準塗装 車内LED"
    vehicle["name"] = vehicle["name"].replace("更新仕様 LCD", label)
    series = target.name.removeprefix("kintetsu")
    vehicle["description"] = f"近鉄 {series}系 {code.upper()} {label}"
    ref = vehicle["models"][0]
    properties = target / "properties"
    properties.mkdir(exist_ok=True)
    template = ref["modelPropertiesResource"].split("/")[-1]
    if has_lcd:
        # The compact early LCD is already modelled for VC61.
        donor_dir = src.parent / "kintetsu1253"
        model_file = ref["modelResource"].split("/")[-1].replace("ve52","vc61")
        donor = json.loads((donor_dir / "models" / model_file).read_text())
        groups = {"inside", "next_station_led", "k1620_header", "next_station_lcd"}
        for field in ("outliner", "elements"):
            model[field] = [e for e in model[field] if e["name"] not in groups] + [
                e for e in donor[field] if e["name"] in groups]
        props = json.loads((donor_dir / "properties" / template.replace("ve52","vc61")).read_text())
    else:
        props = json.loads((src / "properties" / template.replace("ve52","ve58")).read_text())
    name = template.replace("ve52", code)
    save(properties / name, props)
    ref["modelPropertiesResource"] = f"{target.name}:properties/{name}"


def paint_floor(model, texture, code):
    kind = "V" if code in {"vw41", "vw43", "vw45"} else "B"
    for element in model["elements"]:
        if area(element) == "floor":
            a,b,c,d = map(int, element["faces"]["up"]["uv"])
            for x in range(a-c):
                for y in range(b-d):
                    texture.putpixel((c+x,d+y),pixel(kind,x,y))


def small_partition_windows(model, texture, filename):
    # VW45 has smaller apertures. Raise the side sills and retain the original door window.
    plane = (120 if filename.startswith("link") else 126) * (-1 if "_a_" in filename else 1)
    elements = [e for e in model["elements"] if e["name"] in ("inside", "glass")
                and e["from"][2] <= plane <= e["to"][2] and e["to"][2] - e["from"][2] == 1
                and abs(e["from"][2] + e["to"][2]) == 2 * abs(plane) + 1]
    offset = 352
    for e in elements:
        x, y, z = e["from"]
        X, Y, Z = e["to"]
        if e["name"] == "glass" and (y, Y) == (15, 29):
            e["from"][0] += 2
            e["to"][0] -= 2
            e["from"][1] = 19
        elif e["name"] == "inside" and (y, Y) == (14, 30) and X-x == 1:
            e["from"][1] = 18
            if abs(x) > abs(X):
                e["to"][0] += 2
            else:
                e["from"][0] -= 2
        elif e["name"] == "inside" and (y, Y) == (14, 15) and X-x == 11:
            e["from"][1], e["to"][1] = 18, 19
        elif e["name"] == "inside" and (y, Y) == (0, 14) and X-x == 12:
            e["to"][1] = 18
        elif (y, Y) not in ((14, 30), (29, 30), (30, 37), (2, 14), (0, 2)):
            continue
        w = e["to"][0] - e["from"][0]
        h = e["to"][1] - e["from"][1]
        a, b = offset, 990
        offset += 2*w + 3
        assert offset < texture.width and b+h+1 <= texture.height
        assert not texture.crop((a, b, offset, b+h+1)).getbbox()
        e["uv_offset"] = [a, b]
        for face, rect in {
            "east": (0,1,1,h+1), "north": (1,1,w+1,h+1),
            "west": (w+1,1,w+2,h+1), "south": (w+2,1,2*w+2,h+1),
            "up": (w+1,1,1,0), "down": (2*w+1,0,w+1,1),
        }.items():
            l,t,r,d = rect
            left, top = a+min(l,r), b+min(t,d)
            width, height = abs(r-l), abs(d-t)
            for j in range(height):
                for i in range(width):
                    if e["name"] == "glass":
                        color = (55, 76, 80, 105)
                        if i == 0 or j == 0 or i == width-1 or j == height-1:
                            color = (47, 51, 50, 255)
                        elif i == 1 and j < height//2:
                            color = (141, 164, 162, 92)
                    else:
                        metal = (y, Y) in ((14, 30), (14, 15), (29, 30), (0, 2))
                        base = (151, 151, 143) if metal else (208, 199, 181)
                        if not metal and X-x == 14:
                            base = (186, 180, 167)
                        shade = (i*7+j*3)%5 - 2
                        if metal:
                            shade += 19 if j == 0 or i == 0 else -22 if j == height-1 or i == width-1 else 0
                        elif j == 0:
                            shade += 4
                        color = tuple(c+shade for c in base) + (255,)
                    texture.putpixel((left+i, top+j), color)
            e["faces"][face]["uv"] = [a+l,b+t,a+r,b+d]


if __name__ == "__main__":
    for suffix in ("39", "40", "41", "42", "43", "45"):
        build("1440" if suffix == "40" else "1437", suffix, red=suffix == "42")
