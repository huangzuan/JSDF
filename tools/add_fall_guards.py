"""Apply half-height external guards to the connected ends of train models."""
import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
from PIL import Image
import numpy as np

ASSETS = Path(__file__).resolve().parents[1] / "train-pack/assets"
MARKER = "fall_guard"
GUARD_EXTENSION_SCALE = 0.75
FACES = ("north", "south", "east", "west", "up", "down")


def resource(name):
    return ASSETS / name.replace(":", "/", 1)


def dark_uvs(texture):
    with Image.open(texture) as atlas:
        colors = np.asarray(atlas.convert("RGBA"), dtype=np.int32)
        rgb = colors[:,:,:3]
        eligible = (colors[:,:,3] == 255) & (rgb.max(axis=2) <= 110)
        result = []
        for target in (33, 72):
            score = ((rgb - target)**2).sum(axis=2)
            score[~eligible] = 1_000_000
            y, x = map(int, np.unravel_index(score.argmin(), score.shape))
            result.append([x,y,x+1,y+1])
        return result


def add_guards(model, reference, uv):
    shell = next(group for group in model["outliner"] if group["name"] == "shell")
    previous = {e["uuid"] for e in model["elements"] if e.get("guard_marker") == MARKER}
    model["elements"] = [e for e in model["elements"] if e["uuid"] not in previous]
    shell["children"] = [child for child in shell["children"] if child not in previous]
    front = {1 if e["origin"][2] > 0 else -1 for e in model["elements"] if e["name"] == "front_dest"}
    coupled = Path(reference).stem.startswith(("link_a", "link_b"))
    for end in (-1,1):
        if end in front and not coupled:
            continue
        for side in (-1,1):
            for fold in range(-1,6):
                start = 152.6 if coupled and end == (-1 if "link_a" in reference else 1) else 154.8
                inward = 0.95 if fold % 2 == 0 else 0.52
                outer_x = 21.55 + (0.25 if fold % 2 == 0 else 0)
                if fold < 0:
                    x0,x1 = sorted((side*19.3, side*21.8))
                    z0,z1 = sorted((end*(start-3.5), end*(start+.15)))
                else:
                    x0,x1 = sorted((side*(21.55-inward), side*outer_x))
                    z0,z1 = sorted((end*(start+fold*(159.7-start)*GUARD_EXTENSION_SCALE/6),end*(start+(fold+1)*(159.7-start)*GUARD_EXTENSION_SCALE/6)))
                uid = str(uuid5(NAMESPACE_URL,f"{reference}/{MARKER}/{end}/{side}/{fold}"))
                model["elements"].append({
                    "name":"shell", "type":"cube", "uuid":uid, "origin":[0,0,0],
                    "guard_marker":MARKER, "uv_offset":[0,0], "box_uv":False, "autouv":0,
                    "from":[x0,1,z0], "to":[x1,11,z1],
                    "faces":{face:{"uv":uv[0 if fold%2 else 1],"texture":0} for face in FACES},
                })
                shell["children"].append(uid)


def main():
    catalog = json.loads((ASSETS / "mtr/mtr_custom_resources.json").read_text())
    references = {}
    for vehicle in catalog["vehicles"]:
        for ref in vehicle["models"]:
            name = ref["modelResource"]
            if name.startswith("kintetsu"):
                references[name] = ref["textureResource"]
    cache = {}
    for name, texture in references.items():
        path = resource(name)
        model = json.loads(path.read_text())
        if texture not in cache:
            cache[texture] = dark_uvs(resource(texture))
        # The connected-end fall guards were removed from the project.
        model["elements"] = [e for e in model["elements"] if e.get("guard_marker") != MARKER]
        for group in model.get("outliner", []):
            if group.get("name") == "shell":
                removed = {e["uuid"] for e in model.get("elements", []) if e.get("guard_marker") == MARKER}
                group["children"] = [child for child in group.get("children", []) if child not in removed]
        path.write_text(json.dumps(model,ensure_ascii=False,separators=(",",":")))
    print(f"Installed connected-end guards in {len(references)} models")


if __name__ == "__main__":
    main()
