"""Regenerate the vanilla block models, textures, and editable design preview."""
from base64 import b64encode
import json
from pathlib import Path
import struct
from uuid import NAMESPACE_URL, uuid5
import zlib

root = Path(__file__).resolve().parents[1]
mod = "mtr_rope_platform_doors"
resources = root / "src/main/resources"
assets = resources / "assets" / mod
faces = ("north", "east", "south", "west", "up", "down")
colors = {
    "metal": (231, 235, 234),
    "base": (68, 80, 93),
    "rail": (151, 164, 172),
    "warning": (255, 102, 32),
    "rope": (230, 187, 49),
    "blue": (14, 87, 167),
    "yellow": (255, 208, 28),
    "sensor": (23, 35, 46),
    "glass": (71, 206, 216),
}

cabinet = [
    ("plinth", (5, 0, 5), (11, 1, 11), "base"),
    ("sill", (5.15, 1, 5.1), (10.85, 1.5, 10.9), "rail"),
    ("housing", (5.25, 1.5, 5.25), (10.75, 16, 10.75), "metal"),
    ("guide_window", (5.7, 5.5, 10.75), (6.65, 16, 10.94), "sensor"),
    ("inspection_latch", (8.9, 11.8, 10.75), (9.65, 12.65, 10.9), "base"),
    ("lower_latch", (8.9, 3, 10.75), (9.65, 3.85, 10.9), "base"),
    ("lower_sensor", (6, 2.75, 10.75), (6.65, 3.55, 10.94), "sensor"),
]
head = [
    ("upper_case", (5.25, 0, 5.25), (10.75, 4.4, 10.75), "metal"),
    ("guide_top", (5.7, 0, 10.75), (6.65, 3.8, 10.94), "sensor"),
    ("indicator", (6.65, 2.7, 10.75), (7.4, 3.7, 10.94), "warning"),
    ("blue_cap", (5, 4.4, 5), (11, 6.5, 11), "blue"),
    ("lamp", (6.75, 6.5, 7), (9.25, 6.9, 9), "warning"),
]
for x, side in [(5, "left"), (10.5, "right")]:
    for section, bottom, top in [(cabinet, 1.5, 16), (head, 0, 4.4)]:
        prefix = side + ("_lower" if section is cabinet else "_upper")
        section.append((prefix + "_channel", (x, bottom, 6.5), (x + .5, top, 9.5), "sensor"))
parts = {
    "post": cabinet,
    "end_post": cabinet + [("end_mark", (7.3, 10.5, 10.75), (9.65, 11.1, 10.9), "yellow")],
    "column": head,
    "crown": [],
}


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def png(width, height, rgb):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = b"".join(b"\0" + b"".join(bytes(
        max(0, min(255, channel + (3 if (x + y) % 4 == 0 else -2))) for channel in rgb
    ) for x in range(width)) for y in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def uid(name):
    return str(uuid5(NAMESPACE_URL, mod + "/" + name))


carriage = assets / "textures/entity/carriage.png"
carriage.parent.mkdir(parents=True, exist_ok=True)
carriage.write_bytes(png(32, 32, colors["yellow"]))
(assets / "textures/entity/mast.png").write_bytes(png(32, 32, colors["rail"]))
for name, rgb in colors.items():
    group, size = ("entity", 32) if name == "rope" else ("block", 16)
    destination = assets / "textures" / group / (name + ".png")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(png(size, size, rgb))

textures = {name: f"{mod}:block/{name}" for name in colors if name != "rope"}
def block_faces(material):
    face = {"uv": [0, 0, 16, 16], "texture": "#" + material}
    if material == "blue":
        face.update(texture="#accent", tintindex=0)
    return {direction: face for direction in faces}


textures["accent"] = f"{mod}:block/accent"
(assets / "textures/block/accent.png").write_bytes(png(16, 16, (255, 255, 255)))
for name, elements in parts.items():
    model_id = f"{mod}:block/{name}"
    write(assets / "models/block" / (name + ".json"), {
        "textures": {**textures, "particle": textures["metal"]},
        "elements": [{"from": lo, "to": hi, "faces": block_faces(texture)} for _, lo, hi, texture in elements],
    })
    write(assets / "blockstates" / (name + ".json"), {"variants": {
        "facing=" + facing: {"model": model_id, "y": rotation}
        for facing, rotation in (("north", 0), ("east", 90), ("south", 180), ("west", 270))
    }})
    if name in ("post", "end_post"):
        item_parts = []
        for section, y in [(elements, 0), (head, 16)]:
            for _, lo, hi, texture in section:
                item_parts.append({"from": [lo[0], lo[1] + y, lo[2]], "to": [hi[0], hi[1] + y, hi[2]],
                                   "faces": block_faces(texture)})
        write(assets / "models/item" / (name + ".json"), {
            "parent": "minecraft:block/block", "textures": textures, "elements": item_parts,
            "display": {"gui": {"rotation": [25, 215, 0], "translation": [0, -2.2, 0],
                                "scale": [.68, .68, .68]}}})

for name in ("span_anchor", "span_cell", "clearance"):
    write(assets / "models/block" / (name + ".json"), {"textures": {"particle": textures["metal"]}})
    write(assets / "blockstates" / (name + ".json"), {"variants": {"": {"model": f"{mod}:block/{name}"}}})

labels = {
    "en_us": ("Rope Platform Door Post", "Rope Platform Door End Post"),
    "zh_cn": ("升降绳索式站台门立柱", "升降绳索式站台门端柱"),
    "zh_tw": ("升降繩索式月台門立柱", "升降繩索式月台門端柱"),
    "zh_hk": ("升降繩索式月台門立柱", "升降繩索式月台門端柱"),
    "ja_jp": ("昇降式ホーム柵支柱", "昇降式ホーム柵端部支柱"),
}
panel_labels = {
    "en_us": "Fixed Platform Barrier",
    "zh_cn": "站台固定挡板",
    "zh_tw": "月台固定擋板",
    "zh_hk": "月台固定擋板",
    "ja_jp": "ホーム固定柵",
}
wall_post_labels = {
    "en_us": "Rope Platform Door Post · Wall Connection",
    "zh_cn": "升降绳索式站台门立柱 · 连墙型",
    "zh_tw": "升降繩索式月台門立柱 · 連牆型",
    "zh_hk": "升降繩索式月台門立柱 · 連牆型",
    "ja_jp": "昇降式ホーム柵支柱・壁接続型",
}
palette = "white orange magenta light_blue yellow lime pink gray light_gray cyan purple blue brown green red black".split()
color_names = {
    "en_us": [key.replace("_", " ").title() for key in palette],
    "zh_cn": "白色 橙色 品红色 淡蓝色 黄色 黄绿色 粉红色 灰色 淡灰色 青色 紫色 蓝色 棕色 绿色 红色 黑色".split(),
    "zh_tw": "白色 橙色 洋紅色 淺藍色 黃色 淺綠色 粉紅色 灰色 淺灰色 青色 紫色 藍色 棕色 綠色 紅色 黑色".split(),
    "ja_jp": "白色 橙色 赤紫色 空色 黄色 黄緑色 桃色 灰色 薄灰色 青緑色 紫色 青色 茶色 緑色 赤色 黒色".split(),
}
color_names["zh_hk"] = color_names["zh_tw"]


def item_path(name, color):
    return name if color == "blue" else f"{color}_{name}"


gate_labels = {
    "zh_cn": "半高玻璃站台门 · {}格",
    "zh_tw": "半高玻璃月台門 · {}格",
    "zh_hk": "半高玻璃月台門 · {}格",
    "en_us": "Half-height Glass Platform Gate · {} m",
    "ja_jp": "可動式ホーム柵 · {}m",
}
tsuruhashi_modules = {
    "en_us": ("Tsuruhashi Platform Gate (3 m) · Door", "Tsuruhashi Platform Gate · Fixed Wall"),
    "zh_cn": ("站台门 鹤桥（3格）· 门体", "站台门 鹤桥 · 固定墙"),
    "zh_tw": ("月台門 鶴橋（3格）· 門體", "月台門 鶴橋 · 固定牆"),
    "zh_hk": ("月台門 鶴橋（3格）· 門體", "月台門 鶴橋 · 固定牆"),
    "ja_jp": ("ホーム柵 鶴橋（3m）・扉", "ホーム柵 鶴橋・固定柵"),
}
plain = {
    "en_us": "No Stickers", "zh_cn": "无贴纸", "zh_tw": "無貼紙", "zh_hk": "無貼紙", "ja_jp": "ステッカーなし",
}
tsuruhashi_decals = ("tsuruhashi_gate", "tsuruhashi_wall")
half_doors = [(side, width) for width in (1, 2) for side in ("left", "right")]
half_door_names = {
    "en_us": ("Tsuruhashi Platform Gate ({} m) · Opens Left", "Tsuruhashi Platform Gate ({} m) · Opens Right"),
    "zh_cn": ("站台门 鹤桥（{}格）· 左开", "站台门 鹤桥（{}格）· 右开"),
    "zh_tw": ("月台門 鶴橋（{}格）· 左開", "月台門 鶴橋（{}格）· 右開"),
    "zh_hk": ("月台門 鶴橋（{}格）· 左開", "月台門 鶴橋（{}格）· 右開"),
    "ja_jp": ("ホーム柵 鶴橋（{}m）・左開き", "ホーム柵 鶴橋（{}m）・右開き"),
}
group_names = {
    "zh_cn": "日式车站装饰设施",
    "zh_tw": "日式車站裝飾設施",
    "zh_hk": "日式車站裝飾設施",
    "en_us": "Japanese Station Decorations",
    "ja_jp": "日本の駅の装飾設備",
}
for locale, (post, end) in labels.items():
    translations = {f"itemGroup.{mod}.station_facilities": group_names[locale]}
    for style in ("apg", "psd"):
        for width in (3, 4):
            title = {"zh_cn": "原版站台门", "zh_tw": "原版月台門", "zh_hk": "原版月台門",
                     "ja_jp": "ホームドア", "en_us": "Platform Door"}[locale]
            translations[f"item.{mod}.wide_{style}_{width}"] = f"{title} {style.upper()} · {width} " + ("格" if locale.startswith("zh") else "m")
    entries = [("post", post), ("end_post", end), ("fixed_panel", panel_labels[locale]),
               ("wall_post", wall_post_labels[locale])]
    entries.extend((f"glass_gate_{w}", gate_labels[locale].format(w)) for w in (3, 4))
    entries.append(("tsuruhashi_gate", {
        "zh_cn": "站台门 鹤桥（3格）",
        "zh_tw": "月台門 鶴橋（3格）",
        "zh_hk": "月台門 鶴橋（3格）",
        "en_us": "Tsuruhashi Platform Gate (3 m)",
        "ja_jp": "ホーム柵 鶴橋（3m）",
    }[locale]))
    door, wall = tsuruhashi_modules[locale]
    entries.append(("tsuruhashi_wall", wall))
    translations[f"item.{mod}.tsuruhashi_door"] = door
    for side, width in half_doors:
        translations[f"item.{mod}.tsuruhashi_door_{side}_{width}"] = half_door_names[locale][side == "right"].format(width)
    for name, title in entries:
        translations[f"block.{mod}.{name}"] = title
        for color, label in zip(palette, color_names[locale]):
            translations[f"item.{mod}.{item_path(name, color)}"] = (
                title if name in tsuruhashi_decals and color == "blue" else f"{title} ({label})")
        if name in tsuruhashi_decals:
            translations[f"item.{mod}.{name}_plain"] = f"{title} · {plain[locale]}"
    write(assets / "lang" / (locale + ".json"), translations)

for name in ("post", "end_post", "wall_post", "fixed_panel", "glass_gate_3", "glass_gate_4", *tsuruhashi_decals):
    variants = []
    properties = {"part": "0"} if name.startswith("glass_gate") or name == "tsuruhashi_gate" else {}
    if name in tsuruhashi_decals:
        variants.append({
            "type": "minecraft:item", "name": f"{mod}:{name}_plain",
            "conditions": [{"condition": "minecraft:block_state_property", "block": f"{mod}:{name}",
                            "properties": {**properties, "stickers": "false"}}],
        })
        properties["stickers"] = "true"
    for color in palette:
        path = item_path(name, color)
        if path != name:
            write(assets / "models/item" / (path + ".json"), {"parent": f"{mod}:item/{name}"})
        variants.append({
            "type": "minecraft:item", "name": f"{mod}:{path}",
            "conditions": [{"condition": "minecraft:block_state_property", "block": f"{mod}:{name}",
                            "properties": {"accent": color, **properties}}],
        })
    write(resources / "data" / mod / "loot_tables/blocks" / (name + ".json"), {
        "type": "minecraft:block", "pools": [{"rolls": 1, "entries": [
            {"type": "minecraft:alternatives", "children": variants}],
            "conditions": [{"condition": "minecraft:survives_explosion"}]}]})

write(assets / "blockstates/wall_post.json", {"variants": {
    "facing=" + facing: {"model": f"{mod}:block/post", "y": angle}
    for facing, angle in (("north", 0), ("east", 90), ("south", 180), ("west", 270))
}})
write(assets / "models/item/wall_post.json", {"parent": f"{mod}:item/post"})

write(resources / "data" / mod / "loot_tables/blocks/glass_leaf.json", {
    "type": "minecraft:block", "pools": [{
        "rolls": 1,
        "entries": [{"type": "minecraft:alternatives", "children": [
            {"type": "minecraft:item", "name": f"{mod}:{item}",
             "conditions": [{"condition": "minecraft:block_state_property", "block": f"{mod}:glass_leaf",
                             "properties": {"layout": layout}}]}
            for layout, item in [("double", "tsuruhashi_door")] + [
                (f"{side}_{width}", f"tsuruhashi_door_{side}_{width}") for side, width in half_doors
            ]
        ]}],
        "conditions": [
            {"condition": "minecraft:survives_explosion"},
            {"condition": "minecraft:block_state_property", "block": f"{mod}:glass_leaf",
             "properties": {"tsuruhashi": "true", "separate": "true", "leaf_index": "0"}},
        ],
    }],
})

for style in ("apg", "psd"):
    name = "wide_" + style
    write(assets / f"blockstates/{name}.json", {"variants": {"": {"model": f"{mod}:block/span_cell"}}})
    texture = "apg_door_bottom_left" if style == "apg" else "psd_door_bottom_left_1"
    for width in (3, 4):
        write(assets / f"models/item/{name}_{width}.json", {
            "parent": "minecraft:item/generated", "textures": {"layer0": f"mtr:block/{texture}"}})
    write(resources / f"data/{mod}/loot_tables/blocks/{name}.json", {
        "type": "minecraft:block", "pools": [{"rolls": 1, "entries": [
            {"type": "minecraft:item", "name": f"{mod}:{name}_{width}", "conditions": [
                {"condition": "minecraft:block_state_property", "block": f"{mod}:{name}",
                 "properties": {"wide": str(width == 4).lower()}}]} for width in (3, 4)],
            "conditions": [{"condition": "minecraft:survives_explosion"},
                {"condition": "minecraft:block_state_property", "block": f"{mod}:{name}",
                 "properties": {"half": "lower", "leaf_index": "0"}}]}]})

preview = []
outliner = []
for group_name in ["fixed", "moving"]:
    children = []
    if group_name == "fixed":
        for dx, prefix in [(0, "left"), (16, "right")]:
            for dy, part in [(0, "post"), (16, "column"), (32, "crown")]:
                children.extend((prefix + "_" + label, (lo[0] + dx, lo[1] + dy, lo[2]),
                                 (hi[0] + dx, hi[1] + dy, hi[2]), color)
                                for label, lo, hi, color in parts[part])
    else:
        children.extend([
            ("left_carriage", (10.5, 3.8, 7), (11.5, 21.8, 9), "yellow"),
            ("right_carriage", (20.5, 3.8, 7), (21.5, 21.8, 9), "yellow"),
        ])
        for i in range(5):
            y = 4.8 + i * 4
            children.append((f"rope_{i + 1}", (11, y - 0.25, 7.75), (21, y + 0.25, 8.25), "rope"))
    outliner.append({"name": group_name, "origin": [0, 0, 0], "uuid": uid(group_name),
                     "isOpen": True, "children": [uid(group_name + label) for label, *_ in children]})
    preview.extend({"name": label, "from": lo, "to": hi, "origin": [0, 0, 0],
                    "uuid": uid(group_name + label), "type": "cube", "box_uv": False,
                    "faces": {face: {"uv": [0, 0, 16, 16], "texture": list(colors).index(color)}
                              for face in faces}}
                   for label, lo, hi, color in children)
write(root / "models/rope_platform_door.bbmodel", {
    "meta": {"format_version": "4.10", "model_format": "free", "box_uv": False},
    "name": "rope_platform_door", "resolution": {"width": 16, "height": 16},
    "elements": preview, "outliner": outliner,
    "textures": [{"name": name + ".png", "id": str(i), "uuid": uid(name), "mode": "bitmap",
                  "source": "data:image/png;base64," + b64encode(png(16, 16, rgb)).decode()}
                 for i, (name, rgb) in enumerate(colors.items())],
})

# Fixed panels have no raising mechanism. Narrow infill pieces meet the inset post casing.
def panel_parts(start, end):
    return [
        ("foot", (start, 0, 6), (end, 1, 10), "base"),
        ("sill", (start, 1, 6.1), (end, 1.5, 9.9), "rail"),
        ("skin", (start, 1.5, 6.5), (end, 20.4, 9.5), "metal"),
        ("accent_line", (start, 20.4, 6.5), (end, 21.15, 9.5), "blue"),
        ("lip", (start, 21.15, 6.5), (end, 21.75, 9.5), "metal"),
        ("cap", (start, 21.75, 6.05), (end, 22.5, 9.95), "metal"),
    ]


def panel_end(side, x):
    x += .015 if side == "left" else -.015
    return [
        (side + "_edge", (x, 1.5, 6), (x + 1.75, 20.4, 10), "metal"),
        (side + "_slot", (x + .45, 5.5, 10), (x + 1.3, 19.8, 10.15), "sensor"),
        (side + "_latch", (x + .55, 3, 10), (x + 1.2, 3.75, 10.15), "base"),
        (side + "_cap", (x, 20.4, 5.9), (x + 1.75, 22.55, 10.1), "blue"),
    ]


body = panel_parts(0, 16)
left_end = panel_end("left", 0)
right_end = panel_end("right", 14.25)
panel = body + left_end + right_end
multipart = []
for name, elements, condition in [
        ("fixed_panel", body, {}),
        ("panel_end_left", left_end, {"left_end": "true"}),
        ("panel_end_right", right_end, {"right_end": "true"}),
        ("trim_left", panel_parts(-5, 0), {"left_trim": "true"}),
        ("trim_right", panel_parts(16, 21), {"right_trim": "true"})]:
    model = f"{mod}:block/{name}"
    write(assets / "models/block" / (name + ".json"), {
        "parent": "minecraft:block/block", "textures": {**textures, "particle": textures["metal"]},
        "elements": [{"from": lo, "to": hi, "faces": block_faces(material)} for _, lo, hi, material in elements],
    })
    for facing, angle in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
        multipart.append({"when": {"facing": facing, **condition}, "apply": {"model": model, "y": angle}})
write(assets / "blockstates/fixed_panel.json", {"multipart": multipart})
write(assets / "models/item/fixed_panel.json", {
    "parent": "minecraft:block/block", "textures": textures,
    "elements": [{"from": lo, "to": hi, "faces": block_faces(material)} for _, lo, hi, material in panel], "display": {
    "gui": {"rotation": [25, 215, 0], "translation": [0, -2, 0], "scale": [.57, .57, .57]}}})
model = json.loads((root / "models/rope_platform_door.bbmodel").read_text())
model["name"] = "fixed_panel"
model["elements"] = [{"name": label, "from": lo, "to": hi, "origin": [0, 0, 0], "type": "cube",
                      "uuid": uid("panel_" + label), "box_uv": False,
                      "faces": {face: {"uv": [0, 0, 16, 16], "texture": list(colors).index(color)}
                                for face in faces}} for label, lo, hi, color in panel]
model["outliner"] = [{"name": "fixed", "uuid": uid("panel"), "origin": [0, 0, 0],
                      "children": [part["uuid"] for part in model["elements"]]}]
write(root / "models/fixed_panel.bbmodel", model)

# The two inner cabinet panels carry small warning decals next to the opening.
(assets / "textures/entity/paint.png").write_bytes(png(128, 64, (255, 255, 255)))
write(assets / "blockstates/glass_leaf.json", {"variants": {"": {"model": f"{mod}:block/span_cell"}}})


def casing(index):
    boxes = [
        ("base", (0, 0, 5.4), (16, 1, 10.6), "base"),
        ("shell", (.035, 1, 5.2), (15.965, 19.5, 10.8), "metal"),
        ("stripe", (0, 19.5, 5.2), (16, 21, 10.8), "blue"),
        ("cap", (0, 21, 5), (16, 22.5, 11), "metal"),
        ("gasket", (0, 1, 5.35), (16, 19.5, 10.65), "rail"),
    ]
    if index in (1, 2):
        x = 11 if index == 1 else 1
        boxes.append(("notice", (x, 9, 10.8), (x + 4, 10.7, 10.88), "blue"))
        for i in range(3):
            left = x + .3 + i * 1.3
            boxes.append((f"mark_{i}", (left, 11.2, 10.8), (left + .8, 12.25, 10.87), "warning"))
            boxes.append((f"label_{i}", (left, 9.45, 10.88), (left + .65, 10.2, 10.93), "metal"))
        edge = 15.85 if index == 1 else 0
        boxes.append(("slot", (edge, 1, 6.7), (edge + .15, 21, 9.3), "sensor"))
    return boxes


def leaf_boxes(width):
    w = width * 8
    return [
        ("skirt", (0, .8, 7.15), (w, 4.4, 8.85), "metal"),
        ("frame_l", (0, 4.4, 7.15), (1, 21, 8.85), "metal"),
        ("frame_r", (w - 1, 4.4, 7.15), (w, 21, 8.85), "metal"),
        ("frame_top", (1, 20, 7.15), (w - 1, 21, 8.85), "metal"),
        ("seal_bottom", (1, 4.4, 7.28), (w - 1, 5.5, 8.72), "sensor"),
        ("seal_top", (1, 19.45, 7.28), (w - 1, 20, 8.72), "sensor"),
        ("seal_l", (1, 5.5, 7.28), (1.55, 19.45, 8.72), "sensor"),
        ("seal_r", (w - 1.55, 5.5, 7.28), (w - 1, 19.45, 8.72), "sensor"),
        ("glass", (1.55, 5.5, 7.85), (w - 1.55, 19.45, 8.15), "glass"),
    ]


variants = {}
for i in range(4):
    name = f"glass_case_{i}"
    write(assets / "models/block" / (name + ".json"), {
        "textures": {**textures, "particle": textures["metal"]},
        "elements": [{"from": lo, "to": hi, "faces": block_faces(material)}
                     for _, lo, hi, material in casing(i)]})
    for facing, angle in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
        variants[f"facing={facing},part={i}"] = {"model": f"{mod}:block/{name}", "y": angle}

for width in (3, 4):
    name = f"glass_gate_{width}"
    write(assets / "blockstates" / (name + ".json"), {"variants": variants})
    model = json.loads((root / "models/rope_platform_door.bbmodel").read_text())
    model.update(name=name, elements=[], outliner=[])
    icon = []
    groups = [(f"cabinet_{i}", 16 * (i if i < 2 else i + width), casing(i)) for i in range(4)]
    groups.extend([("left_leaf", 32, leaf_boxes(width)), ("right_leaf", 32 + width * 8, leaf_boxes(width))])
    for group, offset, boxes in groups:
        children = []
        for label, lo, hi, color in boxes:
            key = uid(name + group + label)
            children.append(key)
            lower = [lo[0] + offset, lo[1], lo[2]]
            upper = [hi[0] + offset, hi[1], hi[2]]
            model["elements"].append({"name": label, "uuid": key, "type": "cube",
                "from": lower, "to": upper, "origin": [offset, 0, 0], "box_uv": False,
                "faces": {face: {"uv": [0, 0, 16, 16], "texture": list(colors).index(color)} for face in faces}})
            if color != "glass":
                def icon_point(point):
                    return [point[0] / (width + 4), point[1] * .38 + 3.5, point[2]]
                icon.append({"from": icon_point(lower), "to": icon_point(upper), "faces": block_faces(color)})
        model["outliner"].append({"name": group, "uuid": uid(name + group), "origin": [offset, 0, 0],
                                   "children": children})
    write(root / "models" / (name + ".bbmodel"), model)
    write(assets / "models/item" / (name + ".json"), {"parent": "minecraft:block/block", "textures": textures,
          "elements": icon, "display": {"gui": {"rotation": [12, 18, 0], "scale": [.94, .94, .94]}}})


def tsuru_cabinet():
    parts = [
        ("floor_plate", (0, 0, 4.45), (16, .37, 11.55), "sensor"),
        ("front_shell", (0, .37, 9.56), (16, 20.59, 11.22), "tsuru_case"),
        ("back_shell", (0, .37, 4.78), (16, 20.59, 6.44), "tsuru_case"),
        ("track_separator_lower", (.05, 1.02, 7.92), (15.95, 1.24, 8.08), "tsuru_case"),
        ("track_separator_upper", (.05, 20.45, 7.92), (15.95, 20.59, 8.08), "tsuru_case"),
        # Close the visible slit between the guide tracks at the cabinet ends.
        # Stay between the two moving leaf planes.
        ("guide_end_left", (0, 1.02, 7.91), (.34, 20.45, 8.09), "sensor"),
        ("guide_end_right", (15.66, 1.02, 7.91), (16, 20.45, 8.09), "sensor"),
        ("guide_sill", (0, .37, 6.44), (16, 1.02, 9.56), "tsuru_case"),
        ("guide_header", (0, 20.45, 6.44), (16, 20.59, 9.56), "tsuru_case"),
        ("lid_edge", (0, 20.59, 4.67), (16, 20.84, 11.33), "tsuru_case"),
        ("lid", (0, 20.84, 4.85), (16, 21, 11.15), "tsuru_lid"),
        ("seam_top", (.48, 19.58, 11.22), (15.52, 19.67, 11.25), "sensor"),
        ("seam_bottom", (.48, .83, 11.22), (15.52, .92, 11.25), "sensor"),
        ("seam_left", (.48, .92, 11.22), (.57, 19.58, 11.25), "sensor"),
        ("seam_right", (15.43, .92, 11.22), (15.52, 19.58, 11.25), "sensor"),
    ]
    for i, x in enumerate((2.0, 13.65)):
        parts.append((f"screw_{i}", (x, 18.63, 11.22), (x+.32, 18.95, 11.29), "tsuru_lid"))
    for side, x in (("left", -.035), ("right", 15.995)):
        for i, (y, z) in enumerate(((1.36, 5.58), (1.36, 10.10), (18.62, 5.58), (18.62, 10.10))):
            parts.append((f"{side}_bolt_{i}", (x, y, z), (x+.04, y+.24, z+.24), "tsuru_lid"))
    return parts


def tsuru_stickers(index):
    label_x = 12.1 if index in (1, 3) else 1.6
    middle = label_x + 1.15
    parts = [
        ("white_notice", (label_x, 14.76, 11.22), (label_x+2.3, 17.73, 11.25), "metal"),
        ("notice_footer", (label_x+.30, 15.03, 11.25), (label_x+2, 15.28, 11.27), "rail"),
        ("boarding_ring", (middle-.61, 15.77, 11.25), (middle+.61, 17.30, 11.27), "blue"),
        ("boarding_ring_center", (middle-.36, 16.04, 11.27), (middle+.36, 17.03, 11.29), "metal"),
    ]
    for mark, y in enumerate((6.12, 8.12, 10.12)):
        parts.extend([
            (f"warning_{mark}_wide", (middle-.49, y+.18, 11.22), (middle+.49, y+.77, 11.25), "warning"),
            (f"warning_{mark}_bottom", (middle-.30, y, 11.22), (middle+.30, y+.18, 11.25), "warning"),
            (f"warning_{mark}_top", (middle-.30, y+.77, 11.22), (middle+.30, y+.95, 11.25), "warning"),
            (f"warning_{mark}_center", (middle-.25, y+.23, 11.25), (middle+.25, y+.72, 11.267), "metal"),
            (f"warning_{mark}_legend", (middle-.45, y-.32, 11.22), (middle+.45, y-.24, 11.24), "rail"),
        ])
    return parts


def tsuru_leaf(window):
    if not window:
        # Keep these pocket returns in sync with GlassRenderer.pocketFrame.
        return [
            ("solid_panel", (.04, 1.65, 7.57), (15.96, 20.1, 8.43), "tsuru_leaf"),
            ("pocket_bottom", (0, 1.30, 5.95), (16, 1.57, 8.70), "tsuru_leaf"),
            ("pocket_top", (0, 20.18, 5.95), (16, 20.45, 8.70), "tsuru_leaf"),
            ("pocket_back_lower", (0, 1.57, 5.95), (16, 2.20, 6.14), "tsuru_leaf"),
            ("pocket_back_upper", (0, 19.55, 5.95), (16, 20.18, 6.14), "tsuru_leaf"),
            ("pocket_front_lower", (0, 1.57, 8.43), (16, 2.20, 8.70), "tsuru_leaf"),
            ("pocket_front_upper", (0, 19.55, 8.43), (16, 20.18, 8.70), "tsuru_leaf"),
            ("pocket_closed_end", (0, 1.57, 5.95), (.025, 20.18, 8.70), "tsuru_leaf"),
        ]

    left, right = 2.60, 13.40
    bottom, top = 4.30, 15.05
    parts = [
        ("lower_rail", (.04, 1.65, 7.57), (15.96, bottom, 8.43), "tsuru_leaf"),
        ("upper_rail", (.04, top, 7.57), (15.96, 20.1, 8.43), "tsuru_leaf"),
    ]
    # These sections mirror the rounded window geometry in GlassRenderer.
    sections = [(bottom+1, top-1, 0)]
    for y0, y1, inset in ((0, .15, .75), (.15, .35, .44), (.35, .62, .23), (.62, 1, .08)):
        sections.extend([(bottom+y0, bottom+y1, inset), (top-y1, top-y0, inset)])
    for i, (y0, y1, inset) in enumerate(sections):
        parts.extend([
            (f"left_stile_{i}", (.04, y0, 7.57), (left+inset, y1, 8.43), "tsuru_leaf"),
            (f"right_stile_{i}", (right-inset, y0, 7.57), (15.96, y1, 8.43), "tsuru_leaf"),
            (f"window_{i}", (left+inset, y0, 7.94), (right-inset, y1, 8.06), "glass"),
        ])
    return parts


variants = {}
model = json.loads((root / "models/rope_platform_door.bbmodel").read_text())
model.update(name="tsuruhashi_gate", elements=[], outliner=[])
for name, rgb in {
    "tsuru_case": (91, 97, 97),
    "tsuru_lid": (167, 172, 166),
    "tsuru_leaf": (27, 31, 32),
}.items():
    colors[name] = rgb
    textures[name] = f"{mod}:block/{name}"
    texture = png(16, 16, rgb)
    (assets / "textures/block" / f"{name}.png").write_bytes(texture)
    model["textures"].append({"name": f"{name}.png", "id": str(len(model["textures"])),
                              "uuid": uid(name), "mode": "bitmap",
                              "source": "data:image/png;base64," + b64encode(texture).decode()})
icon = []
plain_icon = []
sticker_names = {label for label, *_ in tsuru_stickers(0)}
cabinet = tsuru_cabinet()
track_offset = .042 * 16
groups = [(f"cabinet_{i}", 16 * (i if i < 2 else i + 3), 0, 1, cabinet + tsuru_stickers(i)) for i in range(4)]
groups += [(f"moving_{i}", 32 + 12*i, -track_offset if i in (1, 2) else track_offset, .75, tsuru_leaf(i in (1, 2)))
           for i in range(4)]
write(assets / "models/block/tsuruhashi_case_plain.json", {
    "ambientocclusion": False,
    "textures": {**textures, "particle": textures["tsuru_case"]},
    "elements": [{"from": lo, "to": hi, "faces": block_faces(color)} for _, lo, hi, color in cabinet],
})
orientations = (("north", 0), ("east", 90), ("south", 180), ("west", 270))
for i in range(4):
    name = f"tsuruhashi_case_{i}"
    write(assets / "models/block" / (name + ".json"), {
        "ambientocclusion": False,
        "textures": {**textures, "particle": textures["tsuru_case"]},
        "elements": [{"from": lo, "to": hi, "faces": block_faces(color)}
                     for _, lo, hi, color in cabinet + tsuru_stickers(i)],
    })
    for facing, angle in orientations:
        variants[f"facing={facing},part={i},stickers=true"] = {"model": f"{mod}:block/{name}", "y": angle}
        variants[f"facing={facing},part={i},stickers=false"] = {"model": f"{mod}:block/tsuruhashi_case_plain", "y": angle}
for group, offset, depth, scale, boxes in groups:
    children = []
    mirrored = group in ("moving_2", "moving_3")
    pivot = offset + 16 * scale if mirrored else offset
    for label, lo, hi, color in boxes:
        key = uid("tsuruhashi_gate/" + group + "/" + label)
        children.append(key)
        lower, upper = ([point[0]*scale + offset, point[1], point[2] + depth] for point in (lo, hi))
        if mirrored:
            lower[0], upper[0] = offset + (16-hi[0])*scale, offset + (16-lo[0])*scale
        model["elements"].append({
            "name": label, "uuid": key, "type": "cube", "from": lower, "to": upper,
            "origin": [pivot, 0, 8 + depth], "box_uv": False,
            "faces": {face: {"uv": [0, 0, 16, 16], "texture": list(colors).index(color)} for face in faces},
        })
        if color != "glass":
            part = {"from": [lower[0]/7, lower[1]*.4+3.5, lower[2]],
                    "to": [upper[0]/7, upper[1]*.4+3.5, upper[2]], "faces": block_faces(color)}
            icon.append(part)
            if label not in sticker_names:
                plain_icon.append(part)
    model["outliner"].append({"name": group, "uuid": uid("tsuruhashi_gate/" + group),
                              "origin": [pivot, 0, 8 + depth], "children": children})
write(assets / "blockstates/tsuruhashi_gate.json", {"variants": variants})
for name, elements in (("tsuruhashi_gate", icon), ("tsuruhashi_gate_plain", plain_icon)):
    write(assets / "models/item" / f"{name}.json", {
        "parent": "minecraft:block/block", "textures": textures, "elements": elements,
        "display": {"gui": {"rotation": [12, 18, 0], "scale": [.94, .94, .94]}},
    })
write(root / "models/tsuruhashi_gate.bbmodel", model)
plain_elements = [element for element in model["elements"] if element["name"] not in sticker_names]
plain_ids = {element["uuid"] for element in plain_elements}
plain_model = {
    **model, "name": "tsuruhashi_gate_plain", "elements": plain_elements,
    "outliner": [{**group, "children": [key for key in group["children"] if key in plain_ids]}
                 for group in model["outliner"]],
}
write(root / "models/tsuruhashi_gate_plain.bbmodel", plain_model)
write(assets / "blockstates/tsuruhashi_wall.json", {"variants": {
    f"facing={facing},stickers={stickers}": variants[f"facing={facing},part=0,stickers={stickers}"]
    for facing, _ in orientations for stickers in ("true", "false")
}})
for name, case in (("tsuruhashi_wall", "tsuruhashi_case_0"), ("tsuruhashi_wall_plain", "tsuruhashi_case_plain")):
    write(assets / "models/item" / f"{name}.json", {
        "parent": f"{mod}:block/{case}",
        "display": {"gui": {"rotation": [20, 20, 0], "translation": [0, -1, 0], "scale": [.68, .68, .68]}},
    })

for name, base, outliner, shift in (
        ("tsuruhashi_door", model, model["outliner"][4:], 32),
        ("tsuruhashi_wall", model, model["outliner"][:1], 0),
        ("tsuruhashi_wall_plain", plain_model, plain_model["outliner"][:1], 0)):
    uuids = {uuid for group in outliner for uuid in group["children"]}
    elements = [
        {**element, **{key: [element[key][0] - shift, *element[key][1:]]
                       for key in ("from", "to", "origin")}}
        for element in base["elements"] if element["uuid"] in uuids
    ]
    write(root / "models" / f"{name}.bbmodel", {
        **base, "name": name, "elements": elements,
        "outliner": [{**group, "origin": [group["origin"][0] - shift, *group["origin"][1:]]}
                     for group in outliner],
    })
    if name == "tsuruhashi_door":
        icon = []
        for element in elements:
            color = list(colors)[element["faces"]["north"]["texture"]]
            if color == "glass":
                continue
            icon.append({
                "from": [element["from"][0] / 3, element["from"][1] * .6 + 2, element["from"][2]],
                "to": [element["to"][0] / 3, element["to"][1] * .6 + 2, element["to"][2]],
                "faces": block_faces(color),
            })
        write(assets / "models/item/tsuruhashi_door.json", {
            "parent": "minecraft:block/block", "textures": textures, "elements": icon,
            "display": {"gui": {"rotation": [8, 16, 0], "scale": [.92, .92, .92]}},
        })

for side, width in half_doors:
    name = f"tsuruhashi_door_{side}_{width}"
    elements = []
    outliner = []
    icon = []
    for stage in range(2):
        pane = stage == 1
        depth = -track_offset if pane else track_offset
        label = "glass_leaf" if pane else "solid_leaf"
        leaf_width = width / 2
        pivot = stage * leaf_width * 16 if side == "left" else width * 16 - stage * leaf_width * 16
        origin = [pivot, 0, 8 + depth]
        children = []
        for part, lo, hi, color in tsuru_leaf(pane):
            key = uid(f"{name}/{label}/{part}")
            children.append(key)
            points = [pivot + x * leaf_width * (1 if side == "left" else -1) for x in (lo[0], hi[0])]
            lower = [min(points), lo[1], lo[2] + depth]
            upper = [max(points), hi[1], hi[2] + depth]
            elements.append({
                "name": part, "uuid": key, "type": "cube", "from": lower, "to": upper,
                "origin": origin, "box_uv": False,
                "faces": {face: {"uv": [0, 0, 16, 16], "texture": list(colors).index(color)} for face in faces},
            })
            if color != "glass":
                icon.append({
                    "from": [lower[0] / width, lower[1] * .6 + 2, lower[2]],
                    "to": [upper[0] / width, upper[1] * .6 + 2, upper[2]],
                    "faces": block_faces(color),
                })
        outliner.append({"name": label, "uuid": uid(f"{name}/{label}"), "origin": origin, "children": children})
    write(root / "models" / f"{name}.bbmodel", {**model, "name": name, "elements": elements, "outliner": outliner})
    write(assets / "models/item" / f"{name}.json", {
        "parent": "minecraft:block/block", "textures": textures, "elements": icon,
        "display": {"gui": {"rotation": [8, 16, 0], "scale": [.92, .92, .92]}},
    })
