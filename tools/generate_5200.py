"""Generate the 5200 series three-door cars and gangway cabs."""
import base64
import copy
import json
import random
from math import atan2, cos, degrees, floor, hypot, pi, sin

from uuid import NAMESPACE_URL, uuid5

from PIL import Image, ImageDraw

from generate_1230 import ASSETS, CATALOG, paint_number, path_for
from generate_5800_sets import mark, save

TARGET = ASSETS / "kintetsu5200"
PREFIX = "kintetsu_5200"
SETS = {"VX01": PREFIX, "VX03": PREFIX + "_vx03", "VX04": PREFIX + "_vx04", "VX05": PREFIX + "_vx05"}
# Keep existing selector IDs for saved consists. Both middle cars are motors.
ROLES = {
    "cab_a": ("cab_a", 5151), "motor": ("motor", 5251),
    "trailer": ("motor", 5201), "cab_b": ("cab_b", 5101),
    "link_a": ("cab_a", 5151), "link_b": ("cab_b", 5101),
}


def body_z(z):
    # Collapse the surplus centre bay and fourth doorway, keeping door width.
    if z < -96 or z > 96:
        return z
    if z < -48:
        return -96 + (z + 96) * 1.75
    if z < -24:
        return z + 36
    if z < 48:
        return 12
    return 12 + (z - 48) * 1.75


def toilet_parts():
    """Select the interior parts added to the 5800 toilet variant."""
    folder = ASSETS / "kintetsu5800/models"
    ordinary = json.loads((folder / "trailer_cross.bbmodel").read_bytes())
    toilet = json.loads((folder / "trailer_wc_cross.bbmodel").read_bytes())

    def geometry(element):
        return element["name"], tuple(element["from"]), tuple(element["to"])

    ordinary_parts = {geometry(element) for element in ordinary["elements"]}
    return [element for element in toilet["elements"]
            if element["name"] == "inside" and geometry(element) not in ordinary_parts]


def add_toilet(model, elements, role, rear_sign, donor_parts):
    """Use the 5800 enclosure on the mountain side at the VX01 inner end."""
    children = next(group["children"] for group in model["outliner"] if group["name"] == "inside")
    for donor in donor_parts:
        part = copy.deepcopy(donor)
        part["uuid"] = str(uuid5(NAMESPACE_URL, f"VX01/{role}/wc/{donor['uuid']}"))
        part["from"][0], part["to"][0] = -donor["to"][0], -donor["from"][0]
        part["origin"][0] = -donor["origin"][0]
        part["faces"]["east"], part["faces"]["west"] = part["faces"]["west"], part["faces"]["east"]
        if rear_sign > 0:
            part["from"][2], part["to"][2] = -donor["to"][2], -donor["from"][2]
            part["origin"][2] = -donor["origin"][2]
            part["faces"]["north"], part["faces"]["south"] = part["faces"]["south"], part["faces"]["north"]
        elements.append(part)
        children.append(part["uuid"])


DONOR_SEAT_STARTS = (-92, -76, -60, -20, -4, 12, 52, 68, 84)


def is_donor_seat(element):
    if element["name"] != "inside":
        return False
    x, y, z = element["from"]
    right, top, end = element["to"]
    return (5 <= min(abs(x), abs(right)) and max(abs(x), abs(right)) <= 19
            and 0 <= y and top <= 18
            and any(start <= z <= end <= start + 8 for start in DONOR_SEAT_STARTS))


def add_cross_seats(model, elements, texture, role):
    """Fit five rows of reversible twin seats into each door bay."""
    draw = ImageDraw.Draw(texture)
    for index, color in enumerate(("#87443f", "#a65b52", "#b66b62", "#494647", "#b5a79b", "#fffaf1", "#766961", "#e6e3dc", "#afaba2")):
        draw.rectangle((960+4*index, 836, 963+4*index, 839), fill=color)
    children = next(group["children"] for group in model["outliner"] if group["name"] == "inside")
    # Use the same layout for the ordinary and coupled version of each cab.
    seat_layout = random.Random(role.replace("link_", "cab_"))
    rows = []
    for bay in (-54, 54):
        for side in (-1, 1):
            directions = [seat_layout.choice((-1, 1)) for _ in range(5)]
            pair = seat_layout.randrange(4)
            directions[pair:pair+2] = [1, -1]
            rows.extend((bay + (row-2)*14.56, side, direction)
                        for row, direction in enumerate(directions))
    if role not in ("motor", "trailer"):
        rear_sign = 1 if role.endswith("_a") else -1
        rows.extend(((rear_sign*129, 1, rear_sign),
                     (rear_sign*143.56, 1, -rear_sign)))
    for z, side, direction in rows:

        def box(label, x1, y1, z1, x2, y2, z2, material):
            left, right = sorted((side*x1, side*x2))
            near, far = sorted((direction*z1, direction*z2))
            u = 960 + 4*material
            uid = str(uuid5(NAMESPACE_URL, f"VX01/{role}/seat/{z}/{side}/{label}"))
            elements.append({"name": "inside", "type": "cube", "uuid": uid,
                             "from": [left, y1, z+near], "to": [right, y2, z+far],
                             "origin": [0, 0, 0], "box_uv": False,
                             "faces": {face: {"uv": [u, 836, u+3, 839], "texture": 0}
                                       for face in ("north", "south", "east", "west", "up", "down")}})
            children.append(uid)

        # End screens sit between the outermost seat and the doorway.
        end = 1 if z > 0 else -1
        if abs(z) < 30 or abs(z) == 129:
            end = -end
        if abs(z) < 30 or 80 < abs(z) < 90 or abs(z) == 129:
            offset = end * direction * 6.5
            def panel(label, x1, y1, x2, y2, material, depth=1):
                box(label, x1, y1, offset-depth/2, x2, y2, offset+depth/2, material)

            panel("screen base", 4, 0, 19, 6, 6)
            panel("screen face", 4, 6, 19, 20, 7)
            panel("screen pad", 5, 15, 18, 19, 0, 2)
            for x in (4, 18):
                panel(f"screen edge {x}", x, 6, x+1, 20, 8, 2)
                panel(f"rail post {x}", x, 20, x+1, 22, 8)
            panel("top rail", 4, 22, 19, 23, 8)

        box("pedestal", 6, 0, -3, 18, 4, 3, 3)
        box("base", 5, 4, -4, 18, 5, 4, 6)
        box("cushion", 5, 5, -4, 18, 7, 4, 1)
        box("lip", 5, 5, 4, 18, 6, 5, 0)
        box("back", 5, 7, -4, 18, 15, -2, 1)
        box("shoulder", 5, 15, -4, 18, 17, -2, 0)
        for index, left in enumerate((5, 12)):
            box(f"headrest{index}", left, 17, -4, left+6, 19, -2, 1)
            box(f"top{index}", left+.5, 19, -4, left+5.5, 20, -2, 2)
            for label, edge in (("front", -1.94), ("rear", -4.06)):
                box(f"linen {label}{index}", left+1, 15, edge, left+5, 20, edge, 5)
            box(f"linen top{index}", left+1, 20.05, -4, left+5, 20.05, -2, 5)
        box("aisle armrest support", 4, 4, -3, 5, 10, 4, 6)
        box("upholstered armrest", 3.8, 5, -3, 4.8, 10, 4, 1)
        box("armrest trim", 4, 10, -3, 5, 11, 4, 4)
        box("window armrest", 18, 5, -3, 19, 10, 4, 1)
        box("window trim", 18, 10, -3, 19, 11, 4, 4)


def join_side_panels(model):
    """Keep each unbroken eave and skirt as one cuboid in the MTR mesh."""
    strips = {}
    for e in model["elements"]:
        x, y, z = e["from"]
        right, top, end = e["to"]
        if e["name"] != "shell" or end-z < 1 or min(abs(x), abs(right)) < 19:
            continue
        if (y, top) not in ((0, 10), (10, 16), (32, 34), (34, 38), (36, 40)):
            continue
        if max(abs(x), abs(right)) != 22 or right-x > 2:
            continue
        key = (x, right, y, top, tuple(e.get("rotation", [])), tuple(e["origin"]))
        strips.setdefault(key, []).append(e)
    removed = set()
    for panels in strips.values():
        panels.sort(key=lambda e: e["from"][2])
        previous = panels[0]
        for panel in panels[1:]:
            if abs(panel["from"][2] - previous["to"][2]) < .001:
                previous["to"][2] = panel["to"][2]
                removed.add(panel["uuid"])
            else:
                previous = panel
    model["elements"] = [e for e in model["elements"] if e["uuid"] not in removed]
    for group in model["outliner"]:
        group["children"] = [uid for uid in group["children"] if uid not in removed]


def light_passenger_surfaces(model, props):
    """Light the visible floor and the cabin-facing side of each animated door."""
    groups = {group["name"]: group for group in model["outliner"]}
    elements = {element["uuid"]: element for element in model["elements"]}
    shell = groups["shell"]["children"]
    for uid in shell[:]:
        e = elements[uid]
        if e["from"][:2] == [-20, -2] and e["to"][:2] == [20, 0]:
            shell.remove(uid)
            groups["inside"]["children"].append(uid)
            e["name"] = "inside"
    for part in props["parts"][:]:
        name, = part["names"]
        if not name.startswith(("door_plus_", "door_minus_")) or name.endswith("_glass"):
            continue
        inside_name = f"{name}_interior"
        original = groups[name]
        inside = copy.deepcopy(original)
        inside.update(name=inside_name, uuid=str(uuid5(NAMESPACE_URL, f"{inside_name}/group")), children=[])
        for uid in original["children"]:
            element = elements[uid]
            inward = "west" if element["from"][0] > 0 else "east"
            face = element["faces"].pop(inward, None)
            if face is None:
                continue
            inner = copy.deepcopy(element)
            inner.update(name=inside_name, uuid=str(uuid5(NAMESPACE_URL, f"{uid}/inside")),
                         faces={inward: face})
            model["elements"].append(inner)
            inside["children"].append(inner["uuid"])
        if inside["children"]:
            model["outliner"].append(inside)
            props["parts"].append({**part, "names": [inside_name], "renderStage": "INTERIOR"})


def mtr_box_atlas(model, source, retro=False):
    """Bake authored face UVs into the box UV layout actually read by MTR."""
    size = 2048
    atlas = Image.new("RGBA", (size, 1024))
    tiles = {}
    for element in model["elements"]:
        faces = element["faces"]
        w, h, d = (floor(high-low+.5) for low, high in zip(element["from"], element["to"]))
        if not faces or element["name"] == "floor_area":
            element["uv_offset"] = [0, 0]
            continue
        # Offsets and dimensions below match Minecraft cuboid UVs, including
        # the reversed top and bottom rectangles used by Blockbench.
        rects = {"east": (0,d,d,d+h), "north": (d,d,d+w,d+h),
                 "west": (d+w,d,2*d+w,d+h), "south": (2*d+w,d,2*d+2*w,d+h),
                 "up": (d+w,d,d,0), "down": (d+2*w,0,d+w,d)}
        paint = retro and not element["name"].endswith(("_interior", "_glass")) and element["name"].startswith(("shell", "door_plus", "door_minus"))
        bottom = element["from"][1] if paint else None
        key = (w, h, d, bottom, tuple((name, tuple(face["uv"])) for name, face in sorted(faces.items())))
        tiles.setdefault(key, (rects, []))[1].append(element)

    x = y = 1
    row_height = 0
    for (w, h, d, paint_y, face_uvs), (rects, elements) in sorted(
            tiles.items(), key=lambda item: item[0][1] + item[0][2], reverse=True):
        width, height = 2*(w+d), h+d
        if x+width+1 >= size:
            x, y, row_height = 1, y+row_height+2, 0
        if y+height+1 >= atlas.height:
            raise ValueError("VX01 texture atlas is full")
        for name, (u1, v1, u2, v2) in face_uvs:
            a,b,c,e = rects[name]
            # A degenerate face has no area in the rounded MTR cuboid.
            if a == c or b == e:
                continue
            left, right = sorted((u1,u2))
            top, bottom = sorted((v1,v2))
            tile = source.crop((floor(left), floor(top),
                                max(floor(left)+1, round(right)), max(floor(top)+1, round(bottom))))
            if (u2 < u1) != (c < a):
                tile = tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            if (v2 < v1) != (e < b):
                tile = tile.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            tile = tile.resize((abs(c-a), abs(e-b)), Image.Resampling.NEAREST)
            if paint_y is not None and name in ("east", "west", "north", "south"):
                pixels = tile.load()
                for row in range(h):
                    color = (245, 233, 167) if paint_y + h - row > 14 else (32, 44, 73)
                    for col in range(tile.width):
                        r, g, blue, alpha = pixels[col, row]
                        if (r > 210 and 0 <= r-blue < 32 and g > 205) or (r > 100 and g < 60 and blue < 75):
                            pixels[col, row] = (*color, alpha)
            atlas.paste(tile, (x+min(a,c), y+min(b,e)))
        for element in elements:
            element["uv_offset"] = [x,y]
            element["box_uv"] = True
            element["faces"] = {name: {"uv": [a+x,b+y,c+x,e+y], "texture": 0}
                                for name, (a,b,c,e) in rects.items() if name in element["faces"]}
        x += width+2
        row_height = max(row_height,height)
    model["resolution"] = {"width": size, "height": atlas.height}
    return atlas


def prepare_car(model, props, texture, role, number, donor_parts, unit):
    is_motor = role in ("motor", "trailer")
    paint_number(model, texture, number)
    kept = []
    new_frames = []
    rear_sign = 1 if role.endswith("_a") else -1
    for e in model["elements"]:
        name = e["name"]
        if not is_motor and name == "inside":
            rear_start = min(rear_sign * e["from"][2], rear_sign * e["to"][2])
            if rear_start >= 120 and e["to"][0] <= -7 and e["to"][1] <= 34:
                continue
            rear_end = max(rear_sign * e["from"][2], rear_sign * e["to"][2])
            if (e["from"][0] >= 10 and rear_start >= 121 and rear_end <= 154
                    and e["to"][1] <= 20):
                continue
        if is_donor_seat(e) or "_l2" in name or "_r2" in name:
            continue
        if not is_motor and e["from"][1] >= 45 and max(abs(e["from"][2]), abs(e["to"][2])) < 40:
            continue
        cab_sign = 0 if is_motor else -rear_sign
        if cab_sign and name in ("shell", "inside", "glass"):
            # The straight 5800 side and its lining must stop behind the new
            # wraparound glazing, including long panels spanning the cut line.
            near, far = sorted((cab_sign * e["from"][2], cab_sign * e["to"][2]))
            if (min(abs(e["from"][0]), abs(e["to"][0])) >= 17
                    and e["from"][1] >= 0 and e["to"][1] <= 40 and far > 144.5):
                if near >= 144.5:
                    continue
                e["from" if cab_sign < 0 else "to"][2] = cab_sign * 144.5
        if cab_sign and name == "shell" and e["from"][1] < 16 and e["to"][1] <= 16:
            if min(abs(e["from"][0]), abs(e["to"][0])) >= 20:
                edge = "from" if cab_sign < 0 else "to"
                if cab_sign * e[edge][2] > 139 and e["from"][1] >= 8:
                    e[edge][2] = cab_sign * 139
                    if e["to"][2] <= e["from"][2]:
                        continue
        if cab_sign and name in ("shell", "glass", "headlamp", "taillamp", "front_dest"):
            near, far = sorted((cab_sign * e["from"][2], cab_sign * e["to"][2]))
            if (near >= 149 and e["to"][1] > 0 or
                    near >= 144 and e["from"][1] >= 16 and e["to"][1] <= 31
                    and min(abs(e["from"][0]), abs(e["to"][0])) > 18):
                continue
        if e["from"][1] >= 0 and e["from"][1] < 40:
            lo, hi = e["from"][2], e["to"][2]
            # VX01 has continuous glazing between doors. Widen the panes and
            # matching inner/outer wall openings, keeping the door jambs.
            if (min(abs(e["from"][0]), abs(e["to"][0])) >= 17
                    and 16 <= e["from"][1] < 32 and e["to"][1] <= 32):
                if (name in ("shell", "inside") and e["from"][1] == 16
                        and abs(abs(lo)-72) <= 2 and abs(abs(hi)-72) <= 2):
                    continue
                for key in ("from", "to"):
                    z = e[key][2]
                    if name == "glass" and abs(abs(z) - 72) == 1:
                        z = 72 if z > 0 else -72
                    distance = abs(abs(z) - 72)
                    if 48 <= abs(z) <= 96:
                        # Keep only a slim mullion where the donor's two window pairs met.
                        if distance <= 1:
                            offset = distance * .16
                        elif distance <= 12:
                            offset = .16 + (distance - 1) * (20.24 / 11)
                        else:
                            offset = 20.4 + (distance - 12) * .3
                        e[key][2] = (72 + (offset if abs(z) > 72 else -offset)) * (1 if z > 0 else -1)
            if lo != hi and body_z(lo) == body_z(hi):
                continue
            for key in ("from", "to", "origin"):
                e[key][2] = body_z(e[key][2])
        # Widen the passenger window behind the last door on each cab car.
        # Match the openings in the exterior skin and the interior lining.
        if role in ("cab_a", "cab_b", "link_a", "link_b") and name in ("shell", "inside", "glass"):
            rear_sign = 1 if role.endswith("_a") else -1
            if (min(abs(e["from"][0]), abs(e["to"][0])) >= 17
                    and 15 <= e["from"][1] < 32 and e["to"][1] <= 33):
                window_edges = {132: 127, 144: 151}
                for key in ("from", "to", "origin"):
                    z = rear_sign * e[key][2]
                    e[key][2] = rear_sign * window_edges.get(z, z)
        # Remove the old door-side stanchions where the seat screens now stand.
        if name == "inside" and e["from"][1] == 0 and e["to"][1] == 33:
            if sorted(map(abs, (e["from"][0], e["to"][0]))) == [9, 10]:
                if abs(e["from"][2]) in (13.75, 15.5, 92.5, 94.25):
                    continue
        if name in ("shell", "inside", "glass") and min(abs(e["from"][0]), abs(e["to"][0])) >= 17:
            # Lower the passenger sill and the matching interior trim together.
            if max(abs(e["from"][2]), abs(e["to"][2])) <= 151:
                low, high = e["from"][1], e["to"][1]
                if low in (15, 16) and high in (16, 17, 30, 31, 32):
                    e["from"][1] -= 2
                if high in (15, 16, 17) and low in (0, 10, 15, 16):
                    e["to"][1] -= 2
        if name == "inside" and abs(e["from"][0]+e["to"][0]) == 17:
            low, high = e["from"][1], e["to"][1]
            if (low, high) in ((26, 30), (26, 27)):
                continue
            if (low, high) == (29, 32):
                # The old triangular grip used a wide bar and two diagonal braces.
                center = sum(e[key][2] for key in ("from", "to")) / 2
                x = sum(e[key][0] for key in ("from", "to")) / 2
                children = next(g for g in model["outliner"] if g["name"] == "inside")["children"]
                for segment in range(12):
                    angle = segment * pi / 6
                    y = 27 + 1.95 * cos(angle)
                    z = center + 1.95 * sin(angle)
                    ring = copy.deepcopy(e)
                    ring["uuid"] = str(uuid5(NAMESPACE_URL, f"{e['uuid']}/ring/{segment}"))
                    ring["from"], ring["to"] = [x-.5, y-.5, z-.5], [x+.5, y+.5, z+.5]
                    ring["origin"] = [x, y, z]
                    ring["rotation"] = [degrees(angle), 0, 0]
                    for face in ring["faces"].values():
                        face["uv"] = [980, 836, 983, 839]
                    kept.append(ring)
                    children.append(ring["uuid"])
                e["from"][2], e["to"][2] = center-.5, center+.5
                e["to"][1] = 31
                for face in e["faces"].values():
                    face["uv"] = [980, 836, 983, 839]
                strap = copy.deepcopy(e)
                strap["uuid"] = str(uuid5(NAMESPACE_URL, e["uuid"]+"/strap"))
                strap["from"][1], strap["to"][1] = 31, 35
                strap["origin"] = [x, 31, center]
                strap["rotation"] = [0, 0, -15 if x > 0 else 15]
                for face in strap["faces"].values():
                    face["uv"] = [984, 836, 987, 839]
                kept.append(strap)
                next(g for g in model["outliner"] if g["name"] == "inside")["children"].append(strap["uuid"])
        kept.append(e)
        if name == "glass" and e["from"][1] == 14 and lo in (-84, 60):
            direction = 1 if lo > 0 else -1
            start, end = sorted(body_z(direction * z) for z in (51.6, 92.4))
            for index in range(1, 5):
                frame = copy.deepcopy(e)
                frame["uuid"] = str(uuid5(NAMESPACE_URL, f"VX01/mullion/{e['uuid']}/{index}"))
                frame["name"] = "shell"
                center = start + (end - start) * index / 5
                frame["from"][2], frame["to"][2] = center - .5, center + .5
                frame["from"][1], frame["to"][1] = 14, 30
                if frame["from"][0] > 0:
                    frame["to"][0] += .04
                else:
                    frame["from"][0] -= .04
                for face in frame["faces"].values():
                    face["uv"] = [997, 865, 999, 867]
                frame["box_uv"] = False
                new_frames.append(frame)
    if unit != "VX01":
        draw = ImageDraw.Draw(texture)
        draw.rectangle((900, 830, 963, 849), fill="#f3eee3")
        mark(texture, (900, 830, 64, 20), str(number), "#531322")
        shell = next(g for g in model["outliner"] if g["name"] == "shell")
        for side, face in ((-1, "west"), (1, "east")):
            uid = str(uuid5(NAMESPACE_URL, f"{unit}/{role}/number/{side}"))
            x = side * 22.06
            kept.append({"type": "cube", "name": "shell", "uuid": uid,
                         "from": [x, 4, -40], "to": [x, 7, -30], "origin": [0, 0, 0],
                         "faces": {face: {"uv": [900, 830, 964, 850], "texture": 0}}})
            shell["children"].append(uid)
        if unit == "VX03":
            inside = next(g for g in model["outliner"] if g["name"] == "inside")
            draw.rectangle((990, 840, 993, 843), fill="#262a2e")
            for z in (-94, 94):
                uid = str(uuid5(NAMESPACE_URL, f"{unit}/{role}/camera/{z}"))
                kept.append({"type": "cube", "name": "inside", "uuid": uid,
                             "from": [-1, 35, z-1], "to": [1, 37, z+1], "origin": [0, 0, 0],
                             "faces": {face: {"uv": [990, 840, 994, 844], "texture": 0}
                                       for face in ("north", "south", "west", "east", "down", "up")}})
                inside["children"].append(uid)
    if not is_motor:
        sign = -rear_sign
        draw = ImageDraw.Draw(texture)
        colors = {"cream": (242, 235, 218, 255), "red": (119, 28, 43, 255),
                  "window": (27, 37, 42, 255), "frame": (43, 43, 42, 255),
                  "lamp": (255, 238, 175, 255), "tail": (128, 28, 24, 255), "pane": (112, 153, 165, 92)}
        for index, color in enumerate(colors.values()):
            draw.rectangle((960 + index * 4, 800, 963 + index * 4, 803), fill=color)
        def front_box(label, x1, y1, z1, x2, y2, z2, color, group="shell"):
            z1, z2 = sorted((z1 * sign, z2 * sign))
            index = list(colors).index(color)
            uv = [960 + index * 4, 800, 963 + index * 4, 803]
            uid = str(uuid5(NAMESPACE_URL, f"vx01/{role}/{label}"))
            element = {"name": group, "type": "cube", "uuid": uid, "origin": [0, 0, 0],
                       "from": [x1,y1,z1], "to": [x2,y2,z2], "box_uv": False,
                       "faces": {face: {"uv": uv.copy(), "texture": 0} for face in
                                 ("north", "south", "east", "west", "up", "down")}}
            kept.append(element)
            next(g for g in model["outliner"] if g["name"] == group)["children"].append(uid)
        # Retain both driving cabs in a coupled formation, with a through passage.
        linked = role.startswith("link_")
        if linked:
            vehicle["hasGangway1" if sign < 0 else "hasGangway2"] = True
        for side in (-1, 1):
            left, right = sorted((side * 5, side * 20))
            for label, bottom, top in (("base", 0, 18), ("header", 29, 36)):
                front_box(f"cab partition {label} {side}", left, bottom, 124, right, top, 125, "cream", "inside")
            for edge in (5, 18):
                a, b = sorted((side * edge, side * (edge + 2)))
                front_box(f"cab pillar {edge} {side}", a, 18, 124, b, 29, 125, "cream", "inside")
            a, b = sorted((side * 7, side * 18))
            front_box(f"cab observation {side}", a, 18, 124.5, b, 29, 124.5, "pane", "glass")
            for height in (18, 28):
                front_box(f"cab seal {side} {height}", a, height, 123.8, b, height+1, 124.8, "frame", "inside")
            for height in ((11, 15) if side == -1 else (15,)):
                front_box(f"cab rail {side} {height}", a, height, 122.8, b, height+1, 123.8, "frame", "inside")
            front_box(f"cab ceiling {side}", left, 36, 144, right, 37, 155, "cream", "inside")
            front_box(f"cab floor {side}", left, -2, 153, right, 0, 155, "frame", "inside")
            front_box(f"console {side}", left, 0, 148, right, 13, 153, "window", "inside")
            front_box(f"console top {side}", left, 13, 147, right, 15, 154, "frame", "inside")
            front_box(f"screen bezel {side}", left+2, 15, 150, right-2, 18, 152, "window", "inside")
            front_box(f"instrument {side}", left+3, 16, 149, right-3, 17, 150, "pane", "inside")
            front_box(f"cab seat {side}", left+4, 5, 136, right-4, 7, 143, "red", "inside")
            front_box(f"cab seat post {side}", left+6, 0, 138, right-6, 5, 141, "frame", "inside")
            front_box(f"cab seat back {side}", left+4, 7, 135, right-4, 17, 137, "red", "inside")
        front_box("cab passage floor", -5, -2, 153, 5, 0, 158, "frame", "inside")
        front_box("cab partition head", -5, 30, 124, 5, 36, 125, "cream", "inside")
        if not linked:
            # A separate door leaf with a glazed cutout, recessed lock and kick plate.
            front_box("cab door", -5, 0, 123.5, 5, 30, 124.5, "cream", "inside")
            door = kept[-1]
            door_uv = [920, 880, 930, 910]
            draw.rectangle((920, 880, 929, 909), fill="#cecac2")
            draw.rounded_rectangle((921, 882, 928, 900), radius=2, fill="#767570")
            draw.rounded_rectangle((922, 883, 927, 899), radius=2, fill=(0, 0, 0, 0))
            draw.rectangle((920, 908, 929, 909), fill="#928e85")
            for face in ("north", "south"):
                door["faces"][face]["uv"] = door_uv
            front_box("cab door window", -3, 10, 124, 3, 27, 124, "pane", "glass")
            for x in (-5, 4):
                front_box(f"cab door jamb {x}", x, 0, 123, x+1, 30, 124, "frame", "inside")
            front_box("cab door header", -5, 30, 123, 5, 31, 124, "frame", "inside")
            front_box("cab handle", -4, 13, 122, -3, 16, 123, "window", "inside")
            front_box("cab lock", -3, 7, 122.5, -2, 8, 123.5, "frame", "inside")
            front_box("cab switch panel", 5, 13, 123, 7, 20, 124, "frame", "inside")
        for side in (-1, 1):
            left, right = sorted((side * 21, side * 22))
            front_box(f"cab side waist {side}", left, 8, 139, right, 16, 144.5, "red")
            front_box(f"cab side sill {side}", left, 16, 139, right, 17, 144.5, "frame")
            front_box(f"cab side header {side}", left, 30, 139, right, 31, 144.5, "frame")
        for i in range(4):
            left = -17 + i * 2
            front_box(f"cab gauge {i}", left, 15, 148, left+1, 16, 149, "cream", "inside")
        front_box("cab lever", -10, 15, 147, -9, 19, 148, "frame", "inside")
        front_box("cab lever grip", -11, 18, 147, -8, 19, 148, "window", "inside")
        # Follow the same quarter ellipse on the body, glazing and trim.
        bands = ((0, 8, "cream", "shell"), (8, 16, "red", "shell"),
                 (16, 17, "frame", "shell"), (17, 30, "pane", "glass"),
                 (30, 31, "frame", "shell"), (31, 36, "red", "shell"),
                 (36, 40, "cream", "shell"))
        for side in (-1, 1):
            # Equal-length segments keep adjacent panels aligned after MTR rounds widths.
            points = [(side * 12.5, 158)]
            for i in range(15):
                angle = (i + .5) * pi / 30
                x, z = points[-1]
                points.append((x + side * cos(angle), z - sin(angle)))
            points[-1] = (side * 22, 148.5)
            points.append((side * 22, 144.5))
            for index, ((x1, z1), (x2, z2)) in enumerate(zip(points, points[1:])):
                if x1 > x2:
                    x1, x2, z1, z2 = x2, x1, z2, z1
                x, z = (x1+x2)/2, (z1+z2)/2
                # MTR anchors the rounded width at the positive X edge.
                # Centre each facet on its tangent and meet both neighbours.
                half_width = max(1, floor(hypot(x2-x1, z2-z1)+.5))/2
                angle = -degrees(atan2(sign*(z2-z1), x2-x1))
                for low, high, color, group in bands:
                    if low == 36 and index < 15:
                        color = "red"
                    if index == 15 and low == 31:
                        color = "cream"
                    # A two-sided sheet avoids the dark end faces of overlapping boxes.
                    front_box(f"corner {side} {index} {low}", x-half_width, low, z,
                              x+half_width, high, z, color, group)
                    facet = kept[-1]
                    facet["origin"] = [x, (low+high)/2, sign*z]
                    facet["rotation"] = [0, angle, 0]
                    facet["faces"] = {face: facet["faces"][face] for face in ("north", "south")}
        front_box("lower", -12.5, 0, 157, 12.5, 8, 158, "cream")
        front_box("waist", -12.5, 8, 157, 12.5, 16, 158, "red")
        front_box("brow", -12.5, 31, 157, 12.5, 40, 158, "red")
        front_box("central", -6, 32, 157.5, 6, 40, 158.5, "cream")
        for side in (-1, 1):
            a, b = sorted((side * 5.8, side * 6.8))
            front_box(f"inner windscreen post {side}", a, 16, 157, b, 31, 158, "red")
        for edge in (-6, 5):
            front_box(f"door jamb{edge}", edge, 2, 157.7, edge+1, 32, 159.2, "frame")
        if linked:
            bellows = "red" if unit != "VX01" else "frame"
            for side in (-1, 1):
                left, right = sorted((side * 4, side * 6))
                front_box(f"bellows {side}", left, 0, 159, right, 32, 160, bellows)
            front_box("bellows roof", -6, 30, 159, 6, 32, 160, bellows)
            front_box("bridge", -5, -1, 158, 5, 0, 160, "frame")
        else:
            front_box("door base", -5, 2, 158, 5, 10, 159, "cream")
        front_box("door header", -5, 30, 158, 5, 32, 159, "cream")
        for edge in (-5,4):
            front_box(f"door stile{edge}", edge, 10, 158, edge+1, 30, 159, "cream")
        if not linked:
            front_box("door glass", -4, 10, 158, 4, 30, 159, "pane", "glass")
        for side in (-1, 1):
            a, b = sorted((side * 6.5, side * 12.5))
            front_box(f"windshield{side}", a, 17, 157, b, 30, 158, "pane", "glass")
            for y in (16, 30):
                front_box(f"windscreen seal {side} {y}", a, y, 157.1, b, y+1, 158.1, "frame")
            a, b = sorted((side * 14, side * 16))
            center = side * 15
            # Face-mounted circular lens and rim, following the local tangent.
            for label, radius, color, group, depth in (
                    ("rim", 2.5, "frame", "shell", 158.1),
                    ("lens", 1.5, "lamp", "headlamp", 158.2)):
                front_box(f"lamp {label} {side}", center - radius, 34 - radius, depth,
                          center + radius, 34 + radius, depth, color, group)
                lens = kept[-1]
                lens["origin"] = [center, 34, sign * depth]
                lens["rotation"] = [0, side * sign * 15, 0]
                lens["faces"] = {face: lens["faces"][face] for face in ("north", "south")}
                if label == "rim":
                    draw.rectangle((1010, 800, 1014, 804), fill=colors["red"])
                    draw.ellipse((1010, 800, 1014, 804), fill=colors["frame"])
                    for face in lens["faces"].values():
                        face["uv"] = [1010, 800, 1015, 805]
            a, b = sorted((side * 13, side * 17))
            front_box(f"tail bezel {side}", a, 9, 157.8, b, 11, 158.2, "frame")
            front_box(f"tail{side}", a, 9, 158.3, b, 11, 158.3, "tail", "taillamp")
        # Number plate beside the right headlight as viewed from the platform.
        plate_x = -10 if sign == -1 else 10
        front_box("cab number", plate_x-2, 32, 158.15, plate_x+2, 34, 158.15, "red")
        draw.rectangle((900,807,944,821), fill=colors["red"])
        mark(texture, (900, 807, 44, 14), str(number), "#f1eae0")
        face = "north" if sign < 0 else "south"
        kept[-1]["faces"][face]["uv"] = [900, 807, 944, 821]
        for side in (-1, 1):
            left, right = sorted((side*4, side*18))
            front_box(f"lower skirt{side}", left, -8, 150, right, -3.5, 156, "frame")
        # Keep the 5800 screen geometry, UVs and display properties together.
        display = next(e for e in model["elements"] if e["name"] == "front_dest")
        for key in ("from", "to"):
            display[key][2] = sign * 158.65
        kept.append(display)
        for side in (-1, 1):
            left, right = sorted((side * 6, side * 7))
            front_box(f"sign frame {side}", left, 34, 158, right, 40, 159, "frame")
        for y in (34, 39):
            front_box(f"sign bezel {y}", -6, y, 158, 6, y+1, 159, "frame")
        for side in (-1, 1):
            a, b = sorted((side * 8.5, side * 12.3))
            front_box(f"wiper blade {side}", a, 17, 158.39,
                      b, 18, 158.39, "frame")
            kept[-1]["origin"] = [(a+b)/2, 17.5, sign*158.39]
            kept[-1]["rotation"] = [0, 0, side*16]
            x = side * 10
            front_box(f"wiper arm {side}", x-.5, 16, 158.37,
                      x+.5, 17, 158.37, "frame")
    add_cross_seats(model, kept, texture, role)
    if not is_motor:
        add_toilet(model, kept, role, rear_sign, donor_parts)
    ImageDraw.Draw(texture).rectangle((994, 862, 1003, 871), fill=(38, 34, 36, 255))
    kept.extend(new_frames)
    next(g for g in model["outliner"] if g["name"] == "shell")["children"].extend(
        frame["uuid"] for frame in new_frames)
    model["elements"] = kept
    ids = {e["uuid"] for e in kept}
    for g in model["outliner"]:
        g["children"] = [uid for uid in g["children"] if uid in ids]
    model["outliner"] = [g for g in model["outliner"] if g["children"]]
    names = {g["name"] for g in model["outliner"]}
    for part in props["parts"]:
        part["names"] = [name for name in part["names"] if name in names]
    props["parts"] = [p for p in props["parts"] if p["names"]]
    join_side_panels(model)
    light_passenger_surfaces(model, props)


def retro_atlas(model, source, number):
    # Use the finished VX04 geometry, including the separately lit door linings.
    texture = Image.new("RGBA", (source.width, source.height + 40))
    texture.paste(source)
    draw = ImageDraw.Draw(texture)
    for y, bg, fg in ((1024, "#202c49", "#f5e9a7"), (1044, "#f5e9a7", "#202c49")):
        draw.rectangle((0, y, 63, y+19), fill=bg)
        mark(texture, (0, y, 64, 20), str(number), fg)
    for e in model["elements"]:
        x, y, z = e["from"]
        X, Y, Z = e["to"]
        if e["name"] != "shell":
            continue
        if abs(x) > 22 and x == X and (y, Y) == (4, 7):
            top = 1024
        elif abs(z) > 158 and z == Z and (y, Y) == (32, 34):
            top = 1044
        else:
            continue
        for face in e["faces"].values():
            face["uv"] = [0, top, 64, top+20]
    return mtr_box_atlas(model, texture, True)


def make_car(vehicle, role, number, donor_parts, unit):
    prefix = SETS[unit]
    model_ref = vehicle["models"][0]
    model = json.loads(path_for(model_ref["modelResource"]).read_bytes())
    props = json.loads(path_for(model_ref["modelPropertiesResource"]).read_bytes())
    texture = Image.open(path_for(model_ref["textureResource"])).convert("RGBA")
    is_motor = role in ("motor", "trailer")
    if unit == "VX05":
        texture = retro_atlas(model, texture, number)
    else:
        prepare_car(model, props, texture, role, number, donor_parts, unit)
        texture = mtr_box_atlas(model, texture)
    stem = f"{prefix.removeprefix('kintetsu_')}_{role}"
    tex = TARGET / "textures" / f"{stem}.png"
    texture.save(tex)
    model["textures"][0]["source"] = "data:image/png;base64," + base64.b64encode(tex.read_bytes()).decode()
    model["name"] = model["model_identifier"] = stem
    save(TARGET / "models" / f"{stem}.bbmodel", model)
    model_ref.update(modelResource=f"kintetsu5200:models/{stem}.bbmodel",
                     textureResource=f"kintetsu5200:textures/{stem}.png",
                     modelPropertiesResource=f"kintetsu5200:properties/{stem}.json")
    if role.startswith("link_"):
        props["parts"] = [p for p in props["parts"] if p["names"][0] not in ("headlamp", "taillamp", "front_dest")]
    save(TARGET / "properties" / f"{stem}.json", props)
    vehicle.update(id=f"{prefix}_{role}", name=f"近鉄5200系 {unit} {'モ' if is_motor else 'ク'}{number} クロス",
                   description=f"近鉄5200系 {unit} 三扉 転換クロスシート", wikipediaArticle="Kintetsu_5200_series",
                   tags=[f"family:{prefix}", "iso_3166:JP", "doors:3", "three_doors", "20m"])
    if unit == "VX05":
        vehicle["name"] += " 2250系復刻塗装"
    return vehicle


def main(unit=None):
    sets = {unit: SETS[unit]} if unit else SETS
    prefixes = tuple(sets.values()) if unit else (PREFIX,)
    for directory in ("models", "textures", "properties"):
        (TARGET / directory).mkdir(parents=True, exist_ok=True)
    catalog = json.loads(CATALOG.read_bytes())
    vehicles = {v["id"]: v for v in catalog["vehicles"]}
    catalog["vehicles"] = [v for v in catalog["vehicles"] if not v["id"].startswith(prefixes)]
    donor_parts = toilet_parts()
    catalog["train_formations"] = [f for f in catalog["train_formations"] if not f["prefix"].startswith(prefixes)]
    for unit, prefix in sets.items():
        for role, (source, number) in ROLES.items():
            donor_id = f"{SETS['VX04']}_{role}" if unit == "VX05" else f"kintetsu_5800_{source}_cross"
            donor = copy.deepcopy(vehicles[donor_id])
            catalog["vehicles"].append(make_car(donor, role, number + int(unit[-1]) - 1, donor_parts, unit))
        catalog["train_formations"].append({
            "prefix": prefix, "items": [{"id": f"{prefix}_{role}", "whitelisted_cars": str(i)}
                                         for i, role in enumerate(("cab_a", "motor", "trailer", "cab_b"), 1)]})
    save(CATALOG, catalog)


if __name__ == "__main__":
    import sys
    main(*sys.argv[1:])
