"""Exterior of Kuwa 25 after the 2024 measuring-equipment renewal."""
from math import atan2, cos, degrees, hypot, pi, sin

from PIL import ImageDraw

from generate_5800_sets import mark


def build_kuwa25(texture, uv, box):
    draw = ImageDraw.Draw(texture)
    yellow, white = "#f4ae35", "#ebedeb"
    rubber, glass = "#252b2c", "#314851"
    for i, color in enumerate((yellow, white, "#717981", "#373b3f", "#b6bbc0", "#f6df21")):
        x = 128 + 8*i
        draw.rectangle((x, 0, x+7, 7), fill=color)
        uv[color] = [x+1, 1, x+7, 7]

    # Faces occupy separate atlas rectangles so that words read in the
    # original direction on both sides. Coordinates below run from cab to rear.
    for side, y in enumerate((180, 320)):
        w, h = 1000, 125
        def coordinate(z):
            return z if side == 0 else w-1-z

        def rect(a, b, c, d, fill):
            x, xx = sorted((coordinate(a), coordinate(c)))
            draw.rectangle((x, y+b, xx, y+d), fill=fill)

        def lettering(a, b, width, height, text, color):
            mark(texture, (min(coordinate(a), coordinate(a+width)), y+b, width, height), text, color)

        rect(0, 0, 999, 124, yellow)
        rect(0, 74, 999, 124, white)
        for z in (37, 408):
            width = 19 if z == 37 else 60
            rect(z, 14, z+width, 119, "#837e70")
            rect(z+2, 15, z+width-2, 73, yellow)
            rect(z+2, 74, z+width-2, 117, white)
            for offset in ([4] if width == 19 else [5, 33]):
                rect(z+offset, 23, z+offset+(10 if width == 19 else 20), 64, rubber)
                rect(z+offset+2, 25, z+offset+(8 if width == 19 else 18), 62, glass)
            if width == 60:
                rect(z+29, 16, z+30, 118, "#817e76")
        for a, width in ((508, 73), (645, 49), (746, 67)):
            rect(a, 20, a+width, 69, "#d8cdad")
            rect(a+2, 21, a+width-2, 68, rubber)
            rect(a+5, 23, a+width-5, 65, glass)
        for i, z in enumerate((601, 701, 820, 847, 874, 901, 928, 955)):
            for j in range(3):
                if (i+j)%3 != 1:
                    rect(z, 26+j*26, z+10, 43+j*26, white if j < 2 else yellow)
        lettering(135, 46, 140, 24, "はかるくん", "white")
        lettering(287, 60, 100, 11, "KINTETSU E-LINER", "#323551")
        for z,b in ((121,44),(111,30)):
            rect(z,b,z+8,b+13,"#f6df21")
        uv[f"side{side}"] = [0,y,w,y+h]

    # The cab has one broad black-framed windshield, twin high headlights
    # and a measurement lens on the white panel below the glass.
    y = 480
    draw.rectangle((0,y,255,y+239), fill=yellow)
    draw.rectangle((0,y+145,255,y+239), fill=white)
    draw.rounded_rectangle((10,y+40,245,y+135), radius=8, fill=rubber)
    draw.rounded_rectangle((14,y+44,241,y+131), radius=5, fill=glass)
    for row in range(46,130):
        t = (row-46)/83
        tint = tuple(round(a*(1-t)+b*t) for a,b in zip((85,108,118),(42,60,66)))
        draw.line((16,y+row,239,y+row),fill=tint)
    for x in (89,166):
        draw.rectangle((x,y+43,x+3,y+132), fill=rubber)
    draw.rectangle((20,y+46,47,y+55),fill=white)
    mark(texture,(22,y+47,23,7),"回送",rubber)
    draw.line((211,y+135,237,y+117), fill="#222625", width=3)
    mark(texture,(219,y+29,13,8),"25",rubber)
    mark(texture,(88,y+211,89,16),"はかるくん",rubber)
    for x,b in ((81,212),(90,202)):
        draw.rectangle((x,y+b,x+7,y+b+7), fill="#f6df21")
    uv["cab"] = [0,y,256,y+240]

    def body(name, half, bottom, top, start, end, paint):
        return box(name, [-half,bottom,start], [half,top,end],paint)
    # Build only the skin around each aperture. Recessed jambs, gaskets
    # and leaves all fit inside the exterior envelope.
    cutouts = [(37,56,14,119,True),(408,468,14,119,True),
               (508,581,20,69,False),(645,694,20,69,False),(746,813,20,69,False)]
    cab_radius = 2.8
    side_start = cab_radius * 1000 / 311
    for sign, face, atlas_y in ((1,"east",180),(-1,"west",320)):
        def sheet(label,a,c,b,d,surface,inner,paint,art=False):
            xs = sorted((sign*inner, sign*surface))
            part = box(f"{face}/{label}/{a}/{b}",[xs[0],40-d*38/125,-155+a*.311],
                       [xs[1],40-b*38/125,-155+c*.311],paint)
            if art:
                u1,u2 = (a,c) if sign==1 else (1000-c,1000-a)
                part["faces"][face]["uv"] = [u1,atlas_y+b,u2,atlas_y+d]
        def skin(a,c,b,d):
            if c>a and d>b:
                sheet("skin",a,c,b,d,21,19.55,yellow,True)
        cursor = side_start
        for a,c,b,d,door in cutouts:
            skin(cursor,a,0,125)
            skin(a,c,0,b)
            skin(a,c,d,125)
            # A dark seat at the bottom of the opening forms a continuous reveal.
            sheet("reveal",a,c,b,d,19.65,19.3,"seal")
            if door:
                for l,r in ([(a+1,c-1)] if a==37 else [(a+1,(a+c)/2-.45),((a+c)/2+.45,c-1)]):
                    sheet("door leaf",l,r,b+1,d-1,20.15,19.7,white,True)
                    sheet("recessed pull",l+1.8,l+3,69,77,20.38,20.15,"gear")
                sheet("threshold",a,c,d-1,d,20.92,19.65,"#b6bbc0")
            else:
                sheet("window",a+1,c-1,b+1,d-1,19.83,19.65,"glass",True)
                for l,r,t,v in ((a,a+1,b,d),(c-1,c,b,d),(a+1,c-1,b,b+1),(a+1,c-1,d-1,d)):
                    sheet("gasket",l,r,t,v,20.65,19.65,"seal")
            cursor = c
        skin(cursor,1000,0,125)

    body("rear end",20.99,2,40,155.5,156,white)
    nose = body("cab face",21-cab_radius,2,40,-155,-154.55,yellow)
    nose["faces"]["south"]["uv"] = uv["cab"]
    belt = 40-74*38/125
    for sign in (-1,1):
        for i in range(8):
            t1,t2 = i*pi/16,(i+1)*pi/16
            x1,x2 = [sign*(21-cab_radius+cab_radius*sin(t)) for t in (t1,t2)]
            z1,z2 = [155-cab_radius+cab_radius*cos(t) for t in (t1,t2)]
            x,z = (x1+x2)/2,(z1+z2)/2
            half = hypot(x2-x1,z2-z1)/2
            angle = -degrees(atan2((z2-z1)*sign,(x2-x1)*sign))
            for low,high,color in ((2,belt,white),(belt,40,yellow)):
                part=box(f"round corner {sign}/{i}/{low}",[x-half-.012,low,-z],
                         [x+half+.012,high,-z+.45],color)
                part.update(rotation=[0,angle,0],origin=[x,0,z])
    body("floor",19.5,-2,2,-152,156,"gear")
    # Elliptical roof shoulder, also tapering toward the cab at the top.
    for i in range(14):
        t1,t2=i*pi/28,(i+1)*pi/28
        width=16.5+4.5*cos(t1)
        start=-152.2+2*(1-cos(t1))
        body(f"rolled roof {i}",width,40+3.3*sin(t1),40+3.3*sin(t2),start,156,
             yellow if i<8 else "roof")
        body(f"cab roof lip {i}",width-cab_radius,40+3.3*sin(t1),40+3.3*sin(t2),
             start-cab_radius*cos(t1),start+.01,yellow)
    # Circular headlamp bezels made of narrow horizontal chords.
    for x in (-3.1,3.1):
        for r,z,paint,group in ((1.95,-155.65,"gear","shell"),(1.52,-155.85,"white","headlamp")):
            for j in range(9):
                dy=r*((j+.5)*2/9-1)
                hw=(r*r-dy*dy)**.5
                box(f"lamp {x}/{r}/{j}",[x-hw,37.6-r+j*2*r/9,z],
                    [x+hw,37.6-r+(j+1)*2*r/9,z+.75],paint,group)
    box("inspection camera plate",[-1.65,13,-155.6],[1.65,16.2,-155],white)
    box("inspection lens",[-.9,13.7,-156],[.9,15.5,-155.6],"seal")
    for x in (-16,16):
        box(f"tail{x}",[x-1.25,6.7,-155.3],[x+1.25,8.2,-155],"red","taillamp")
    body("skirt center",12,-10,-7,-154,-148,"gear")
    for side in (-1,1):
        for i in range(6):
            xs=sorted((side*(12+i),side*(13+i)))
            box(f"plow wing {side}/{i}",[xs[0],-10+i*.25,-154+i*.4],
                [xs[1],-6.9+i*.18,-148],"gear")
        xs=sorted((side*13,side*14.4))
        box(f"skirt hanger {side}",[xs[0],-8,-150],[xs[1],-.7,-148],"gear")
    for z in (-157,157):
        body(f"drawbar{z}",1.35,-5.5,-3.3,min(z, z*.92),max(z,z*.92),"gear")
        body(f"coupler{z}",2.3,-6,-2,z-3,z+3,"gear")
    body("rear gangway",6,3,34,156,158,"seal")
    body("rear door",4.7,4,32,158,158.3,"gear")
    for z in (-75, -43, -8, 37, 72):
        body(f"electrical cabinet {z}",16,-9,-2,z-10,z+10,"gear")
    for z in (-8,70):
        body(f"roof equipment {z}",14,43.3,47,z-22,z+22,"#b6bbc0")
        for offset in range(-16,18,4):
            body(f"grating {z}/{offset}",10,47,47.15,z+offset,z+offset+1,"gear")
    for half,b,t in ((7,43.3,44.5),(6,44.5,46),(4.8,46,47),(3,47,47.8)):
        body(f"optical dome {b}",half,b,t,113-half,113+half,white)
    body("front instrument rack",12,43.3,47,-144,-137,"#f6df21")
    for x in (-7,0,7):
        box(f"optical head {x}",[x-1.5,44,-145.5],[x+1.5,46.5,-143],"#b6bbc0")
