"""Full-body cut-out rig, drawn in code. Head = traced paths of the official art.
python kit.py sheet out.png WHO | python kit.py demo out.mp4 WHO [action:seconds ...]"""
import json,math,sys,subprocess
from hero import hand,P,E,flat,INK,LW
import karan_head,faces
HEADS=json.load(open(__file__.rsplit('/',1)[0]+'/widths.json' if '/' in __file__ else 'widths.json'))
def C(skin,shirt,pants,shoes,sleeve='long',**k): return dict(skin=skin,shirt=shirt,pants=pants,shoes=shoes,sleeve=sleeve,**k)
CAST=dict(
 karan=C('#eea77c','#211e1c','#bb9a72','#2a211c',deco='karan'),
 arjan=C('#fba669','#242424','#262626','#1b1b1b',deco='jacket',trim='#b32020'),
 dhanda=C('#eaa877','#2b2b2b','#1d1d1d','#333333',deco='dino'),
 diljit_standing=C('#e79c62','#ffffff','#ffffff','#1d1d1d','short',deco='vest',trim='#8f6a48'),
 diljit_black=C('#b77d55','#1f1f1f','#1a1a1a','#222222','short',deco='placket'),
 gurinder=C('#edb275','#ffffff','#6b6b67','#f4f4f4','none',deco='tank'),
 ikky=C('#c9844d','#9b8f86','#232c3d','#f4f4f4','short',deco='text',text='IKKY',trim='#6d625a',shorts=True),
 maisa=C('#f5b07a','#a3242a','#2b3140','#b32330','short',deco='plaid'),
 nav=C('#c47640','#20201c','#1f1f1b','#d98a2b',deco='chain',shorts=True),
 punjabi_woman=C('#eaab7d','#85379a','#85379a','#f4c430',deco='kameez',trim='#e8b830'),
 qarn=C('#fab477','#53305f','#232323','#1c1c1c',deco='openjacket',trim='#f58220'),
 shubh=C('#ffc49c','#ffcc10','#171717','#f4f4f4',deco='zip'),
 sia=C('#fcd8c0','#f7f2e8','#1c1c1c','#1c1c1c',deco='dress'),
 talwiinder=C('#e7a476','#ffffff','#5a93c4','#1d1d1d','none',deco='text',text='10',trim='#c0452a'),
 talwiinder_paint=C('#e7a476','#1b1b1b','#181818','#1b1b1b','none',deco='skull'),
 yankee=C('#fbb084','#1b1b1b','#1c1d17','#1b1b1b',deco='buttons'))

# ---------- poses: arms are (elbow, wrist) offsets from the shoulder, +x = away from body
BASE=dict(hip=0,lean=0,tilt=0,dx=0,lift=0,
 aL=(28,72,30,148),aR=(28,72,30,148),hL='relaxed',hR='relaxed',
 kL=(42,-84),kR=(42,-84),fL=(46,-18),fR=(46,-18),chair=0,mouth=2,blink=False,expr='normal',look=0.0,turn=0.0,flip=False)
SIT=dict(hip=62,kL=(100,-82),kR=(100,-82),fL=(82,-18),fR=(82,-18),aL=(42,62,2,100),aR=(42,62,2,100))

def mix(a,b,u):
    u=u*u*(3-2*u)
    return {k:(tuple(x+(y-x)*u for x,y in zip(a[k],b[k])) if isinstance(a[k],tuple) else
               a[k]+(b[k]-a[k])*u if type(a[k]) in(int,float) else (b[k] if u>.5 else a[k])) for k in a}

def pose(action,t):
    s=math.sin(t*2*math.pi); talk=(2,1,0,2,0,1)[int(t*12)%6]
    p=dict(BASE); p['blink']=t%2.4>2.25; p['lift']=0
    def up(**k): p.update(k)
    if action=='idle': up(hip=2*math.sin(t*3),tilt=1.5*math.sin(t*1.7))
    elif action=='talk': up(mouth=talk,tilt=4*math.sin(t*5),aR=(55,55,100+10*s,5),hR='open',hip=2*s)
    elif action=='walk':
        up(mouth=0,hip=-6*abs(s),lean=3*s,aL=(30+14*s,70,36+44*s,140-10*s),aR=(30-14*s,70,36-44*s,140+10*s),
           fL=(46,-18-34*max(0,s)),fR=(46,-18-34*max(0,-s)),kL=(46+18*max(0,s),-86-20*max(0,s)),kR=(46+18*max(0,-s),-86-20*max(0,-s)))
    elif action=='wave': up(mouth=0,aR=(82,4,112+30*math.sin(t*11),-76),hR='open',tilt=-6)
    elif action=='point': up(mouth=1,aR=(80,10,162,2),hR='point',aL=(70,55,20,98),hL='fist',lean=4,tilt=6)
    elif action=='dance': up(mouth=0,dx=30*s,hip=14*abs(math.sin(t*4*math.pi)),lean=9*s,tilt=-12*s,
           aL=(78,20-40*s,108,-50-55*s),aR=(78,20+40*s,108,-50+55*s),hL='point',hR='point')
    elif action=='jump':
        a=abs(math.sin(t*math.pi*1.5))
        up(lift=110*a,aL=(70,-20,112,-92),aR=(70,-20,112,-92),hL='open',hR='open',fL=(56,-18-30*a),fR=(56,-18-30*a))
    elif action=='angry': up(mouth=2,dx=4*math.sin(t*45),aL=(62,50,62,122),aR=(62,50,62,122),hL='fist',hR='fist',lean=3*math.sin(t*9),fL=(62,-18),fR=(62,-18))
    elif action=='surprised': up(mouth=2,blink=False,aL=(75,35,105,-35),aR=(75,35,105,-35),hL='open',hR='open',hip=-8,tilt=-4)
    elif action=='shrug': up(mouth=0,aL=(62,58,122,28),aR=(62,58,122,28),hL='open',hR='open',tilt=10,hip=-3)
    elif action=='think': up(mouth=0,aR=(58,66,-18,-2),hR='point',tilt=-8)
    elif action=='clap':
        o=26*abs(math.sin(t*9)); up(mouth=talk,aL=(58,58,-48+o,42),aR=(58,58,-48+o,42),hL='open',hR='open')
    elif action in('sit','stand','sittalk'):
        sit={**p,**SIT,'chair':1,'mouth':0}
        if action=='sittalk': sit.update(mouth=talk,tilt=4*math.sin(t*5),aR=(55,50,90+10*s,0),hR='open'); return sit
        u=min(1,t/.8); a,b=(p,sit) if action=='sit' else (sit,p)
        q=mix({**a,'chair':1},{**b,'chair':1},u); q['lean']=8*math.sin(math.pi*u); return q
    elif action=='look': up(mouth=0,turn=math.sin(t*math.pi),look=.5*math.sin(t*math.pi),tilt=5*math.sin(t*math.pi))
    elif action=='walkleft': q=pose('walk',t); q.update(flip=True); return q
    else: raise ValueError(action)
    if action=='angry': p.update(expr='angry')
    if action=='surprised': p.update(expr='surprised',mouth='o')
    if action in('jump','dance','clap','wave'): p.update(expr='happy' if action!='wave' else 'normal',mouth='wide' if action=='jump' else 'smile')
    if action=='think': p.update(expr='smug',look=-.6)
    if action=='talk': p.update(mouth=('open','closed','half','wide','grit','o')[int(t*10)%6])
    return p
ACTIONS='idle look talk walk walkleft wave point dance jump angry surprised shrug think clap sit sittalk stand'.split()

def line(d,col,w): return flat(d,INK,w+2*LW),flat(d,col,w)
def limb(*parts):                    # every outline first, then every fill: joints never show
    return ''.join(a for a,b in parts)+''.join(b for a,b in parts)
def bez(a,b,c,t): return tuple((1-t)**2*a[i]+2*(1-t)*t*b[i]+t*t*c[i] for i in (0,1))
def Q(a,b,c,t1=1):
    m=(a[0]+(b[0]-a[0])*t1,a[1]+(b[1]-a[1])*t1); e=bez(a,b,c,t1)
    return f'M{a[0]:.0f},{a[1]:.0f} Q{m[0]:.0f},{m[1]:.0f} {e[0]:.0f},{e[1]:.0f}'

def arm(c,side,p,key,kind,hy):
    S=(side*66,-266+hy); ex,ey,wx,wy=p[key]
    El=(S[0]+side*ex,S[1]+ey); W=(S[0]+side*wx,S[1]+wy)
    ctl=(2*El[0]-(S[0]+W[0])/2,2*El[1]-(S[1]+W[1])/2)     # curve passes through the elbow
    whole=Q(S,ctl,W); bare=c['sleeve']=='none'
    parts=[line(whole,c['skin'] if c['sleeve']!='long' else c['shirt'],38)]
    if c['sleeve']=='short': parts.append(line(Q(S,ctl,W,.42),c['shirt'],46))
    s=limb(*parts)
    if c.get('deco')=='karan': s+=flat(f'M{bez(S,ctl,W,.68)[0]-18},{bez(S,ctl,W,.68)[1]} h36','#fff',7)
    a=math.degrees(math.atan2(W[0]-El[0],-(W[1]-El[1])))
    return s+f'<g transform="translate({W[0]:.0f},{W[1]:.0f}) scale(.92)">{hand(0,0,a,kind,-side,c["skin"])}</g>'

def legs(c,p,hy):
    parts=[];shoes=''
    for side,k,f in ((-1,'kL','fL'),(1,'kR','fR')):
        hip=(side*32,-132+hy); K=(side*p[k][0],p[k][1]); F=(side*p[f][0],p[f][1]-13)
        ctl=(2*K[0]-(hip[0]+F[0])/2,2*K[1]-(hip[1]+F[1])/2); d=Q(hip,ctl,F)
        if c.get('shorts'): parts+= [line(d,c['skin'],36),line(Q(hip,ctl,F,.62),c['pants'],54)]
        elif c['deco']=='dress': parts.append(line(d,c['skin'],34))
        else: parts.append(line(d,c['pants'],54))
        x,y=F[0],F[1]+13; o=side
        shoes+=P(f'M{x-28*o},{y-10} Q{x},{y-22} {x+24*o},{y-8} Q{x+52*o},{y-2} {x+50*o},{y+14} Q{x+48*o},{y+20} {x+36*o},{y+20} L{x-26*o},{y+20} Q{x-36*o},{y+8} {x-28*o},{y-10}Z',c['shoes'])
        shoes+=P(f'M{x-28*o},{y+11} L{x+48*o},{y+11}','none',3,'#777')
    s=limb(*parts)
    pelvis=f'M-62,{-160+hy} L62,{-160+hy} L60,{-122+hy} Q0,{-104+hy} -60,{-122+hy}Z'
    if c['deco']!='dress': s+=P(pelvis,c['pants'])+P(f'M0,{-130+hy} v20','none',3)
    return s+shoes

def torso(c,hy):
    y=lambda v:v+hy; col=c['shirt']; d=c.get('deco'); tr=c.get('trim','#ffffff')
    body=f'M-62,{y(-284)} Q0,{y(-304)} 62,{y(-284)} Q82,{y(-275)} 76,{y(-240)} L70,{y(-146)} Q0,{y(-132)} -70,{y(-146)} L-76,{y(-240)} Q-82,{y(-275)} -62,{y(-284)}Z'
    s=P(body,c['skin'] if d=='tank' else col)
    if d=='tank': s+=P(f'M-42,{y(-292)} Q0,{y(-215)} 42,{y(-292)} L56,{y(-288)} Q50,{y(-245)} 74,{y(-225)} L70,{y(-146)} Q0,{y(-132)} -70,{y(-146)} L-74,{y(-225)} Q-50,{y(-245)} -56,{y(-288)}Z',col)
    collar=lambda f: P(f'M-42,{y(-294)} L-4,{y(-274)} L-30,{y(-254)}Z',f,3)+P(f'M42,{y(-294)} L4,{y(-274)} L30,{y(-254)}Z',f,3)
    if d=='karan':
        s+=flat(f'M-71,{y(-206)} Q0,{y(-198)} 71,{y(-206)}','#fff',13)+collar('#fff')+P(f'M0,{y(-274)} v44','none',3)
        s+=P(f'M-70,{y(-166)} Q0,{y(-156)} 70,{y(-166)} L70,{y(-146)} Q0,{y(-132)} -70,{y(-146)}Z','#2a2320')+P(f'M-12,{y(-160)} h24 v20 h-24Z','#b08d57',3)
    if d in('jacket','zip','buttons'): s+=P(f'M0,{y(-292)} L0,{y(-142)}','none',4)+collar(col)
    if d=='jacket': s+=flat(f'M-58,{y(-280)} Q-70,{y(-230)} -60,{y(-190)}',tr,9)+flat(f'M58,{y(-280)} Q70,{y(-230)} 60,{y(-190)}',tr,9)
    if d=='zip': s+=flat(f'M-34,{y(-294)} L0,{y(-245)} L34,{y(-294)}','#d8d8d8',7)
    if d=='buttons': s+=''.join(E(14,y(v),5,5,'#999',2) for v in (-262,-228,-194,-164))
    if d=='openjacket':
        s+=P(f'M-30,{y(-294)} L30,{y(-294)} L20,{y(-140)} L-20,{y(-140)}Z','#1c1c1c',3)+flat(f'M-34,{y(-292)} L-24,{y(-190)}',tr,14)+flat(f'M34,{y(-292)} L24,{y(-190)}',tr,14)
    if d in('chain','openjacket','text') and c.get('text')!='IKKY': s+=flat(f'M-30,{y(-290)} Q0,{y(-222)} 30,{y(-290)}',INK,11)+flat(f'M-30,{y(-290)} Q0,{y(-222)} 30,{y(-290)}','#d9dde2',6)
    if d=='text': s+=f'<text x="0" y="{y(-180)}" font-family="sans-serif" font-weight="bold" font-size="{46 if len(c["text"])<3 else 36}" text-anchor="middle" fill="{tr}">{c["text"]}</text>'
    if d=='dino': s+=P(f'M-36,{y(-180)} q18,-8 24,-30 q4,-28 36,-24 l8,14 -22,4 q6,12 -4,20 l24,10 -30,4 -6,16 -8,-12Z','#47635a',2)
    if d=='vest': s+=flat(f'M-52,{y(-284)} L-58,{y(-160)}',tr,20)+flat(f'M52,{y(-284)} L58,{y(-160)}',tr,20)+collar(col)+''.join(E(0,y(v),4,4,'#ddd',2) for v in (-250,-226))
    if d=='placket': s+=collar(col)+P(f'M0,{y(-274)} v60','none',3,'#555')
    if d=='plaid': s+=''.join(flat(f'M{v},{y(-284)} v140','#1c1c1c',10) for v in (-44,0,44))+''.join(flat(f'M-70,{y(v)} h140','#1c1c1c',9) for v in (-250,-205,-165))+collar(col)
    if d=='skull': s+=P(f'M-32,{y(-225)} q0,-34 32,-34 q32,0 32,34 q0,16 -14,20 v14 h-36 v-14 q-14,-4 -14,-20Z','#fff',3)+E(-13,y(-224),8,9,INK,0)+E(13,y(-224),8,9,INK,0)
    if d=='kameez':
        s+=P(f'M-70,{y(-180)} L-92,{y(-92)} Q0,{y(-72)} 92,{y(-92)} L70,{y(-180)}',col)+flat(f'M-86,{y(-102)} Q0,{y(-84)} 86,{y(-102)}',tr,6)+flat(f'M-44,{y(-288)} Q0,{y(-240)} 44,{y(-288)}','#6a2a7c',20)
    if d=='dress':
        s+=P(f'M-36,{y(-294)} Q0,{y(-270)} 36,{y(-294)} L44,{y(-150)} L62,{y(-92)} Q0,{y(-80)} -62,{y(-92)} L-44,{y(-150)}Z','#1c1c1c')
    return s

def chair(): return (P('M-120,-262 q0,-22 22,-22 h196 q22,0 22,22 v150 h-240Z','#f2992e')+P('M-132,-118 h264 v52 q0,14 -14,14 h-236 q-14,0 -14,-14Z','#ffaa3a')
                     +''.join(P(f'M{x},-52 l{d},48 h18 l4,-48Z','#8a4f22') for x,d in ((-104,2),(84,2))))

def head(who,p,hy):
    if who=='karan':
        m=p['mouth']; m=m if isinstance(m,str) else ('closed','half','grit')[round(m)]
        k=272/karan_head.W; nx,ny=karan_head.NECK; mir=-1 if p['turn']<0 else 1
        g=karan_head.head(p['expr'],m,p['blink'],p['look'],p['turn'])
        return f'<g transform="translate(0,{-286+hy}) rotate({p["tilt"]:.1f}) scale({k*mir:.4f},{k:.4f}) translate({-nx},{-ny})">{g}</g>'
    F=faces.F[who]; W,nx,ny=HEADS[who]['width'],*F['neck']
    m=p['mouth']
    if not isinstance(m,str): m=('closed','half',None)[round(m)]
    xs=dict(arjan=470,dhanda=320,diljit_standing=385,diljit_black=385,gurinder=450,ikky=430,maisa=345,nav=480,punjabi_woman=420,qarn=465,
            shubh=345,sia=375,talwiinder=390,talwiinder_paint=365,yankee=480)
    k=W/xs[who]
    g=faces.head(who,p['expr'],m,p['blink'],p['look'],p['turn'])
    return f'<g transform="translate(0,{-286+hy}) rotate({p["tilt"]:.1f}) scale({-k if p["turn"]<0 else k:.4f},{k:.4f}) translate({-nx},{-ny})">{g}</g>'

def figure(who,x,y,scale=1.0,action='idle',t=0.0,style=None,p=None):
    c={**CAST[who],**(style or {})}; p={**pose(action,t),**(p or {})}; hy=p['hip']
    up=torso(c,hy)+head(who,p,hy)+arm(c,-1,p,'aL',p['hL'],hy)+arm(c,1,p,'aR',p['hR'],hy)
    body=(chair() if p['chair'] else '')+legs(c,p,hy)+f'<g transform="rotate({p["lean"]:.1f} 0 {-140+hy})">{up}</g>'
    if p['flip']: body=body.replace('<text x="0"','<text transform="scale(-1,1)" x="0"')
    sh=1-p['lift']/400
    return (f'<ellipse cx="{x+p["dx"]*scale}" cy="{y}" rx="{130*scale*sh}" ry="{18*scale}" fill="#afcdd7"/>'
            f'<g transform="translate({x+p["dx"]*scale},{y-p["lift"]*scale}) scale({-scale if p["flip"] else scale},{scale})">{body}</g>')

def doc(body,w,h): return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" style="display:block"><rect width="{w}" height="{h}" fill="#d9f6fd"/>{body}</svg>'
def label(x,y,s,z=24): return f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{z}" text-anchor="middle" fill="#222">{s}</text>'

if __name__=='__main__':
    from playwright.sync_api import sync_playwright
    mode,out,who,*seq=sys.argv[1:]
    with sync_playwright() as pw:
        br=pw.chromium.launch(); pg=br.new_page(viewport={'width':720,'height':1280})
        if mode in('sheet','cast'):
            items=[(who,a) for a in ACTIONS] if mode=='sheet' else [(n,'idle') for n in CAST]
            cols=5 if mode=='sheet' else 4
            w,h=cols*360,math.ceil(len(items)/cols)*460
            body=''.join(figure(n,i%cols*360+180,i//cols*460+420,.62,a,.9 if a in('sit','stand') and a=='sit' else .3)+label(i%cols*360+180,i//cols*460+450,a if mode=='sheet' else n) for i,(n,a) in enumerate(items))
            pg.set_viewport_size({'width':w,'height':h}); pg.set_content('<body style="margin:0">'+doc(body,w,h)); pg.screenshot(path=out)
        else:
            ff=subprocess.Popen(['ffmpeg','-y','-v','error','-f','image2pipe','-framerate','12','-i','-','-r','24','-c:v','libx264','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
            for item in seq or [a+':2' for a in ACTIONS]:
                a,_,sec=item.partition(':')
                for i in range(int(float(sec or 2)*12)):
                    pg.set_content('<body style="margin:0">'+doc(figure(who,360,940,1.15,a,i/12)+label(360,200,a,44),720,1280))
                    ff.stdin.write(pg.screenshot())
            ff.stdin.close(); ff.wait()
        br.close()
