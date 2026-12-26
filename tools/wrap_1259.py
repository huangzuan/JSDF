"""Original marine patterns for the two Tobashima Memory model liveries."""
from math import sin, pi
from PIL import Image
from PIL import ImageDraw, ImageFont
import uuid


def mix(a, b, t):
    t = max(0, min(1, t))
    return tuple(round(x + (y-x)*t) for x,y in zip(a,b))


def exterior(code, motor, height, position):
    if code == "vc67":
        row = int(height / 5)
        col = int((position + 192) / 6)
        band = 16 + 5 * sin(position * pi / 65)
        light = (202, 227, 231) if motor else (190, 224, 225)
        dark = (25, 96, 150) if motor else (23, 130, 155)
        base = mix(dark, light, (height-band+4)/14)
        if height < 30:
            palette = [(30, 120, 168), (57, 153, 187), (106, 192, 205), (224, 237, 220), (237, 193, 99)]
            if (row*13+col*7) % 11 in (0, 2, 5):
                base = palette[(row*3+col*2) % len(palette)]
            return mix(base, (232, 243, 232), .32) if height % 5 < .65 or position % 6 < .6 else base
        return base
    blue, horizon, shore = ((110, 179, 203), (228, 234, 225), (230, 167, 151)) if motor else (
        (115, 171, 197), (224, 230, 226), (180, 172, 218))
    return mix(shore, horizon, height/19) if height < 19 else mix(horizon, blue, (height-19)/24)


def paint_wrap(model, texture, code, motor):
    original = texture.copy()
    paints = {(243,238,227), (147,32,54)}
    for e in model["elements"]:
        group = e["name"]
        x,y,z = e["from"]
        X,Y,Z = e["to"]
        spread = max(abs(x),abs(X))
        outer = (group == "shell" or group.startswith("door_")) and Y > 0 and y < 43 and (
            spread >= 20 or max(abs(z),abs(Z)) >= 148)
        seat = group == "inside" and spread >= 16 and y in (5,7) and Y in (7,14,16) and Z-z >= 4
        strap = group == "inside" and 8 <= spread <= 9 and 26 <= y < 30 and Z-z <= 3
        wall = group == "inside" and spread in (19,20) and Z-z >= 12 and y in (0,30,32)
        transom = group == "inside" and max(abs(z),abs(Z)) > 133 and Y > 10 and y < 37 and X-x >= 3
        if not any((outer,seat,strap,wall,transom)):
            continue
        for face,data in e["faces"].items():
            if outer and ((face=="west" and x>19) or (face=="east" and X<-19)):
                continue
            a,b,c,d = map(int,data["uv"])
            if a==c or b==d:
                continue
            for j in range(min(b,d),max(b,d)):
                h = Y-(Y-y)*(j+.5-b)/(d-b) if face not in ("up","down") else (Y if face=="up" else y)
                for i in range(min(a,c),max(a,c)):
                    orig = original.getpixel((i,j))
                    if orig[3] != 255:
                        continue
                    u = (i+.5-a)/(c-a)
                    pos = z + u*(Z-z) if face in ("east","west") else x + u*(X-x)
                    if outer:
                        if orig[:3] not in paints:
                            continue
                        color = exterior(code,motor,h,pos)
                    elif seat:
                        if code == "vc67":
                            color = ((33,112,148),(58,154,177),(234,184,73),(219,234,219))[(int(pos/2)+int(h/2))%4]
                        else:
                            color = (75,151,171)
                            px,py = (i-a)%10,(j-b)%6
                            if (px in (4,5,6,7) and py in (2,3)) or (px==3 and py in (1,4)):
                                color = (196,227,222)
                    elif strap:
                        color = (62,151,190) if code == "vc67" else (230,245,241)
                    else:
                        if min(orig[:3]) < 145:
                            continue
                        if code == "vc67":
                            color = (180,216,218)
                            if (i%6==0 or j%5==0):
                                color = (231,238,225)
                            elif (i//6 + 2*(j//5))%5==0:
                                color = (66,151,180)
                        else:
                            color = mix((225,204,220),(183,225,220), (h+4)/39)
                            if (i+2*j)%19==2:
                                color = (143,191,185)
                    texture.putpixel((i,j),color+(255,))

    # Repaint the number plates in matching colors with the independent fleet numbers intact.
    pen=ImageDraw.Draw(texture)
    for e in model["elements"]:
        x,y,z=e["from"]
        if e["name"]!="shell" or y!=32.4:
            continue
        for face in ("north","south"):
            if face not in e["faces"]:
                continue
            a,b,c,d=map(int,e["faces"][face]["uv"])
            if c<=a or d<=b:
                continue
            pen.rectangle((a,b,c-1,d-1),fill="#dcece8")
            number = ("12" if motor else "13")+code[-2:]
            pen.text(((a+c)//2,(b+d)//2),number,anchor="mm",font=ImageFont.load_default(size=max(4,(d-b)*.9)),fill="#18405a")

    # Add small signs and original marine artwork on their own UV regions.
    def panel(group, key, low, high, uv_by_face):
        identifier = str(uuid.uuid5(uuid.NAMESPACE_URL, key))
        model["elements"].append({
            "name": group, "type": "cube", "uuid": identifier, "origin": [0, 0, 0],
            "uv_offset": [0, 0], "box_uv": False, "autouv": 0,
            "from": low, "to": high,
            "faces": {face: {"uv": uv, "texture": 0} for face, uv in uv_by_face.items()},
        })
        next(entry for entry in model["outliner"] if entry["name"] == group)["children"].append(identifier)

    badge = Image.new("RGBA", (106, 21), "#e2efe9" if code=="vc67" else "#eaf0ed")
    mark = ImageDraw.Draw(badge)
    mark.text((53,7),"TOBA-SHIMA",anchor="mm",font=ImageFont.load_default(size=11),fill="#174d68")
    mark.text((53,15),"memory",anchor="mm",font=ImageFont.load_default(size=8),fill="#306b7c")
    texture.paste(badge,(500,852))
    for side in (-1,1):
        x = 22.04 * side
        panel("shell",f"{code}/{side}/badge",[x,3,49],[x,10,77],
              {"east" if side>0 else "west":[500,852,606,873]})

    art = Image.new("RGBA",(124,32),"#d8eeeb" if code=="vc68" else "#92cad7")
    brush = ImageDraw.Draw(art)
    for row in (6,14,22,30):
        brush.line([(x,row+2*sin(x/8+row)) for x in range(124)],
                   fill="#62acbc" if code=="vc67" else "#a1cbd1",width=2)
    for idx,(x,y) in enumerate(((17,9),(41,20),(62,12),(86,22),(108,9))):
        color = ("#f0cc80","#3a889f","#f5e6c4")[idx%3]
        brush.ellipse((x,y,x+8,y+4),fill=color)
        brush.polygon(((x,y+2),(x-4,y),(x-4,y+4)),fill=color)
    texture.paste(art,(500,883))
    for i,z in enumerate((-104,-40,24,88)):
        panel("inside",f"{code}/ceiling/{i}",[-12,36.8,z],[12,36.8,z+48],{"down":[500,883,624,915]})
