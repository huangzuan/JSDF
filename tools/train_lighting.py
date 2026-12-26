"""Build passenger lighting overrides without changing the original train artwork."""
import copy
import json
from math import floor
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    if not path.exists() or path.read_bytes() != encoded:
        path.write_bytes(encoded)


def add_interior(model):
    groups = {g["name"]: g for g in model["outliner"]}
    if not {"inside", "shell"} <= groups.keys():
        return set()
    elements = {e["uuid"]: e for e in model["elements"]}
    shell = groups["shell"]["children"]
    for uid in shell[:]:
        e = elements.get(uid)
        if e is None:
            continue
        if e["from"][:2] == [-20, -2] and e["to"][:2] == [20, 0]:
            shell.remove(uid)
            groups["inside"]["children"].append(uid)
            e["name"] = "inside"

    names = set()
    for name, group in groups.items():
        if not name.startswith(("door_plus_", "door_minus_")) or name.endswith("_glass"):
            continue
        inner = copy.deepcopy(group)
        inner.update(name=name+"_interior", children=[],
                     uuid=str(uuid5(NAMESPACE_URL, group["uuid"]+"/interior")))
        for uid in group["children"]:
            e = elements.get(uid)
            if e is None:
                continue
            low, high = e["from"], e["to"]
            width, height, depth = (floor(b-a+.5) for a,b in zip(low, high))
            if depth < 2 or height < 1 or width != 1:
                continue
            # A zero-width cuboid reuses the original inward-facing strip of the
            # atlas. Its other face lies behind the original door when viewed outside.
            right = low[0] > 0
            x = high[0] - width - .04 if right else high[0] + .04
            u, v = e["uv_offset"]
            if right:
                # Keep the west face on its original slot. The zero-width
                # cuboid has no north face between east and west anymore.
                u += width
            plane = copy.deepcopy(e)
            plane.update(name=inner["name"], uuid=str(uuid5(NAMESPACE_URL, uid+"/interior")),
                         **{"from": [x, low[1], low[2]], "to": [x, high[1], high[2]]},
                         uv_offset=[u, v], box_uv=True)
            plane["faces"] = {
                face: {"uv": [u+offset, v+depth, u+offset+depth, v+depth+height], "texture": 0}
                for face, offset in (("east", 0), ("west", depth))
            }
            model["elements"].append(plane)
            inner["children"].append(plane["uuid"])
        if inner["children"]:
            model["outliner"].append(inner)
            names.add(name)
    return names


def stage_lighting(pack, output, catalog):
    references = {(m["modelResource"], m["modelPropertiesResource"])
                  for car in catalog["vehicles"] for m in car["models"]}
    models = {}
    used = {}
    for resource, props in sorted(references):
        if resource.startswith("kintetsu5200:"):
            continue
        path = Path("assets") / resource.replace(":", "/", 1)
        if path not in models:
            model = json.loads((pack / path).read_bytes())
            names = add_interior(model)
            models[path] = names
            if names:
                write(output / path, model)
        if models[path]:
            used.setdefault(props, []).append(models[path])
    for resource, groups in used.items():
        path = Path("assets") / resource.replace(":", "/", 1)
        target = output / path
        data = json.loads((target if target.exists() else pack / path).read_bytes())
        names = set.intersection(*groups)
        for part in data["parts"][:]:
            if part.get("doorZMultiplier") and part["names"][0] in names:
                data["parts"].append({**part, "names": [part["names"][0]+"_interior"],
                                      "renderStage": "INTERIOR"})
        write(target, data)
    print("Passenger lighting:", sum(bool(n) for n in models.values()), "models")
