#!/usr/bin/env python3
"""Detailed 2D cut-out rig. Usage: rig.py demo out.mp4 [voice.wav] | rig.py sheet out.png"""
import sys, math, random, subprocess, wave, array
from playwright.sync_api import sync_playwright
W,H,FPS=1280,720,24
INK='#241318'; LW=4

CHARS={
 'chintu':dict(skin='#f3c1b2',shade='#d99a93',hair='#24495c',top='#f2b632',trim='#2f7d6d',pant='#35506e',hw=118,hh=108,bw=140,bh=135,hair_style='curls',
   head='M-95,-60 C-70,-118 70,-122 100,-62 C120,-25 100,0 118,35 C128,85 60,110 0,106 C-70,110 -125,85 -115,35 C-105,0 -118,-25 -95,-60Z'),
 'bablu':dict(skin='#c98a5e',shade='#a56a47',hair='#2b1b17',top='#eeeae0',trim='#5b7fc7',pant='#6b665f',hw=112,hh=135,bw=235,bh=180,hair_style='bald',
   head='M-62,-120 C-40,-150 50,-150 68,-115 C85,-70 70,-40 100,0 C135,50 125,120 30,125 C-20,135 -115,120 -112,60 C-110,20 -80,0 -78,-50 C-80,-80 -75,-100 -62,-120Z'),
 'meena':dict(skin='#e2a574',shade='#c08257',hair='#2f1a26',top='#4f9a8c',trim='#e8c14d',pant='#7b4f8f',hw=112,hh=112,bw=165,bh=185,hair_style='bun',
   head='M-85,-75 C-50,-118 60,-118 92,-70 C112,-35 105,10 112,40 C115,95 55,112 0,110 C-60,112 -112,90 -108,40 C-104,5 -108,-40 -85,-75Z'),
}
# expression = (lid 0..1, lid slant, brow lift, brow slant, pupil radius)
EXPR={'normal':(0,0,0,0,7),'bored':(.5,0,-4,0,7),'angry':(.35,16,-8,14,6),'sad':(.3,-14,4,-12,8),'shock':(0,0,22,0,4),'sly':(.55,9,0,9,7)}

def P(d,fill,w=LW,extra=''):
    return f'<path d="{d}" fill="{fill}" stroke="{INK}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round" {extra}/>'
def F(d,fill,op=1): return f'<path d="{d}" fill="{fill}" opacity="{op}"/>'
def E(x,y,rx,ry,fill,w=LW): return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{INK}" stroke-width="{w}"/>'
def tube(d,color,t): return P(d,'none',t+2*LW)+f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{t}" stroke-linecap="round"/>'
def polar(x,y,a,l): return x+l*math.sin(math.radians(a)), y+l*math.cos(math.radians(a))

def hand(x,y,a,skin,kind):
    s=f'<g transform="translate({x},{y}) rotate({-a})">'
    if kind=='point': s+=tube('M2,4 L4,38',skin,9)
    if kind=='open':
        for fx,fa in ((-11,-24),(-3,-6),(6,10),(13,28)): s+=tube('M%d,6 L%.0f,%.0f'%((fx,)+polar(fx,6,fa,24)),skin,7)
    s+=tube('M-10,2 L-22,12',skin,8)+E(0,8,15,14,skin)
    if kind in('fist','point'): s+=P('M-8,12 q4,8 8,0 q4,8 8,0','none',2.5)
    return s+'</g>'

def arm(c,sx,sy,a1,a2,kind):
    ex,ey=polar(sx,sy,a1,70); hx,hy=polar(ex,ey,a2,66)
    s=tube(f'M{sx},{sy} Q{ex},{ey} {hx},{hy}',c['skin'],23)
    cx,cy=polar(sx,sy,a1,34)
    s+=f'<path d="M{sx},{sy} L{cx},{cy}" stroke="{c['top']}" stroke-width="36" stroke-linecap="round" fill="none"/>'
    s+=f'<path d="M%.1f,%.1f L%.1f,%.1f" stroke="{c['trim']}" stroke-width="7" stroke-linecap="round"/>'%(polar(cx,cy,a1+90,15)+polar(cx,cy,a1-90,15))
    return s+hand(hx,hy,a2,c['skin'],kind)

def mouth(shape):
    if shape=='rest': return P('M-28,0 Q0,9 28,-3','none')+P('M-10,13 Q2,17 12,12','none',2.5)
    if shape=='smile': return P('M-36,-6 Q0,28 36,-8','none')+P('M-40,-10 l8,6 M40,-12 l-8,6','none',2.5)
    if shape=='M': return P('M-24,2 Q0,-3 24,1','none',5)
    if shape=='O': return E(0,6,15,21,'#561822')+F('M-10,19 Q0,6 10,19 Q0,28 -10,19Z','#df6570')
    if shape=='grit':
        return P('M-40,-12 Q0,-4 40,-14 Q46,14 30,20 Q0,26 -32,18 Q-46,12 -40,-12Z','#fff')+P('M-41,3 Q0,10 42,2 M-20,-8 v27 M0,-7 v29 M20,-9 v28','none',2.5)
    w,h={'E':(40,22),'A':(38,54)}[shape]
    s=P(f'M{-w},-6 Q0,4 {w},-8 C{w},{h*.6} {w*.5},{h} 0,{h} C{-w*.5},{h} {-w},{h*.6} {-w},-6Z','#561822')
    s+=P(f'M{-w*.8},-3 Q0,6 {w*.8},-5 L{w*.66},7 Q0,15 {-w*.66},8Z','#fff',2.5)+P('M-9,2 v10 M9,2 v10','none',2)
    if shape=='A': s+=P(f'M-20,{h-7} C-14,{h-28} 16,{h-28} 22,{h-8} Q0,{h+3} -20,{h-7}Z','#df6570',2.5)
    return s

def face(name,p):
    c=CHARS[name]; hw,hh=c['hw'],c['hh']; st=c['hair_style']
    turn=p.get('turn',.35)*40
    lid,ls,bl,bs,pr=EXPR[p.get('expr','normal')]
    if p.get('blink'): lid=1
    lx,ly=p.get('look',(.3,0)); s=''
    def curls(pts):
        return ''.join(E(x,y,r,r,c['hair'],2*LW) for x,y,r in pts)+''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c["hair"]}"/>' for x,y,r in pts)
    if st=='curls': s+=curls([(-100,-40,34),(-85,-82,36),(-45,-108,40),(5,-118,42),(55,-106,38),(92,-76,34),(104,-38,26),(-108,-4,24)])
    if st=='bun': s+=E(-78,-105,48,42,c['hair'])+P('M-105,-105 q22,-30 55,-8 M-100,-90 q25,-16 48,2','none',2.5)
    s+=P(c['head'],c['skin'])
    s+=f'<clipPath id="h{name}"><path d="{c["head"]}"/></clipPath><g clip-path="url(#h{name})">'
    s+=F(f'M{-hw*1.3},{-hh*1.3} L{-hw*.55},{-hh*1.3} C{-hw*1.05},{-hh*.2} {-hw*.75},{hh*.75} {hw*.4},{hh*1.3} L{-hw*1.3},{hh*1.3}Z',c['shade'],.75)+'</g>'
    s+=P(c['head'],'none')
    ear=-hw*.82+turn*.3
    s+=E(ear,12,21,27,c['skin'])+P(f'M{ear-8},2 C{ear+12},-8 {ear+14},22 {ear-2},26 M{ear-2},8 q8,6 0,12','none',2.5)
    if st=='curls': s+=curls([(-62,-86,24),(-28,-95,27),(10,-92,23),(44,-94,25),(76,-78,20)])
    if st=='bun': s+=P('M-100,5 C-118,-90 -40,-130 20,-108 C80,-122 115,-60 105,-15 C80,-60 50,-78 20,-82 C-20,-60 -55,-62 -66,-40 C-82,-28 -80,-5 -100,5Z',c['hair'])+P('M20,-108 Q24,-95 20,-82 M-30,-96 q-35,14 -48,48','none',2.5)+E(14+turn,-60,6,6,'#c8303c',2)
    if st=='bald':
        s+=P(f'M-78,-55 C-95,-40 -95,0 -82,15 C-70,-5 -68,-35 -62,-62Z',c['hair'])
        s+=P('M-10,-143 q4,-32 -14,-40 M6,-145 q10,-28 30,-28 M-2,-145 v-24','none',3)
        rnd=random.Random(5)
        s+=''.join(f'<circle cx="{rnd.uniform(-60,85):.0f}" cy="{rnd.uniform(82,116):.0f}" r="1.8" fill="{INK}" opacity=".55"/>' for _ in range(60))
    for k in (-1,1):
        x=turn+k*38; y=-20; r=41 if k==1 else 37
        s+=E(x,y,r,r*.92,'#fff')
        s+=f'<circle cx="{x+lx*17}" cy="{y+ly*14+lid*9}" r="{pr}" fill="{INK}"/>'
        if lid>0:
            ly0=y-r+2*r*lid
            d=f'M{x-r},{ly0+k*ls*.5} L{x+r},{ly0-k*ls*.5} C{x+r},{y-r*1.4} {x-r},{y-r*1.4} {x-r},{ly0+k*ls*.5}Z'
            s+=f'<clipPath id="e{name}{k}"><ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r*.92}"/></clipPath><g clip-path="url(#e{name}{k})">{P(d,c["skin"])}</g>'+E(x,y,r,r*.92,'none')
        s+=P(f'M{x-20},{y+r+5} q20,8 40,-2','none',2)
        by=y-r-14-bl
        s+=P(f'M{x-23},{by-k*bs*.5} Q{x},{by-9} {x+23},{by+k*bs*.5}','none',8)
    nx=turn+8
    s+=P(f'M{nx-6},2 C{nx+6},14 {nx+36},22 {nx+26},36 C{nx+18},45 {nx},40 {nx-2},32',c['skin'])+P(f'M{nx+6},34 q5,-5 10,0','none',2.5)
    if st=='bald': s+=P(f'M{nx-34},54 Q{nx},38 {nx+10},50 Q{nx+28},38 {nx+52},52 Q{nx+28},56 {nx+10},56 Q{nx-12},60 {nx-34},54Z',c['hair'])
    s+=f'<g transform="translate({turn+6},{hh*.6})">{mouth(p.get("mouth","rest"))}</g>'
    if st=='bun': s+=E(ear,42,7,9,c['trim'],2.5)
    return s

def character(name,x,y,p=None,scale=1.0,flip=False):
    """(x,y)=ground point. p keys: expr mouth blink look turn tilt bob squash armL armR (upper,fore deg) handL handR (fist|open|point) walk (phase 0..1)."""
    p=p or {}; c=CHARS[name]; bw,bh=c['bw'],c['bh']
    ph=p.get('walk'); sw=0 if ph is None else math.sin(ph*2*math.pi)
    bob=p.get('bob',0)-(0 if ph is None else 9*abs(math.cos(ph*2*math.pi)))
    sq=p.get('squash',0); hip=-72; top=hip-bh
    s=''
    for k in (-1,1):
        fx=k*bw*.2+k*sw*38; lift=0 if ph is None else max(0,k*math.cos(ph*2*math.pi))*24
        s+=tube(f'M{k*bw*.18},{hip} Q{(k*bw*.2+fx)/2+6},{hip/2} {fx},{-14-lift}',c['skin'],21)
        s+=f'<g transform="translate({fx},{-10-lift})">'+P('M-16,-8 C10,-14 44,-4 42,6 C40,14 -20,14 -20,4Z',c['skin'])+P('M28,-1 q-2,6 1,10 M35,1 q-2,4 0,8','none',2.5)+'</g>'
    body=f'M{-bw*.26},{top} Q0,{top-18} {bw*.26},{top} C{bw*.44},{top+bh*.3} {bw*.62},{top+bh*.75} {bw*.45},{hip} L{-bw*.45},{hip} C{-bw*.62},{top+bh*.75} {-bw*.44},{top+bh*.3} {-bw*.26},{top}Z'
    u=P(f'M{-bw*.45},{hip-12} L{bw*.45},{hip-12} L{bw*.4},{hip+26} L{bw*.06},{hip+28} L0,{hip+10} L{-bw*.06},{hip+28} L{-bw*.4},{hip+26}Z',c['pant'])
    for k,a in ((-1,'armL'),(1,'armR')):
        a1=p.get(a,(k*20-k*sw*30,0) if ph is None else (k*14+sw*28,0))[0]
        u+=P('M%s,%s L%.1f,%.1f'%((k*bw*.3,top+26)+polar(k*bw*.3,top+26,a1,34)),'none',36+2*LW)
    u+=P(body,c['top'])+f'<clipPath id="b{name}"><path d="{body}"/></clipPath><g clip-path="url(#b{name})">'
    u+=F(f'M{-bw},{top-30} h{bw*.72} C{-bw*.55},{top+bh*.4} {-bw*.5},{hip-20} {-bw*.2},{hip+10} h{-bw}Z','#000',.16)
    u+=F(f'M{-bw},{hip-bh*.3} Q0,{hip-bh*.16} {bw},{hip-bh*.3} v20 Q0,{hip-bh*.16+22} {-bw},{hip-bh*.3+20}Z',c['trim'])+'</g>'+P(body,'none')
    u+=P(f'M{-bw*.17},{top-6} Q0,{top+30} {bw*.19},{top-6}','none',9)+P(f'M{bw*.12},{hip-24} q14,-4 22,-14 M{-bw*.3},{hip-20} q10,6 24,4','none',2.5)
    arms={}
    for k,a,h in ((-1,'armL','handL'),(1,'armR','handR')):
        a1,a2=p.get(a,(k*20-k*sw*30,k*8-k*sw*40) if ph is None else (k*14+sw*28,k*8+sw*40))
        arms[k]=arm(c,k*bw*.3,top+26,a1,a2,p.get(h,'fist'))
    hy=top-c['hh']*.76
    u+=f'<g transform="translate(0,{hy}) rotate({p.get("tilt",0)},0,{c["hh"]})">{face(name,p)}</g>'+arms[-1]+arms[1]
    s+=f'<g transform="translate(0,{hip+bob}) scale({1+sq},{1-sq}) translate(0,{-hip})">{u}</g>'
    return f'<ellipse cx="{x}" cy="{y+4}" rx="{bw*.6*scale}" ry="{15*scale}" fill="#000" opacity=".25"/><g transform="translate({x},{y}) scale({-scale if flip else scale},{scale})">{s}</g>'

def grain(seed,n,h=H,col='#000'):
    r=random.Random(seed)
    return ''.join(f'<circle cx="{r.randrange(W)}" cy="{r.randrange(h)}" r="{r.uniform(.6,2.4):.1f}" fill="{col}" opacity=".13"/>' for _ in range(n))

def bg_room():
    s=f'<rect width="{W}" height="{H}" fill="#9aa35c"/>'
    for x in range(40,W,90):
        for y in range(40,500,90): s+=F(f'M{x},{y-12}l9,12 -9,12 -9,-12Z','#7f8a47',.6)
    s+=P('M-5,520H1285V725H-5Z','#b98457')
    for i in range(-8,17): s+=P(f'M{i*100+200},520 L{i*190-90},720','none',1.5)
    for y in (560,615,690): s+=P(f'M0,{y}H1280','none',1.5)
    s+=P('M60,190h230v350h-230Z','#8b4f2e')+P('M75,205h200v120h-200Z','#5d3220')+P('M75,345h95v180h-95Z M180,345h95v180h-95Z','#a5623a')+E(158,435,6,6,'#e8c14d',2)+E(192,435,6,6,'#e8c14d',2)
    for x,col in ((95,'#d8d2c0'),(140,'#c8603c'),(200,'#5b8fa8')): s+=P(f'M{x},325 c-18,-25 -5,-55 8,-60 v-18 h18 v18 c14,5 26,35 8,60Z',col,3)
    s+=E(640,120,58,58,'#f4efdc',9)+P('M640,120V82 M640,120l28,16','none',5)
    s+=''.join(P('M%.0f,%.0f L%.0f,%.0f'%(polar(640,120,a,42)+polar(640,120,a,49)),'none',2.5) for a in range(0,360,30))
    s+=P('M1010,110h120v170h-120Z','#f4efdc')+P('M1010,110h120v45h-120Z','#c8303c')
    s+=''.join(P(f'M{1022+i*20},{175+j*22}h8','none',3) for i in range(5) for j in range(5))
    s+=F('M330,0 L560,0 L900,720 L420,720Z','#fff6c8',.14)
    return s+grain(1,900)

def bg_night():
    r=random.Random(9)
    s='<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0d2b3e"/><stop offset="1" stop-color="#2b7078"/></linearGradient></defs>'
    s+=f'<rect width="{W}" height="{H}" fill="url(#sky)"/>'
    s+=''.join(f'<circle cx="{r.randrange(W)}" cy="{r.randrange(300)}" r="{r.uniform(.8,2):.1f}" fill="#fff" opacity=".7"/>' for _ in range(90))
    for x in (60,120,1150,1215,330): s+=F(f'M{x},500 C{x-35},380 {x-10},260 {x},210 C{x+12},270 {x+35},390 {x},500Z','#123c45')
    s+=F('M0,500 Q300,455 640,495 T1280,480 V720 H0Z','#3f6a55')
    s+=P('M760,300h370v220h-370Z','#35656b')+P('M720,310 L800,200 H1100 L1170,310Z','#22404a')
    s+=''.join(P(f'M{815+i*38},205 L{760+i*47},308','none',2) for i in range(8))
    s+=P('M1000,370h80v75h-80Z','#ffe680')+P('M1040,370v75 M1000,408h80','none')+P('M820,390h75v130h-75Z','#193038')
    s+=F('M1000,445 L1080,445 L1180,640 L900,640Z','#ffe680',.18)
    s+=''.join(P(f'M{x},{y}l6,-18 6,18 6,-12 4,12','none',2) for x,y in [(r.randrange(W),r.randrange(560,710)) for _ in range(60)])
    return s+grain(2,700)

def speedlines(seed):
    r=random.Random(seed); s='<rect width="1280" height="720" fill="#e98a1f"/>'
    for a in range(0,360,6):
        t=math.radians(a+r.uniform(-2,2)); g=math.radians(1.6); R=r.uniform(260,430)
        s+=F(f'M{640+R*math.cos(t)},{360+R*math.sin(t)} L{640+900*math.cos(t-g)},{360+900*math.sin(t-g)} L{640+900*math.cos(t+g)},{360+900*math.sin(t+g)}Z','#7a3208')
    return s

def svg(body,zoom=1,cx=640,cy=360):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><g transform="translate({cx},{cy}) scale({zoom}) translate({-cx},{-cy})">{body}</g></svg>'

def ease(t): t=max(0,min(1,t)); return t*t*(3-2*t)
def snap(t):
    t=max(0,min(1,t)); u=t-1; return 1+u*u*(2.7*u+1.7)
def lerp(a,b,t): return tuple(x+(y-x)*t for x,y in zip(a,b))

def mouths(wav,n):
    r=random.Random(3)
    if not wav: return [r.choice(['A','E','O','M','E','rest']) for _ in range(n//2+1)]
    f=wave.open(wav); ch=f.getnchannels(); step=f.getframerate()*2//FPS
    a=array.array('h',f.readframes(f.getnframes()))[::ch]
    lv=[sum(map(abs,a[i*step:(i+1)*step]))/step for i in range(n//2+1)]; mx=max(lv) or 1
    return ['rest' if v<mx*.08 else 'M' if v<mx*.18 else 'E' if v<mx*.4 else r.choice('OA') if v<mx*.65 else 'A' for v in lv]

def demo_frame(f,talk,room,night):
    t=(f//2*2)/FPS; blink=f%72<4; bob=3*math.sin(t*5); m=talk[f//2]
    if t<3:
        k=snap((t-.8)/.25)
        return svg(room+character('chintu',760,665,dict(mouth=m,blink=blink,bob=bob,turn=-.3,look=(-.4,0),armR=lerp((20,8),(100,125),k),handR='point' if k>.5 else 'fist',armL=(-30-20*k,-10-50*k),handL='open',tilt=3*math.sin(t*3),expr='normal' if t<1.8 else 'sly'),1.2),1+.025*t)
    if t<6:
        u=t-3; x=-80+u*170
        walk=character('bablu',x,660,dict(walk=(u*1.4)%1,turn=1,expr='bored',mouth='rest',blink=blink))
        return svg(night+walk)
    if t<7:
        sq=.12*math.exp(-(t-6)*5)*math.cos((t-6)*22)
        return svg(speedlines(f//2)+character('meena',640,900,dict(expr='shock',mouth='A',turn=0,look=(0,0),squash=sq,armL=(-120,-165),armR=(120,165),handL='open',handR='open'),1.9))
    a=character('chintu',390,665,dict(expr='shock' if t<8 else 'sad',mouth='O' if t<8 else m,blink=blink,turn=.8,look=(1,0),bob=bob))
    b=character('meena',850,665,dict(expr='angry',mouth=m if t>=8 else 'grit',blink=blink,turn=.8,look=(1,0),bob=bob,armR=(75,150),handR='point'),1,True)
    return svg(room+a+b,1+.04*ease((t-7)/3),640,420)

def sheet():
    bg='<rect width="1280" height="1560" fill="#f4eedf"/>'
    def label(x,y,t,sz=22): return f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{sz}" font-weight="bold" text-anchor="middle" fill="{INK}">{t}</text>'
    s=bg
    for i,n in enumerate(CHARS):
        x=220+i*420
        s+=character(n,x,540,dict(turn=.35))+label(x,585,n.upper(),28)
        for j,e in enumerate(EXPR):
            gx=x-100+(j%2)*200; gy=710+(j//2)*190
            s+=f'<g transform="translate({gx},{gy}) scale(.55)">{face(n,dict(expr=e,turn=.2))}</g>'+label(gx,gy+95,e,18)
    for j,m in enumerate(['rest','smile','M','E','A','O','grit']):
        x=100+j*180; s+=f'<g transform="translate({x},1300)">{mouth(m)}</g>'+label(x,1370,m)
    for j,h in enumerate(['fist','open','point']):
        x=340+j*300; s+=f'<g transform="translate({x},1420) scale(1.5)">{hand(0,0,0,"#e2a574",h)}</g>'+label(x,1520,h)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="1560">{s}</svg>'

if __name__=='__main__':
    mode,out=sys.argv[1],sys.argv[2]; wav=sys.argv[3] if len(sys.argv)>3 else None
    with sync_playwright() as pw:
        br=pw.chromium.launch(); pg=br.new_page(viewport={'width':W,'height':1560 if mode=='sheet' else H})
        def shot(x): pg.set_content('<body style="margin:0">'+x); return pg.screenshot()
        if mode=='sheet': open(out,'wb').write(shot(sheet()))
        else:
            n=10*FPS; talk=mouths(wav,n); room,night=bg_room(),bg_night()
            cmd=['ffmpeg','-y','-v','error','-f','image2pipe','-framerate',str(FPS),'-i','-']
            if wav: cmd+=['-i',wav,'-shortest']
            ff=subprocess.Popen(cmd+['-c:v','libx264','-crf','18','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
            last=(None,None)
            for f in range(n):
                x=demo_frame(f,talk,room,night)
                if x!=last[0]: last=(x,shot(x))
                ff.stdin.write(last[1])
            ff.stdin.close(); ff.wait()
        br.close()
