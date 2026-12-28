"""Repair the packed 5200 body without rebuilding it from the altered 5800 donor."""
import base64
from copy import deepcopy
import json
import math
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1] / "train-pack/assets/kintetsu5200"


def repair(model, texture, stem, seats):
    elements = model["elements"]
    groups = {g["name"]: g for g in model["outliner"]}
    retro = "vx05" in stem
    cab = stem.endswith(("cab_a", "cab_b", "link_a", "link_b"))
    linked = "_link_" in stem
    sign = -1 if stem.endswith("_a") else 1
    red = "#202c49" if retro else "#932036"
    cream = "#f5e9a7" if retro else "#f3eee3"
    frame = "#272a2e"
    roof = "#b9babb"
    removed = set()
    glass = None
    side_windows = []
    seen = set()
    slots = {}
    cursor = [0, 832, 0]

    def tile(e, color):
        w, h, d = [int(b-a+.5) for a,b in zip(e["from"], e["to"])]
        key = w,h,d,color
        if key not in slots:
            if cursor[0]+2*(w+d)+2 > texture.width:
                cursor[:] = [0, cursor[1]+cursor[2]+2, 0]
            x,y = cursor[:2]
            assert y+h+d <= texture.height
            assert not texture.crop((x,y,x+2*(w+d),y+h+d)).getbbox()
            texture.paste(color,(x,y,x+2*(w+d),y+h+d))
            slots[key] = (x,y)
            cursor[0] += 2*(w+d)+2
            cursor[2] = max(cursor[2],h+d)
        x,y = slots[key]
        e["uv_offset"] = [x,y]
        e["box_uv"] = True
        for face, rect in {
            "east": (0,d,d,d+h), "north": (d,d,d+w,d+h),
            "west": (d+w,d,2*d+w,d+h), "south": (2*d+w,d,2*d+2*w,d+h),
            "up": (d+w,d,d,0), "down": (d+2*w,0,d+w,d),
        }.items():
            a,b,c,f = rect
            e["faces"][face] = {"texture":0,"uv":[x+a,y+b,x+c,y+f]}

    def box(label, x1,y1,z1,x2,y2,z2,color, direction, group="shell"):
        z1,z2 = sorted((z1*direction,z2*direction))
        uid = str(uuid5(NAMESPACE_URL, stem+"/repair/"+label))
        e = dict(type="cube", name=group, uuid=uid, origin=[0,0,0],
                 **{"from":[x1,y1,z1],"to":[x2,y2,z2],"faces":{}})
        tile(e,color)
        groups[group]["children"].append(uid)
        elements.append(e)

    for e in elements:
        x,y,z = e["from"]
        X,Y,Z = e["to"]
        name = e["name"]
        direction = 1 if z+Z>0 else -1
        near, far = sorted((direction*z, direction*Z))
        # Keep the side glazing clear of the 12-unit sliding door pockets.
        if name in ("glass","shell","inside") and min(abs(x),abs(X))>=17 and 12<=near and far<=96 and y>=14 and Y<=32:
            for point in (e["from"],e["to"]):
                if math.isclose(abs(point[2]),18.3) or math.isclose(abs(point[2]),89.7):
                    point[2] = direction*(25 if abs(point[2])<54 else 83)
                elif abs(abs(point[2])-21.52)<.01 or abs(abs(point[2])-86.48)<.01:
                    point[2] = direction*(26 if abs(point[2])<54 else 82)
        if not cab or direction != sign:
            edge = min(abs(x),abs(X))
            end_window = (name in ("shell","glass") and near>=155 and far<=157
                          and y>=16 and Y<=30 and edge>=10 and max(abs(x),abs(X))<=19)
            side_window = (name in ("shell","glass") and edge>=20 and near>=120
                           and far<=154 and 10<=y<32 and Y<=32 and not e.get("rotation"))
            lining = (name=="inside" and edge>=17 and X-x<=2 and near>=120 and far<=155
                      and y<=29 and Y>=14 and far-near>=3)
            bench = (not cab and name=="inside" and edge>=10 and near>=121 and far<=154
                     and Y<=20 and (near,far) in ((121,122),(122,153),(153,154)))
            if name=="inside" and edge==9 and X-x==1 and Y==33 and near in (121,153):
                removed.add(e["uuid"])
                continue
            if end_window or side_window or lining or bench:
                removed.add(e["uuid"])
                continue
        if cab and sign*(z+Z)>314 and z==Z and 31<=y<=33 and X-x in (3,5) and e.get("rotation"):
            if linked:
                removed.add(e["uuid"])
                continue
            for face in ("north", "south"):
                a,b,c,d = e["faces"][face]["uv"]
                draw = ImageDraw.Draw(texture)
                draw.rectangle((a,b,c-1,d-1),fill=(0,0,0,0))
                draw.ellipse((a,b,c-1,d-1),fill="#fff6c9" if name=="headlamp" else frame)
                if name == "headlamp":
                    for u in (a,c-1):
                        for v in (b,d-1):
                            texture.putpixel((u,v),(241,228,189,150))
                if name=="shell":
                    draw.ellipse((a+1,b+1,c-2,d-2),fill="#c0b9ac")
        if cab and sign*(z+Z)>314 and z==Z and y==32 and X-x==4 and name=="shell":
            if linked:
                removed.add(e["uuid"])
                continue
            e["from"][0], e["to"][0] = (-12,-6) if x<0 else (6,12)
            e["from"][2] = e["to"][2] = sign*158.45
            tile(e,cream if retro else red)
            number = str((5151 if sign<0 else 5101) + (int(stem.split("vx")[1][:2])-1 if "vx" in stem else 0))
            for face in ("north","south"):
                a,b,c,d = e["faces"][face]["uv"]
                from generate_5800_sets import mark
                mark(texture,(a,b,c-a,d-b),number,red if retro else cream)
        if cab and e.get("rotation") and z==Z and sign*z==146.5 and X-x==4:
            removed.add(e["uuid"])
            continue
        if cab and e.get("rotation") and z==Z and X-x==1 and 148<sign*z<158 and abs(x+X)>24:
            # Keep the frontal glass wide but shorten the side return to five units.
            center = sign*(158-(158-sign*z)*5/9.5)
            e["origin"][2] = e["from"][2] = e["to"][2] = center
            angle = math.radians(e["rotation"][1])
            e["rotation"][1] = math.degrees(math.atan2(math.sin(angle)*5/9.5,math.cos(angle)))
            if abs(e["origin"][0])>21.99:
                e["rotation"][1] = -90 if e["origin"][0]*sign>0 else 90
            z = Z = center
        if cab and not e.get("rotation") and min(abs(x),abs(X))>=20:
            near,far = sorted((sign*z,sign*Z))
            if 120<=near and far<=144.5 and y>=0 and Y<=34:
                if name=="glass" and (y,Y)==(14,31):
                    side_windows.append(e)
                if name in ("shell","glass"):
                    removed.add(e["uuid"])
                    continue
        if name == "side_dest":
            cx,cy,cz = e["origin"]
            e["from"] = [cx-10.5,cy-1.5,cz]
            e["to"] = [cx+10.5,cy+1.5,cz]
            e["origin"][0] = 22.65 if cx>0 else -22.65
            for key in ("from","to"):
                e[key][0] += e["origin"][0]-cx
            tile(e,cream)
        if name == "front_dest":
            if linked:
                removed.add(e["uuid"])
            else:
                e["origin"] = [0,37,sign*159.2]
                e["from"] = [-6,35,sign*159.2]
                e["to"] = [6,39,sign*159.2]
                tile(e,cream)
        if linked and name == "inside" and y in (0,13) and Y in (13,15) and min(sign*z,sign*Z)>=147:
            if x == -20 and X == -5:
                e["to"][0] = -7
                tile(e,"#334047")
            elif x == 5 and X == 20:
                e["from"][0] = 7
                tile(e,"#334047")
        if cab and name == "inside" and (x,X,y,Y)==(-3,3,5,9) and 125<sign*(z+Z)/2<127:
            removed.add(e["uuid"])
        if cab and name in ("inside","glass") and sign*(z+Z)==253 and Z-z==1 and x>=-19 and X<=19:
            removed.add(e["uuid"])
        if cab and sign*(z+Z)>314 and x>=-6 and X<=6 and y<32 and Y<=32:
            if name == "glass" and X-x == 8:
                glass = e
                e["from"][1], e["to"][1] = 11, 28
                e["from"][2], e["to"][2] = sorted((158.6*sign,159.6*sign))
                tile(e,(92,135,149,100))
            elif name == "shell" and y>=2:
                removed.add(e["uuid"])
        if name != "shell":
            continue
        if cab and sign*(z+Z)>314 and x==-12.5 and X==12.5 and (y,Y)==(8,16):
            removed.add(e["uuid"])
        if cab and sign*(z+Z)>314 and x==-12.5 and X==12.5 and (y,Y)==(0,8):
            removed.add(e["uuid"])
        if cab and sign*(z+Z)>288 and y<0 and Y<=0 and abs(x)>3 and abs(X)>3 and z*sign>150:
            tile(e,frame)
        if cab and sign*(z+Z)>288 and e.get("rotation") and z==Z and (y,Y)==(31,36) and X-x==4:
            tile(e,cream if retro else red)
        key = (tuple(e["from"]),tuple(e["to"]),tuple(e.get("rotation",[])),tuple(e["origin"]))
        if key in seen:
            removed.add(e["uuid"])
        seen.add(key)
        if min(abs(x),abs(X))>=20 and (y,Y)==(10,16) and max(abs(z),abs(Z))>=153:
            e["to"][1] = 14
            tile(e,cream if retro else red)
        if min(abs(x),abs(X))>=20 and (y,Y)==(16,32) and max(abs(z),abs(Z))>=153:
            e["from"][1] = 14
            tile(e,cream if retro else red)
        if cab and sign*(z+Z)>288 and y>=31 and e.get("rotation") and z==Z:
            # The original tangent sheets meet edge to edge and leave light leaks.
            if X-x < 1.1:
                e["from"][0] -= .5
                e["to"][0] += .5
                tile(e,cream if retro or (y==36 and abs(x)>21) else red)
        if cab and sign*(z+Z)>288 and y in (0,8,16,30) and e.get("rotation") and z==Z and X-x<1.1:
            e["from"][0] -= .5
            e["to"][0] += .5
            tile(e,frame if y in (16,30) else (red if (y==0)==retro else cream))
        if cab and sign*(z+Z)>288 and (y,Y)==(31,40) and x==-12.5:
            tile(e,cream if retro else red)
        if cab and sign*(z+Z)>288 and (y,Y)==(32,40) and x==-6:
            tile(e,cream)
        if cab and sign*(z+Z)>288 and (y,Y)==(31,34) and min(abs(x),abs(X))>=21:
            tile(e,cream if retro else red)
        if cab and sign*(z+Z)>288 and (y,Y)==(36,40) and X-x==4 and e.get("rotation"):
            tile(e,cream)
        if cab and sign*(z+Z)>288 and y==36 and e.get("rotation") and z==Z and X-x==2:
            tile(e,cream if retro else red)
    elements[:] = [e for e in elements if e["uuid"] not in removed]
    for group in groups.values():
        group["children"] = [uid for uid in group["children"] if uid not in removed]

    if cab:
        # Rebuild the crew door with one shared post at the end of the windscreen.
        assert len(side_windows)==2
        for side in (-1,1):
            def side_box(label, y1, z1, y2, z2, color, outer=22):
                a,b = sorted((side*(outer-1),side*outer))
                box(f"crew-{side}-{label}",a,y1,z1,b,y2,z2,color,sign)
            # Keep the door width, leaving only a short curved return at the nose.
            door_start,door_end = 132,145
            side_box("wall-low",0,120,8,door_start,red if retro else cream)
            side_box("wall-upper",8,120,32,door_start,cream if retro else red)
            side_box("stripe",32,120,34,door_start,cream if retro else red)
            side_box("door-low",0,door_start,16,door_end,red if retro else cream)
            side_box("door-head",31,door_start,34,door_end,cream)
            left, right = 134,143
            side_box("rear-post",16,door_start,31,left,cream)
            side_box("front-post",16,right,31,door_end,cream)
            side_box("forward-low",0,door_end,8,152,red if retro else cream)
            side_box("forward-band",8,door_end,32,152,cream if retro else red)
            side_box("forward-shoulder",32,door_end,34,152,cream)
            side_box("door-front-frame",1,door_end-1,33,door_end,frame,22.55)
            side_box("shared-frame",16,152,31,153,frame,22.55)
            side_box("corner-base",0,152,8,153,red if retro else cream)
            side_box("corner-band",8,152,16,153,cream if retro else red)
            side_box("corner-brow",31,152,36,153,cream if retro else red)
            side_box("corner-shoulder",36,152,40,153,cream)
            side_box("door-shoulder",34,144.5,38,152,cream)
            side_box("roof-shoulder",38,144.5,39,152,roof)
            side_box("door-trim",33,132,34,145,cream,22.2)
            side_box("rear-frame",1,door_start,33,133,frame,22.55)
            side_box("header",32,133,33,door_end,frame,22.55)
            side_box("base",1,133,2,door_end,frame,22.55)
            side_box("sill",15,left,16,right,frame,22.55)
            side_box("window-header",31,left,32,right,frame,22.55)
            side_box("window-rear",16,left,31,left+1,frame,22.55)
            side_box("window-front",16,right-1,31,right,frame,22.55)
            side_box("handle",14,133,15,136,"#858887",23.4)
            pane = next(e for e in side_windows if e["from"][0]*side>0)
            pane["from"][0],pane["to"][0] = sorted((side*21,side*22))
            pane["from"][1],pane["to"][1] = 16,31
            pane["from"][2],pane["to"][2] = sorted((sign*(left+1),sign*(right-1)))
            tile(pane,(85,132,146,108))
            elements.append(pane)
            groups["glass"]["children"].append(pane["uuid"])
        # Cover the space between the straight roof and the curved cab brow.
        for i,(width,z1,z2) in enumerate(((44,144,153),(43,153,154),(41,154,155),
                                          (38,155,156),(34,156,157),(25,157,158))):
            box(f"roof-lip-{i}",-width/2,39,z1,width/2,40,z2,roof,sign)
        # Match the 5800 crown profile without extending the straight roof into the glass.
        for i,(half,low,high,edge) in enumerate(((19,40,41,156),(17,41,42,156),
                                                  (14,42,43,155),(11,43,44,154))):
            box(f"roof-crown-{i}",-half,low,153,half,high,edge,roof,sign)
        for side in (-1,1):
            a,b = sorted((side*5,side*12.5))
            box(f"front-low-{side}",a,0,157,b,8,158,red if retro else cream,sign)
            box(f"front-waist-{side}",a,8,157,b,16,158,red if not retro else cream,sign)
        box("sign-back",-6,35,158.5,6,39,159,frame,sign)
        if linked:
            box("link-cover",-6,34,159,6,40,160,cream,sign)
            box("link-floor",-5,-1,155,5,0,160,frame,sign)
            # Stow the two leaves in the driving compartment, clear of the passage.
            # A coupled end has a fixed open pose and does not follow passenger doors.
            for label, pivot, end, side, sill, top in (
                    ("front",158,148,sign,11,28), ("partition",124,134,-sign,10,27)):
                start, stop = sorted((pivot,end))
                a,b = sorted((side*5,side*6))
                def leaf(part, y1,z1,y2,z2,color,group="inside"):
                    box(f"open-{label}-{part}",a,y1,z1,b,y2,z2,color,sign,group)
                leaf("base",2,start,sill,stop,cream if not retro or label=="partition" else red)
                leaf("head",top,start,30,stop,cream)
                leaf("hinge",sill,start,top,start+1,frame)
                leaf("edge",sill,stop-1,top,stop,frame)
                leaf("glass",sill,start+1,top,stop-1,(85,132,146,108),"glass")
                leaf("top-seal",top,start+1,top+1,stop-1,frame)
                leaf("lower-seal",sill-1,start+1,sill,stop-1,frame)
                leaf("handle",7,start+1,9,start+2,"#575d5f")
            for side in (-1,1):
                a,b = sorted((side*5,side*6))
                box(f"partition-jamb-{side}",a,0,123,b,30,124,frame,sign,"inside")
            box("partition-head",-5,30,123,5,31,124,frame,sign,"inside")
        else:
            assert glass is not None
            box("door-base",-5,2,158,5,11,159,red if retro else cream,sign)
            box("door-header",-5,28,158,5,32,159,cream,sign)
            box("door-sill",-5,1,158,5,2,159,frame,sign)
            box("door-top-seal",-5,31,159,5,32,160,frame,sign)
            box("door-bottom-seal",-5,2,159,5,3,160,frame,sign)
            box("glass-top",-4,28,159,4,29,160,frame,sign)
            box("glass-bottom",-4,10,159,4,11,160,frame,sign)
            for side in (-1,1):
                a,b = sorted((side*4,side*5))
                box(f"door-stile-{side}",a,11,158,b,28,159,cream,sign)
                box(f"glass-seal-{side}",a,11,159,b,28,160,frame,sign)
                a,b = sorted((side*5,side*6))
                box(f"door-jamb-{side}",a,2,158,b,32,160,frame,sign)
                box(f"door-rail-{side}",a,4,160,b,29,161,"#a9aba8",sign)
            box("door-handle",-4,7,159,-3,10,160,"#64696a",sign)
            box("door-step",-4,5,159,4,6,160,"#93938e",sign)
            box("door-kick",-4,3,159,4,5,160,"#353639",sign)
            box("sign-lip",-6,34,159,6,35,160,frame,sign)
    for direction in (-1,1):
        if cab and direction==sign and not linked:
            continue
        if not cab or direction != sign:
            for side in (-1,1):
                prefix = f"joint-{direction}-{side}-"
                def panel(label, a,b,y1,z1,y2,z2,color,group="shell"):
                    left,right = sorted((side*a,side*b))
                    box(prefix+label,left,y1,z1,right,y2,z2,color,direction,group)
                panel("end",10,19,16,155,30,157,cream if retro else red)
                for a,b,stop,top,color,group in (
                    (21,22,154,32,cream if retro else red,"shell"),
                    (18,19,155,37,"#e6e3dc","inside")):
                    bottom = 10 if group=="shell" else 0
                    panel(group+"sill",a,b,bottom,120,14,stop,color,group)
                    if cab and side == -1:
                        panel(group+"toilet",a,b,14,120,30,stop,color,group)
                        panel(group+"top",a,b,30,120,top,stop,color,group)
                        continue
                    panel(group+"left",a,b,14,120,30,133,color,group)
                    panel(group+"right",a,b,14,151,30,stop,color,group)
                    panel(group+"top",a,b,30,120,top,stop,color,group)
                if not cab or side == 1:
                    panel("pane",21,22,14,133,30,151,"#7795a350","glass")
                if not cab:
                    for seat, color in seats:
                        part = deepcopy(seat)
                        a,y,z = seat["from"]
                        b,Y,Z = seat["to"]
                        left,right = sorted((a*side,b*side))
                        start_z,end_z = sorted((z*direction,Z*direction))
                        part["from"] = [left,y,start_z]
                        part["to"] = [right,Y,end_z]
                        part["uuid"] = str(uuid5(NAMESPACE_URL,stem+prefix+seat["uuid"]))
                        if Y>y and Z>z:
                            tile(part,color)
                        else:
                            sample = deepcopy(part)
                            sample["to"] = [left+1,y+1,start_z+1]
                            tile(sample,color)
                            part["faces"] = sample["faces"]
                            part["uv_offset"] = sample["uv_offset"]
                            part["box_uv"] = False
                        elements.append(part)
                        groups["inside"]["children"].append(part["uuid"])
        # Gangway passage: leave the middle open, extend the bellows to the coupling plane.
        start = 159 if cab and direction==sign else 157
        for side in (-1,1):
            x1,x2 = sorted((side*5,side*7))
            box(f"bellows-{direction}-{side}",x1,0,start,x2,32,160,frame,direction)
        box(f"bellows-top-{direction}",-7,32,start,7,34,160,frame,direction)
        box(f"bridge-{direction}",-5,-1,start,5,0,160,frame,direction)
    ids = {e["uuid"] for e in elements}
    assert len(ids) == len(elements)
    assert ids == {uid for group in groups.values() for uid in group["children"]}
    return model, texture


def main():
    import sys
    source = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT
    for file in sorted((source/"models").glob("5200_*.bbmodel")):
        if file.name.startswith("._"):
            continue
        model = json.loads(file.read_bytes())
        png = ROOT/"textures"/(file.stem+".png")
        texture = Image.open(source/"textures"/png.name).convert("RGBA")
        if any(e["uv_offset"][1]>=832 for e in model["elements"]):
            continue
        seats = []
        if file.stem.endswith(("motor","trailer")):
            donor = file.with_name(file.stem.rsplit("_",1)[0]+"_cab_a.bbmodel")
            palette = Image.open(source/"textures"/(donor.stem+".png")).convert("RGBA")
            for part in json.loads(donor.read_bytes())["elements"]:
                x,y,z = part["from"]
                X,Y,Z = part["to"]
                if part["name"]=="inside" and x>=3.8 and X<=19 and Y<=23 and 122<=z and Z<=150 and Z-z<=9:
                    uv = part["faces"]["up" if Y==y else "north"]["uv"]
                    color = palette.getpixel(((uv[0]+uv[2])//2,(uv[1]+uv[3])//2))
                    assert color[3]
                    seats.append((part,color))
            assert sum(part["from"][1]==5 and part["to"][1]==7 for part, color in seats)==2
        repair(model,texture,file.stem,seats)
        texture.save(png)
        model["textures"][0]["source"] = "data:image/png;base64,"+base64.b64encode(png.read_bytes()).decode()
        (ROOT/"models"/file.name).write_text(json.dumps(model,ensure_ascii=False,separators=(",",":")))
        print(file.stem)


if __name__ == "__main__":
    main()
