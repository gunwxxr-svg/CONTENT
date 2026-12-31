"""python scripts/scene.py out.mp4  -- demo scene; edit SHOTS to direct a new reel."""
import sys,math,subprocess,random
from PIL import Image,ImageDraw,ImageFont
from puppet import Puppet
FPS=15; BG=(217,246,253,255)
F=ImageFont.truetype('DejaVuSans-Bold.ttf',30)
A,B=Puppet('karan'),Puppet('diljit'); C=Puppet('dhanda')
def label(d,y,t):
    b=d.textbbox((360,y),t,font=F,anchor='mm'); d.rounded_rectangle((b[0]-12,b[1]-9,b[2]+12,b[3]+9),9,fill=(80,80,80,200)); d.text((360,y),t,font=F,anchor='mm',fill='white')
def place(c,p,img,x,foot,h):
    k=h/p.h; im=img.resize((int(img.width*k),int(img.height*k)),Image.LANCZOS)
    c.alpha_composite(im,(int(x-im.width/2),int(foot-(p.pad+p.h)*k)))
def act(p,t,talk=False,**kw):
    return p.pose(breath=4*math.sin(t*3),blink=t%2.7<.14,talk=(.3,1,.6,0)[int(t*10)%4] if talk else 0,**kw)
# (start,end,kind,line)
SHOTS=[(0,3,'wide','Paaji, ek gana sunaun?'),(3,5,'closeA','Bilkul naya hai...'),(5,7,'closeB','...'),(7,9,'shake','BOOOOOM!!'),(9,12,'twist','Volume maine badhaya!')]
def frame(t):
    s,e,kind,line=next(x for x in SHOTS if x[0]<=t<x[1]); u=t-s
    c=Image.new('RGBA',(720,1280),BG); w=math.sin(t*6)
    if kind=='wide':
        k=min(1,t/.5); place(c,A,act(A,t,True,hr=(.06*w,-.05),tilt=3*w),-150+340*k,930,470); place(c,B,act(B,t),870-340*k,930,430)
    elif kind=='closeA': place(c,A,act(A,t,True,hl=(-.05,-.08*abs(w)),tilt=4*w,nod=3*w),360,1420,1050+60*u)
    elif kind=='closeB': place(c,B,act(B,t,tilt=-7*min(1,u/.6)),360,1180,850)
    elif kind=='shake':
        place(c,A,A.pose(hl=(-.1,-.16),hr=(.1,-.16),tilt=8*math.sin(t*25),talk=1),190,930,470)
        place(c,B,B.pose(hl=(-.08,-.14),hr=(.08,-.14),tilt=-8*math.sin(t*25),talk=1),530,930,430)
    else:
        k=min(1,u/.25); place(c,A,act(A,t,tilt=-5),170,930,470); place(c,B,act(B,t,tilt=5),550,930,430)
        place(c,C,act(C,t,u>.4,nod=4*w),360,1700-620*k,440)
    if kind=='shake':
        j=22*(1-u/2); c2=Image.new('RGBA',c.size,BG); c2.paste(c,(int(random.uniform(-j,j)),int(random.uniform(-j,j)))); c=c2
    d=ImageDraw.Draw(c); label(d,190,'POV- naya gana sunaya'); label(d,330,line)
    return c.convert('RGB')
random.seed(1)
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r',str(FPS),'-i','-','-c:v','libx264','-pix_fmt','yuv420p','-r','30',sys.argv[1]],stdin=subprocess.PIPE)
for n in range(int(SHOTS[-1][1]*FPS)): p.stdin.write(frame(n/FPS).tobytes())
p.stdin.close(); sys.exit(p.wait())
