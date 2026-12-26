"""Five requested 1437/1440 series formations in the standard paint."""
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
    kind = "V" if code in {"vw41", "vw43"} else "B"
    for element in model["elements"]:
        if area(element) == "floor":
            a,b,c,d = map(int, element["faces"]["up"]["uv"])
            for x in range(a-c):
                for y in range(b-d):
                    texture.putpixel((c+x,d+y),pixel(kind,x,y))


if __name__ == "__main__":
    for suffix in ("39", "40", "41", "42", "43"):
        build("1440" if suffix == "40" else "1437", suffix, red=suffix == "42")
