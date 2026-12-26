def customize(m,lcd,code,num):
    es=m['elements']
    shell=next(g for g in m['outliner'] if g['name']=='shell')['children']
    def remove(e):
        shell.remove(e['uuid'])
        es.remove(e)
    if code=='ve37':
        for e in lcd['elements']:
            if tuple(e['uv_offset']) in {(300,285),(309,285),(438,369),(728,363)}:
                assert e['name']=='shell'
                es.append(e)
                shell.append(e['uuid'])
        # Lower the central skirt lip below the second electrical connector.
        for e in es:
            if e['uv_offset']==[482,369] and e['from'][1]==-13:
                e['to'][1]=-12
    if code=='ve38' and num=='1238':
        # One articulated elbow per collector, opposing orientations.
        for e in list(es):
            x,y,z=e['from']
            if y not in (49,50,57,58) or abs(z)<95:continue
            uv=tuple(e['uv_offset'])
            if uv not in {(717,110),(726,110),(733,110)}:continue
            sign=1 if z>0 else -1
            center=110*sign
            if x>0 or (y!=50 and (z-center)*sign<0):
                remove(e)
                continue
            shift=-x-0.5*(e['to'][0]-x)
            for k in ('from','to','origin'):e[k][0]+=shift
            if y==50:
                e['from'][1]-=1
            if y in (49,57):
                e['rotation'][0]=sign*(51.34 if y==49 else -51.34)
                e['from'][1]-=.45
                e['to'][1]+=.45
        assert sum(e['from'][1]==58 for e in es)==2

def paint_housing(m,im,code):
    # Only the projecting cover and its sloping outer rim. Keep black bezel.
    warm=code in ('ve33','ve34')
    for e in m['elements']:
        if e['name']!='inside' or tuple(e['uv_offset']) not in {(652,312),(704,285)}:continue
        for face in e['faces'].values():
            a,b,c,d=map(int,face['uv'])
            for j in range(min(b,d),max(b,d)):
                for i in range(min(a,c),max(a,c)):
                    grain=(0,3,-3,1,0)[(j+i//13)%5] if warm else 0
                    rgb=(211,183,149) if warm else (244,244,240)
                    im.putpixel((i,j),tuple(t+grain for t in rgb)+(255,))
