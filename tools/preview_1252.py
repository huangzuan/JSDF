from pathlib import Path
import numpy as np,json,math
from PIL import Image
root=Path(__file__).resolve().parents[1]; assets=root/'train-pack/assets/kintetsu1252'
tex=np.array(Image.open(assets/'textures/body.png'))
def render(angle,elevation,scale,center,out,car_name="cab_a",folder=assets,texture=tex,bogies=assets,screens=None,cutaway=False):
    W,H=1800,960
    a,b=np.radians([angle,elevation]);c,s=np.cos(a),np.sin(a)
    proj=np.array([[c,0,s],[s*np.sin(b),-np.cos(b),-c*np.sin(b)],[s*np.cos(b),np.sin(b),-c*np.cos(b)]])
    pixels=np.zeros((H,W,3),dtype=np.uint8)
    pixels[:]=np.linspace([213,225,234],[247,245,240],H)[:,None,:]
    buf=np.full((H,W),-np.inf)
    if car_name=='coupled':
        cars = [('link_b',-160),('link_a',160)]
    elif car_name=='middle_joint':
        cars = [('trailer',-160),('trailer',160)]
    else:
        cars = [(car_name,0)]
    models = [(model,origin+dz) for name,origin in cars
              for model,dz in [(name,0),('bogie',-110.4),('bogie',110.4)]]
    for transparent in ((False, True, None) if screens else (False, True)):
      for car,off in models:
        source=bogies if car=='bogie' else folder
        for e in json.loads((source/'models'/(car+'.bbmodel')).read_text())['elements']:
            if cutaway:
                x,y,z=e['from']
                X,Y,Z=e['to']
                if car=='bogie' or (e['name']=='shell' and Y>0) or (x>=9 and X>=10):
                    continue
                if e['name'].startswith(('door_', 'glass', 'headlamp', 'front_dest', 'side_dest')):
                    continue
            is_screen = car != 'bogie' and e['name'] in (screens or {})
            if e.get('visibility') is False and not is_screen:continue
            if transparent is None:
                if not is_screen:continue
            elif is_screen or e['name'].endswith('glass') != transparent:continue
            if e['name'].startswith(('doorway','door_sill_','floor_area','taillamp')):continue
            x,y,z=e['from'];X,Y,Z=e['to']
            for face,pts,shade in [('north',[(X,Y,z),(x,Y,z),(X,y,z)],.98),('east',[(X,Y,Z),(X,Y,z),(X,y,Z)],.83),('up',[(x,Y,z),(X,Y,z),(x,Y,Z)],1.05)]:
                if face not in e['faces']:continue
                if transparent is None and (face != 'north' or (e['name']=='side_dest' and e['origin'][0]<0)):continue
                pts=np.array(pts,float)
                if 'rotation' in e:
                    o=np.array(e['origin'])
                    for axis,angle_deg in enumerate(e['rotation']):
                        if angle_deg:
                            r=math.radians(angle_deg)
                            k,l=math.cos(r),math.sin(r)
                            matrix=np.roll(np.array([[1,0,0],[0,k,l],[0,-l,k]]),axis,axis=0)
                            matrix=np.roll(matrix,axis,axis=1)
                            pts=(pts-o)@matrix+o
                    normal=np.cross(pts[1]-pts[0],pts[2]-pts[0])
                    shade=.91+.14*abs(normal[1])/max(np.linalg.norm(normal),1e-8)
                P=(pts+[0,0,off]-center)@proj.T
                P[:,:2]=P[:,:2]*scale+[W/2,H/2]
                A,B,C=P;D=B+C-A
                L,T=np.maximum(np.floor(np.min([A,B,C,D],axis=0)[:2]).astype(int),0)
                R,F=np.minimum(np.ceil(np.max([A,B,C,D],axis=0)[:2]).astype(int)+1,[W,H])
                if R<=L or F<=T:continue
                basis=np.stack([B[:2]-A[:2],C[:2]-A[:2]],1)
                if abs(np.linalg.det(basis))<1e-8:continue
                yy,xx=np.ogrid[T:F,L:R];M=np.linalg.inv(basis)
                u=M[0,0]*(xx-A[0])+M[0,1]*(yy-A[1]);v=M[1,0]*(xx-A[0])+M[1,1]*(yy-A[1])
                d=A[2]+u*(B[2]-A[2])+v*(C[2]-A[2]);reg=buf[T:F,L:R]
                sel=(u>=0)&(v>=0)&(u<1)&(v<1)&((d>reg) if transparent is not None else True)
                j,i=np.where(sel)
                if not len(j):continue
                p,q,r,t=e['faces'][face]['uv']
                U=u[sel] if face=='up' else 1-u[sel]
                screen=(screens or {}).get(e['name']) if face=='north' and car!='bogie' else None
                if screen is None:
                    px=texture[((q+(t-q)*v[sel])).astype(int),((p+(r-p)*U)).astype(int)]
                else:
                    h,w=screen.shape[:2]
                    px=screen[np.minimum((v[sel]*h).astype(int),h-1),np.minimum((U*w).astype(int),w-1)]
                    shade=1
                keep=px[:,3]>0
                alpha=px[keep,3:4]/255.0
                dest=(T+j[keep],L+i[keep])
                pixels[dest]=np.clip(px[keep,:3]*shade*alpha+pixels[dest]*(1-alpha),0,255)
                reg[j[keep],i[keep]]=d[sel][keep]
    Image.fromarray(pixels).resize((1050,560),Image.Resampling.LANCZOS).save(root/'docs'/out)
if __name__=='__main__':
    render(54,12,5.75,[0,23,0],'VE52.png','cab_a_ve52')
    render(54,12,5.75,[0,23,0],'VE58.png','cab_a_ve58')
    render(54,12,5.75,[0,23,0],'VE77.png','cab_a_ve77')
    render(54,12,5.75,[0,23,0],'VE63.png','cab_a_ve63')
