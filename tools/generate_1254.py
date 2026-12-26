"""Generate the renewed VC54 set and its coupled cab variants."""
import json
from generate_1249 import build, src, save


def customize(model, vehicle, target):
    vehicle["name"] = vehicle["name"].replace("更新仕様 LCD", "A更新 LCD")
    vehicle["description"] = "近鉄 大阪線・名古屋線系統 1254系 VC54 A更新 LCD"
    ref = vehicle["models"][0]
    template = ref["modelPropertiesResource"].split("/")[-1]
    props = json.loads((src / "properties" / template).read_text())
    for part in props["parts"]:
        face = part["names"][0]
        if face in ("front_dest", "side_dest"):
            part.update(
                displayType="ROUTE_COLOR",
                displayDefaultText="vc60:" + face.split("_")[0],
                displayXPadding=0,
                displayYPadding=0,
            )
    # Clear the gangway area of the buffer pieces used by the donor model.
    omit = {(300, 285), (309, 285), (290, 285), (295, 285)}
    removed = {element["uuid"] for element in model["elements"] if tuple(element["uv_offset"]) in omit}
    model["elements"] = [element for element in model["elements"] if element["uuid"] not in removed]
    for group in model["outliner"]:
        group["children"] = [child for child in group["children"] if child not in removed]
    properties = target / "properties"
    properties.mkdir(exist_ok=True)
    name = template.replace("ve52", "vc54")
    save(properties / name, props)
    ref["modelPropertiesResource"] = f"{target.name}:properties/{name}"


if __name__ == "__main__":
    build("1254", "54", red=False)
