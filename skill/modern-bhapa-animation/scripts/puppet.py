"""Seamless puppet-warp rig on the ORIGINAL character art. One image is bent, so no joint is ever visible."""
import json,math,os,numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage
ROOT=os.path.join(os.path.dirname(__file__),'..'); RIGS=json.load(open(ROOT+'/assets/rigs.json'))
class Puppet:
    def __init__(s,name):
        im=Image.open(f'{ROOT}/assets/original/{name}.png').convert('RGBA'); w,h=im.size; pad=int(w*.2)
        s.im=Image.new('RGBA',(w+2*pad,h+2*pad)); s.im.paste(im,(pad,pad)); s.w,s.h,s.pad=w,h,pad
        a=np.array(s.im); rows=ndimage.binary_opening(a[:,:,3]>0,structure=np.ones((7,1))); a[~rows&(np.arange(a.shape[0])[:,None]>pad+h*.9),3]=0; s.im=Image.fromarray(a)
        r=RIGS.get(name); s.r=r; P=lambda p:(pad+p[0]*w,pad+p[1]*h)
        if r: s.mouth=P(r['mouth']); s.eyes=[P(e) for e in r['eyes']]; s.neck=pad+r['neck']*h; s.hands=[P(x) for x in r['hands']]
    def face(s,blink,talk):
        a=np.array(s.im)
        if blink and s.eyes:
            mid=np.mean(s.eyes,0).astype(int); patch=a[mid[1]-3:mid[1]+4,mid[0]-3:mid[0]+4,:3].reshape(-1,3); skin=np.median(patch,0)
            white,_=ndimage.label((a[:,:,:3]>222).all(2)&(a[:,:,3]>0))
            for x,y in s.eyes:
                r=int(s.w*.04); near=white[int(y)-r:int(y)+r,int(x)-r:int(x)+r]; ids=near[near>0]
                if not ids.size: continue
                eye=white==np.bincount(ids).argmax(); ys,xs=np.nonzero(eye)
                if xs.max()-xs.min()>s.w*.25: continue
                m=ndimage.binary_dilation(ndimage.binary_fill_holes(ndimage.binary_closing(eye,iterations=6)),iterations=max(3,s.w//55))
                a[m,:3]=skin; o=Image.fromarray(a); d=ImageDraw.Draw(o)
                d.arc((xs.min(),ys.min(),xs.max(),(ys.min()+ys.max())//2+8),20,160,fill=(20,12,10,255),width=max(3,s.w//70)); a=np.array(o)
        o=Image.fromarray(a)
        if talk>.1 and s.r:
            x,y=s.mouth; rx=s.w*.075; ry=s.w*.055*talk; d=ImageDraw.Draw(o)
            d.ellipse((x-rx,y-ry*.6,x+rx,y+ry*1.3),fill=(110,22,30,255),outline=(20,12,10,255),width=max(3,s.w//80))
            d.chord((x-rx*.75,y+ry*.4,x+rx*.75,y+ry*1.25),0,180,fill=(215,95,100,255))
        return o
    def pose(s,hl=(0,0),hr=(0,0),tilt=0,nod=0,breath=0,blink=False,talk=0):
        """hl/hr: hand movement as fraction of width. tilt: head degrees."""
        hl,hr=[tuple(max(-.035,min(.035,v)) for v in h) for h in (hl,hr)]; tilt=max(-9,min(9,tilt))   # more than this bends the art
        src=np.array(s.face(blink,talk)).astype(float)
        if not s.r: return Image.fromarray(src.astype(np.uint8))
        H,W=src.shape[:2]; step=6
        gy,gx=np.mgrid[0:H+step:step,0:W+step:step].astype(float)
        num=np.zeros((2,)+gx.shape); den=np.zeros(gx.shape)
        def pin(x,y,dx,dy,k=1.0):
            nonlocal num,den
            wt=k/(((gx-x)**2+(gy-y)**2)/(s.w*.1)**2+.15)**2; num+=wt*np.array([dx,dy])[:,None,None]; den+=wt
        for (x,y),(dx,dy) in zip(s.hands,(hl,hr)): pin(x+dx*s.w,y+dy*s.w,dx*s.w,dy*s.w)
        cx=s.pad+s.w/2; low=s.pad+s.h
        for x in (.25,.5,.75): pin(s.pad+x*s.w,low,0,0,1.5)
        for y in (.3,.6): pin(cx,s.neck+(low-s.neck)*y,0,-breath*(1-y))
        for x in (.3,.7): pin(s.pad+x*s.w,s.neck+(low-s.neck)*.15,0,-breath)
        dx,dy=num/den
        t=np.clip((s.neck+s.h*.04-gy)/(s.h*.1),0,1); t=t*t*(3-2*t)   # head moves as one solid piece
        a=math.radians(tilt); ox,oy=gx-cx,gy-s.neck-(nod-breath)
        hx=ox-(ox*math.cos(a)+oy*math.sin(a)); hy=(gy-s.neck)-(-ox*math.sin(a)+oy*math.cos(a))
        dx=dx*(1-t)+hx*t; dy=dy*(1-t)+hy*t
        zy,zx=np.mgrid[0:H,0:W]/step
        sx=np.arange(W)[None,:]-ndimage.map_coordinates(dx,[zy,zx],order=1); sy=np.arange(H)[:,None]-ndimage.map_coordinates(dy,[zy,zx],order=1)
        al=src[:,:,3:]/255; pm=np.dstack([src[:,:,:3]*al,src[:,:,3]])
        out=np.dstack([ndimage.map_coordinates(pm[:,:,i],[sy,sx],order=1) for i in range(4)])
        out[:,:,:3]/=np.maximum(out[:,:,3:]/255,1e-3)
        return Image.fromarray(np.clip(out,0,255).astype(np.uint8))
