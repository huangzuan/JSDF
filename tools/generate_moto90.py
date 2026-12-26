"""Build the MF97 freight pair and the standard-gauge Mi19 transport preset."""
import base64
import copy
import json
import math
from uuid import NAMESPACE_URL, uuid5

from PIL import Image, ImageDraw

from generate_1230 import ASSETS, CATALOG, path_for
from generate_5800_sets import mark, save

GROUP = "kintetsu_moto90_mf97_mi19_takayasu"
TITLE = "高安回送 モト97＋Mi19＋モト98"
TARGET = ASSETS / "kintetsu_moto90"
FACES = ("north", "south", "east", "west", "up", "down")
COLORS = {
    "brown": "#ad4029", "dark": "#763426", "yellow": "#f7cb60",
    "under": "#353638", "deck": "#66615a", "rail": "#aaa69b",
    "glass": "#3c5663", "rubber": "#191b1c", "white": "#fff3bf", "red": "#d94040",
}


def freight_model(number, sign, template, cargo):
    model = copy.deepcopy(template)
    model.update(name=f"moto{number}", model_identifier=f"moto{number}",
                 resolution={"width": 512, "height": 512}, elements=[], outliner=[])
    texture = Image.new("RGBA", (512, 512))
    draw = ImageDraw.Draw(texture)
    uv = {}
    for index, (key, value) in enumerate(COLORS.items()):
        x = index * 8
        draw.rectangle((x, 0, x + 7, 7), fill=value)
        uv[key] = [x + 1, 1, x + 7, 7]
    draw.rectangle((0, 16, 63, 31), fill=COLORS["brown"])
    mark(texture, (5, 18, 54, 12), str(number), "#fff4d7")
    uv["number"] = [0, 16, 64, 32]
    # Whole cab face, including the two V stripes wrapping from the sides.
    draw.rectangle((0,64,319,383),fill=COLORS["brown"])
    draw.rectangle((0,108,319,117),fill=COLORS["yellow"])
    for y,h in ((239,15),(280,8)):
        draw.polygon([(0,y),(159,y+51),(319,y),(319,y+h),(159,y+51+h),(0,y+h)],fill=COLORS["yellow"])
    for left in (18,170):
        draw.rounded_rectangle((left,135,left+130,236),radius=9,fill="#252626")
        for row in range(141,231):
            t=(row-141)/90
            color=tuple(round(a*(1-t)+b*t) for a,b in zip((63,79,82),(35,44,44)))
            draw.line((left+6,row,left+124,row),fill=color)
        draw.line((left+73,234,left+111,197),fill="#b1aaa0",width=2)
    mark(texture,(244,120,23,10),str(number),"white")
    uv["cabfront"]=[0,64,320,384]
    groups = {}

    def box(key, low, high, color, group="shell", face_colors=None):
        el_id = str(uuid5(NAMESPACE_URL, f"moto90/{number}/{key}"))
        lo, hi = low.copy(), high.copy()
        lo[2], hi[2] = sorted((lo[2] * sign, hi[2] * sign))
        colors = face_colors or {}
        if sign < 0:
            colors = {{"north": "south", "south": "north"}.get(face, face): value
                      for face, value in colors.items()}
        part = {"name": group, "type": "cube", "uuid": el_id, "origin": [0, 0, 0],
                "from": lo, "to": hi, "box_uv": False, "faces": {
                    face: {"uv": uv[colors.get(face, color)].copy(), "texture": 0} for face in FACES}}
        model["elements"].append(part)
        groups.setdefault(group, []).append(el_id)
        return part

    box("frame", [-21, -3, -163], [21, 2, 163], "dark")
    box("deck", [-20, 2, -119], [20, 4, 163], "deck")
    for x in (-20, 19):
        box(f"sill{x}", [x, 0, -163], [x+1, 1, 163], "yellow")
    for x in (-11.48, -8.54, 8.54, 11.48):
        box(f"deck rail{x}", [x-.4, 4, -117], [x+.4, 5, 159], "rail")
    radius = 4.0
    nose = -163.3
    tangent = nose + radius
    box("cab lower", [-20, 2, tangent], [20, 23, -117], "brown")
    box("cab rear", [-20, 23, -119], [20, 36, -117], "brown")
    box("cab fascia",[-16,2,nose],[16,36,tangent],"brown",face_colors={"north":"cabfront"})
    # Sweep each front corner from the windscreen plane into the side wall.
    for side in (-1,1):
        for i in range(10):
            theta=(i+.5)*math.pi/20
            x=side*(16+radius*math.sin(theta))
            z=tangent-radius*math.cos(theta)
            half=radius*math.sin(math.pi/40)+.012
            for j,(lo,hi,color) in enumerate(((2,12.2,"brown"),(12.2,13.05,"yellow"),
                    (13.05,15.81,"brown"),(15.81,17.41,"yellow"),(17.41,30.26,"brown"),
                    (30.26,31.33,"yellow"),(31.33,36,"brown"))):
                arc=box(f"nose radius {side}/{i}/{j}",[x-half,lo,z],[x+half,hi,z+.5],color)
                arc.update(origin=[x,0,z*sign],rotation=[0,-side*sign*math.degrees(theta),0])
    # The front radius carries over the roof as the roof shoulder rolls inward.
    for i in range(80):
        x=-20+(i+.5)*.5
        dx=max(0,abs(x)-16)
        curve=math.sqrt(max(0,1-(dx/radius)**2))
        front=tangent-radius*curve
        height=36+3.5*curve
        box(f"rolled roof {i}",[x-.25,36,front],[x+.25,height,-116.8],"brown")
    for side in (-1,1):
        def panel(key, y, top, z, end, depth, paint):
            lo,hi=sorted((side*19.1,side*depth))
            box(f"{key}/{side}",[lo,y,z],[hi,top,end],paint)
        panel("side wall",22,36,tangent,-118,19.8,"brown")
        panel("cab door seal",3,36,-158,-141,20.12,"dark")
        panel("cab door skin",3.5,35.6,-157.5,-141.5,20.22,"brown")
        panel("window gasket",23,34,-155.7,-143.2,20.32,"rubber")
        panel("door glass",23.6,33.5,-155,-144,20.36,"glass")
        for y,h in ((12.2,.85),(15.81,1.60),(30.26,1.07)):
            panel(f"stripe{y}",y,y+h,tangent,-117,20.42,"yellow")
        panel("grab rail",9,20,-159,-158.6,20.9,"rail")
        panel("step",-1,0,-158,-141,21.6,"under")
    for x in (-11.5,11.5):
        for r,z,paint,group in ((2.8,-164.1,"dark","shell"),(2.15,-164.4,"white","headlamp")):
            for j in range(9):
                dx=r*(1-((j+.5)*2/9-1)**2)**.5
                box(f"lamp{x}/{r}/{j}",[x-dx,35.8-r+j*2*r/9,z],
                    [x+dx,35.8-r+(j+1)*2*r/9,z+1.3],paint,group)
        box(f"tail housing{x}",[x*1.32-1.35,7,-164],[x*1.32+1.35,10.3,-163.3],"rubber")
        box(f"marker{x}",[x*1.32-1,8,-164.1],[x*1.32+1,9.7,-164],"red","taillamp")
    for z in range(-110,160,12):
        box(f"deck crossmember{z}",[-19,-3.8,z],[19,-1,z+1.5],"under")
        for x in (-19,19):
            box(f"tie down{x}/{z}",[x-.32,3,z],[x+.32,5.5,z+.7],"rail")
    for z in (-163, 163):
        box(f"coupler{z}", [-3, -3, z-3.5], [3, 0, z+3.5], "under")
    for i, z in enumerate((-44, 12, 55)):
        box(f"underfloor{i}", [-15, -9, z-12], [15, -3, z+12], "under")
    pan_z = -131 if number == 97 else -138
    box("collector base", [-8, 39.5, pan_z-7], [8, 41, pan_z+7], "under")
    for x in (-5, 5):
        for direction in (-1, 1):
            for y, z in ((41, pan_z), (48, pan_z+direction*6)):
                beam = box(f"collector arm{x}/{direction}/{y}", [x-.45, y, z-.45],
                           [x+.45, y+9.2, z+.45], "rail")
                beam.update(origin=[x, y, z*sign], rotation=[(-direction if y == 48 else direction)*41*sign, 0, 0])
    box("contact strip", [-14, 55, pan_z-1], [14, 56, pan_z+1], "under")
    # Load the removed narrow-gauge running bogies, two per carrier.
    for slot, z in enumerate((-53, 73)):
        for i, original in enumerate(cargo["elements"]):
            lo, hi = original["from"], original["to"]
            box(f"load{slot}/{i}", [lo[0], lo[1]+5-min(e["from"][1] for e in cargo["elements"]), lo[2]+z],
                [hi[0], hi[1]+5-min(e["from"][1] for e in cargo["elements"]), hi[2]+z], "under")
        for x in (-12, 12):
            for end in (-1, 1):
                box(f"chock{slot}/{x}/{end}", [x-1, 4, z+end*23-1],
                    [x+1, 6, z+end*23+1], "yellow")
    model["outliner"] = [{"name": group, "origin": [0, 0, 0], "children": children,
                         "uuid": str(uuid5(NAMESPACE_URL, f"moto90/{number}/{group}"))}
                        for group, children in groups.items()]
    tex = TARGET / "textures" / f"moto{number}.png"
    texture.save(tex)
    model["textures"] = [{"id": "0", "name": tex.name, "width": 512, "height": 512,
                          "source": "data:image/png;base64," + base64.b64encode(tex.read_bytes()).decode("ascii")}]
    save(TARGET / "models" / f"moto{number}.bbmodel", model)


def main():
    catalog = json.loads(CATALOG.read_text())
    cars = {v["id"]: v for v in catalog["vehicles"]}
    for name in ("models", "properties", "textures"):
        (TARGET / name).mkdir(parents=True, exist_ok=True)
    standard = cars["kintetsu_1435_vw35_cab_1"]
    standard_bogie = path_for(standard["bogie1Models"][0]["modelResource"])
    template = json.loads(standard_bogie.read_text())
    cargo = json.loads(path_for("kintetsu6400:models/bogie.bbmodel").read_text())
    additions = []
    for number, sign, role in ((97, 1, "cab_1"), (98, -1, "cab_2")):
        freight_model(number, sign, template, cargo)
        donor = copy.deepcopy(cars[f"kintetsu_1435_vw35_{role}"])
        ref = donor["models"][0]
        props = json.loads(path_for(ref["modelPropertiesResource"]).read_text())
        props["parts"] = [part for part in props["parts"]
                          if set(part["names"]) <= {"shell", "headlamp", "taillamp"}]
        save(TARGET / "properties" / f"moto{number}.json", props)
        ref.update(modelResource=f"kintetsu_moto90:models/moto{number}.bbmodel",
                   textureResource=f"kintetsu_moto90:textures/moto{number}.png",
                   modelPropertiesResource=f"kintetsu_moto90:properties/moto{number}.json")
        donor.update(id=f"{GROUP}_moto{number}", name=f"{TITLE} モト{number}",
                     description="近鉄モト90形 MF97・狭軌台車積載",
                     length=20.84, bogie1Position=-5.7, bogie2Position=5.7,
                     hasGangway1=False, hasGangway2=False)
        additions.append(donor)
    for role, number in (("cab_1", 6419), ("cab_2", 6519)):
        car = copy.deepcopy(cars[f"kintetsu_6419_mi19_{role}"])
        car.update(id=f"{GROUP}_{number}", name=f"{TITLE} {number} 標準軌仮台車",
                   description="6419系 Mi19・標準軌仮台車・高安回送",
                   bogie1Models=copy.deepcopy(standard["bogie1Models"]),
                   bogie2Models=copy.deepcopy(standard["bogie2Models"]))
        ref = car["models"][0]
        props = json.loads(path_for(ref["modelPropertiesResource"]).read_text())
        unpowered = {"headlamp", "taillamp", "front_dest", "side_dest",
                     "next_station_lcd", "k1620_ad", "k1620_header"}
        props["parts"] = [part for part in props["parts"] if unpowered.isdisjoint(part["names"])]
        save(TARGET / "properties" / f"mi19_{number}.json", props)
        ref["modelPropertiesResource"] = f"kintetsu_moto90:properties/mi19_{number}.json"
        additions.insert(len(additions)-1, car)
    for car in additions:
        car["tags"] = [tag for tag in car["tags"] if not tag.startswith("family:")] + [f"family:{GROUP}"]
    catalog["vehicles"] = [car for car in catalog["vehicles"] if not car["id"].startswith(GROUP + "_")] + additions
    catalog["train_formations"] = [row for row in catalog["train_formations"] if not row["prefix"].startswith(GROUP)]
    catalog["train_formations"].append({"prefix": GROUP, "fixed_only": True, "items": [
        {"id": car["id"], "whitelisted_cars": str(i)} for i, car in enumerate(additions, 1)]})
    save(CATALOG, catalog)


if __name__ == "__main__":
    main()
