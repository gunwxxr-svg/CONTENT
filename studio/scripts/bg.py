#!/usr/bin/env python3
"""Painted-style background system.
 scene(name, t=0, **opts) -> (back, front): draw characters between the two layers.
 compose(body, zoom, cx, cy) -> full SVG with paper texture.   bg.py sheet out.png | bg.py one out.png NAME
"""
import sys, math, random

W,H=1280,720; INK='#24141a'
R=random.Random

def P(d,fill='none',w=3,c=INK,op=1): return f'<path d="{d}" fill="{fill}" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" opacity="{op}"/>'
def F(d,fill,op=1): return f'<path d="{d}" fill="{fill}" opacity="{op}"/>'
def rect(x,y,w,h,fill,sw=3,op=1,c=INK): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{c if sw else "none"}" stroke-width="{sw}" opacity="{op}"/>'
def E(x,y,rx,ry,fill,w=0,op=1): return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{INK if w else "none"}" stroke-width="{w}" opacity="{op}"/>'
def poly(pts,fill,w=3,op=1): return P('M'+' L'.join(f'{x:.0f},{y:.0f}' for x,y in pts)+'Z',fill,w,INK,op)
def text(x,y,s,size,fill,rot=0): return f'<text x="{x}" y="{y}" font-family="Comic Sans MS, Patrick Hand, sans-serif" font-weight="bold" font-size="{size}" text-anchor="middle" fill="{fill}" transform="rotate({rot} {x} {y})">{s}</text>'

# ---------- the "hand painted" touches ----------
def ticks(seed,n,box=(0,0,W,H),op=.55):
    """Little groups of 2-3 slanted pen strokes scattered on walls and ground."""
    r=R(seed); s=''
    for _ in range(n):
        x,y=r.uniform(box[0],box[2]),r.uniform(box[1],box[3]); a=r.choice((-.7,0,.7,1.4)); l=r.uniform(9,24)
        s+=''.join(P(f'M{x+i*7:.0f},{y:.0f} l{l*a*.6:.0f},{l:.0f}','none',2,INK,op) for i in range(r.randint(2,3)))
    return s
def stains(seed,n,col,box=(0,0,W,H),op=.12):
    r=R(seed); s=''
    for _ in range(n):
        x,y=r.uniform(box[0],box[2]),r.uniform(box[1],box[3])
        for _ in range(7): s+=E(x+r.uniform(-45,45),y+r.uniform(-30,30),r.uniform(8,38),r.uniform(5,24),col,0,op*.5)
    return s
def speckle(seed,n,box,col=INK,op=.3):
    r=R(seed)
    return ''.join(E(f'{r.uniform(box[0],box[2]):.0f}',f'{r.uniform(box[1],box[3]):.0f}',f'{r.uniform(1,3):.1f}',f'{r.uniform(1,2.5):.1f}',col,0,op) for _ in range(n))
def bricks(seed,x,y,n=3):
    r=R(seed); s=''
    for i in range(n):
        bx,by=x+r.uniform(-25,25),y+i*20
        s+=P(f'M{bx},{by} h{r.uniform(40,90):.0f} M{bx+22},{by} v-19','none',2,INK,.5)
    return s
def beam(pts,col='#fff3a8',op=.55): return F('M'+' L'.join(f'{x},{y}' for x,y in pts)+'Z',col,op)
def glow(x,y,r,col,op=.7):
    i=f'g{int(x)}_{int(y)}_{int(r)}'
    return f'<radialGradient id="{i}"><stop offset="0" stop-color="{col}" stop-opacity="{op}"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient><circle cx="{x}" cy="{y}" r="{r}" fill="url(#{i})"/>'
def sky(top,bottom):
    i='sk'+top[1:]+bottom[1:]
    return f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient>'+rect(0,0,W,H,f'url(#{i})',0)
def vignette(op=.55): return f'<radialGradient id="vg" cx=".5" cy=".45" r=".72"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="{op}"/></radialGradient>'+rect(0,0,W,H,'url(#vg)',0)

# ---------- props ----------
def shadow(x,y,rx): return E(x,y,rx,rx*.12,'#000',0,.25)
def picture(x,y,w,h,art='#f6ecd0',frame='#7a2b28'):
    return (rect(x+7,y+9,w,h,'#000',0,.2)+rect(x,y,w,h,frame)+rect(x+14,y+14,w-28,h-28,art,2)
            +P(f'M{x+w*.25},{y+h*.72} q{w*.2},-{h*.35} {w*.3},0 q{w*.1},-{h*.2} {w*.22},0','none',2.5)+P(f'M{x+w/2-14},{y} l14,-13 14,13'))
def cat_art(x,y):
    g=rect(14,14,152,227,'#f8e8c0',2)+E(78,100,45,52,'#e8e8ec',3)+E(78,70,36,32,'#e8e8ec',3)+P('M48,50 l2,-22 18,12 M108,50 l-2,-22 -18,12','#e8e8ec',3)+P('M58,68 l12,5 M98,68 l-12,5 M68,44 l5,12 M82,42 v13 M45,95 l14,4 M112,95 l-14,4','none',4)+E(78,90,10,8,'#d8606a',2)
    return f'<g transform="translate({x},{y})">'+g+rect(14,165,152,76,'#c89048',2)+poly([(80,175),(150,175),(160,130),(92,130)],'#a8b0b8')+rect(30,190,35,14,'#c8f0c0',2)+rect(55,205,38,14,'#c8f0c0',2)+'</g>'
def food_art(x,y):
    g=rect(14,14,200,247,'#f8ee70',2)+E(80,120,82,100,'#fff',2)+poly([(35,70),(95,55),(115,110),(55,125)],'#f0a040')+E(110,150,14,14,'#4a8a4a',2)+E(60,150,6,6,'#fff',2)+E(175,55,38,40,'#c8e070',2)+P('M20,170 L130,250 M25,155 L150,235 M160,50 l18,14 M168,42 l18,14','none',4)
    return f'<g transform="translate({x},{y})">'+g+'</g>'
def window(x,y,w,h,glass='#bdeef2',frame='#8a5a3a',arch=False,bars=False):
    s=rect(x-12,y-12,w+24,h+24,frame)
    if arch: s+=P(f'M{x-20},{y} Q{x+w/2},{y-70} {x+w+20},{y} L{x+w},{y+8} Q{x+w/2},{y-48} {x},{y+8}Z',frame)
    s+=rect(x,y,w,h,glass)+F(f'M{x+w*.12},{y} L{x+w*.42},{y} L{x+w*.1},{y+h*.6} L{x},{y+h*.6}Z','#fff',.35)
    if bars: s+=''.join(P(f'M{x},{y+h*i/6} h{w}','none',7,'#4a4a52') for i in range(1,6))
    else: s+=P(f'M{x+w/2},{y} v{h} M{x},{y+h*.33} h{w} M{x},{y+h*.66} h{w}','none',4)
    return s+rect(x-22,y+h+10,w+44,16,frame)
def door(x,y,w,h,col='#8a4a34',open_=False):
    s=rect(x-10,y-10,w+20,h+10,'#5d3226')
    if open_: return s+rect(x,y,w,h,'#0d0a14')+poly([(x,y),(x+w*.35,y+25),(x+w*.35,y+h-12),(x,y+h)],col)
    return s+rect(x,y,w,h,col)+rect(x+14,y+16,w-28,h*.35,'none')+rect(x+14,y+h*.52,w-28,h*.4,'none')+E(x+w-22,y+h*.52,6,6,'#e2b84a',2)
def shelf_cabinet(x,y,w,h,col='#4a1418'):
    s=rect(x,y,w,h,col,4)+rect(x+w*.1,y+h*.1,w*.8,h*.86,'#3b2f46')
    r=R(int(x+y))
    for i in range(1,4):
        sy=y+h*.1+h*.86*i/4; bx=x+w*.14
        while bx<x+w*.8:
            bw,bh=r.uniform(12,24),r.uniform(50,110); s+=rect(f'{bx:.0f}',f'{sy-bh:.0f}',f'{bw:.0f}',f'{bh:.0f}',r.choice(('#3f6a8a','#8a8494','#2f4a6a','#6a5a7a')),2); bx+=bw+r.uniform(1,9)
        s+=rect(x+w*.08,sy,w*.84,9,col,2)
    return s+F(f'M{x+w*.15},{y+h*.1} L{x+w*.4},{y+h*.1} L{x+w*.12},{y+h*.5}Z','#fff',.1)
def table(x,y,w,h=80,col='#6a3420'):
    return (shadow(x+w/2,y+h,w*.55)+rect(x+w*.06,y+14,14,h-14,col)+rect(x+w*.9,y+14,14,h-14,col)
            +poly([(x+w*.05,y-14),(x+w*.95,y-14),(x+w,y+8),(x,y+8)],col)+rect(x,y+8,w,12,'#4f2416'))
def chair(x,y,col='#8a6a3a'):
    return (shadow(x,y,55)+P(f'M{x-32},{y-70} V{y} M{x+32},{y-70} V{y} M{x-32},{y-66} V{y-170} M{x+32},{y-66} V{y-170}','none',9)
            +P(f'M{x-32},{y-70} V{y} M{x+32},{y-70} V{y} M{x-32},{y-66} V{y-170} M{x+32},{y-66} V{y-170}','none',5,col)+rect(x-40,y-80,80,14,col)+rect(x-34,y-168,68,30,col))
def bed(x,y,w=330,cover='#6a4a9a'):
    return (shadow(x+w/2,y,w*.55)+rect(x,y-140,22,140,'#5a2c24')+rect(x+w-22,y-90,22,90,'#5a2c24')+rect(x+10,y-70,w-20,44,cover)
            +P(f'M{x+10},{y-52} q{w*.3},16 {w*.6},0','none',2)+E(x+75,y-78,52,20,'#e8e4ee',3))
def bunk(x,y): return (P(f'M{x},{y} V{y-380} M{x+360},{y} V{y-380}','none',16)+P(f'M{x},{y} V{y-380} M{x+360},{y} V{y-380}','none',10,'#8a5a30')
    +''.join(rect(x,y-h,360,22,'#8a5a30')+rect(x+12,y-h-34,336,34,'#5fc0a8')+E(x+70,y-h-38,48,16,'#eee8d8',3) for h in (60,250))
    +''.join(P(f'M{x+300},{y-80-i*42} h50','none',7,'#5a3a20') for i in range(5)))
def cupboard(x,y,w,h,col='#7a5228'):
    return (rect(x,y,w,h,col,4)+rect(x-8,y-12,w+16,16,col)+rect(x+10,y+12,w/2-15,h-70,'#6a4420')+rect(x+w/2+5,y+12,w/2-15,h-70,'#6a4420')
            +E(x+w/2-12,y+h*.45,5,9,'#2a1a10',2)+E(x+w/2+12,y+h*.45,5,9,'#2a1a10',2)+rect(x+10,y+h-48,w-20,36,'#6a4420'))
def fan(x,y,t=0):
    s=P(f'M{x},0 V{y}','none',9)
    for i in range(3):
        a=t*11+i*2.09; ex,ey=x+150*math.cos(a),y+34*math.sin(a)
        s+=poly([(x,y-6),(ex,ey-13),(ex,ey+13),(x,y+8)],'#7a5030')
    return s+E(x,y,30,18,'#c8862a',3)
def lamp(x,y,col='#ffd36a'): return glow(x,y+30,190,col,.6)+P(f'M{x},0 V{y}','none',4)+poly([(x-18,y),(x+18,y),(x+42,y+34),(x-42,y+34)],'#3a2a2e')+E(x,y+36,24,7,'#fff2b0')
def candle(x,y,t=0):
    fl=1+.12*math.sin(t*13+x)
    return glow(x,y-58,95*fl,'#ff9a4a',.55)+rect(x-13,y-42,26,42,'#e9dcc8')+F(f'M{x},{y-44} q{-13},{-14} 0,{-34*fl} q13,{20*fl} 0,{34*fl}Z','#ffd060')
def skull(x,y): return E(x,y-26,30,28,'#cfc8c0',3)+rect(x-17,y-10,34,14,'#cfc8c0')+E(x-11,y-27,8,10,INK)+E(x+11,y-27,8,10,INK)+P(f'M{x-8},{y-8} v11 M{x},{y-8} v11 M{x+8},{y-8} v11','none',2)
def cobweb(x,y,r,a0=0):
    s=''; angs=[math.radians(a0+i*18) for i in range(6)]
    s+=''.join(P(f'M{x},{y} l{r*math.cos(a):.0f},{r*math.sin(a):.0f}','none',1.2,'#c8c0d8',.45) for a in angs)
    for k in (.35,.6,.85): s+=P('M'+' L'.join(f'{x+r*k*math.cos(a):.0f},{y+r*k*math.sin(a):.0f}' for a in angs),'none',1.2,'#c8c0d8',.45)
    return s
def clock(x,y,r=44): return E(x,y,r,r,'#f4ead0',9)+P(f'M{x},{y} v{-r*.65} M{x},{y} l{r*.45},{r*.2}','none',4)
def calendar(x,y): return (rect(x,y,100,180,'#f2ece0')+rect(x,y,100,80,'#9a3a20')+P(f'M{x+28},{y+60} q22,-50 44,0Z','#e8a030')+rect(x,y+160,100,20,'#b84a20',2)
    +''.join(P(f'M{x+14+i*16},{y+100+j*15} h6','none',3) for i in range(5) for j in range(4)))
def rug(x,y,rx,ry): return E(x,y,rx,ry,'#8a4a44',3)+E(x,y,rx*.88,ry*.86,'#e8d0a8',2)+E(x,y,rx*.68,ry*.64,'#8a8a58',2)+''.join(E(x+rx*.78*math.cos(a/14*6.28),y+ry*.75*math.sin(a/14*6.28),13,6,'#c8606a',1) for a in range(14))
def tv(x,y,msg=(),col='#8a6230'):
    s=shadow(x+125,y+200,140)+P(f'M{x+40},{y+170} l-10,30 M{x+210},{y+170} l10,30','none',12)+rect(x,y,260,175,col,4)+rect(x+22,y+18,216,138,'#2c2630')+rect(x+36,y+30,188,114,'#8fae94')
    return s+''.join(text(x+130,y+68+i*34,m,28,'#fff',-3) for i,m in enumerate(msg))+P(f'M{x+70},{y} l-30,-55 M{x+180},{y} l35,-55','none',4)
def monitor(x,y,on=True): return (glow(x+90,y+60,230,'#60d8ff',.5) if on else '')+rect(x,y,180,130,'#b8b4a8',4)+rect(x+16,y+14,148,100,'#7ae8ff' if on else '#333')+rect(x+60,y+130,60,26,'#8a867a')
def blackboard(x,y,w=460,h=220,words=()):
    return rect(x-12,y-12,w+24,h+24,'#7a4a2a')+rect(x,y,w,h,'#2f5a48')+''.join(text(x+w/2,y+55+i*50,m,36,'#dfeee4',-1) for i,m in enumerate(words))+stains(int(x),5,'#fff',(x,y,x+w,y+h),.05)+rect(x,y+h+12,w,10,'#6a3a20',2)
def noticeboard(x,y,w=420,h=230):
    r=R(int(x)); s=rect(x,y,w,h,'#7aa0b8',4)+rect(x+14,y+14,w-28,h-28,'#3f4670')
    for i in range(4):
        px,py=x+40+i*(w-90)/4,y+40+r.uniform(0,60)
        s+=rect(f'{px:.0f}',f'{py:.0f}',64,88,r.choice(('#d8a850','#efe8dc','#d86878','#bfe0e8')),2)+''.join(P(f'M{px+9:.0f},{py+18+j*14:.0f} h{r.uniform(25,46):.0f}','none',2) for j in range(4))
    return s
def bench(x,y,s_=1.0,col='#9a6c34'):
    w,h=190*s_,100*s_
    return shadow(x+w/2,y,w*.55)+''.join(rect(x+d,y-h+12,11*s_,h-12,'#6a4420',2) for d in (8*s_,w*.3,w*.68,w-20*s_))+poly([(x+10*s_,y-h-20*s_),(x+w-10*s_,y-h-20*s_),(x+w,y-h),(x,y-h)],col)+rect(x,y-h,w,16*s_,'#7a5028')
def books(x,y,n=4):
    r=R(int(x)); return ''.join(rect(x+r.uniform(-9,9),y-16*(i+1),110,16,r.choice(('#3f7a6a','#a84a4a','#e0d8c0','#4a5a9a')),2) for i in range(n))
def plant(x,y): return (''.join(P(f'M{x},{y-55} q{dx*.4},-70 {dx},-{h} q{-dx*.2},45 {-dx},{h}Z','#5a8a3a',2) for dx,h in ((-60,70),(-30,115),(15,130),(55,90),(70,45)))
    +poly([(x-38,y-62),(x+38,y-62),(x+27,y),(x-27,y)],'#b84a34'))
def cloud(x,y,s_,col='#fff',op=1): return ''.join(E(x+dx*s_,y+dy*s_,rx*s_,ry*s_,col,0,op) for dx,dy,rx,ry in ((0,0,90,32),(-65,12,62,24),(70,10,70,26),(20,-22,55,32)))
def pine(x,y,h,col='#123c45'): return F(f'M{x},{y} C{x-h*.18},{y-h*.25} {x-h*.06},{y-h*.8} {x},{y-h} C{x+h*.06},{y-h*.8} {x+h*.18},{y-h*.25} {x},{y}Z',col)
def bush(x,y,s_,col,line=False): return ''.join(f'<circle cx="{x+dx*s_}" cy="{y+dy*s_}" r="{r*s_}" fill="{col}" stroke="{INK if line else "none"}" stroke-width="2"/>' for dx,dy,r in ((-55,0,34),(-20,-22,44),(28,-14,40),(60,4,28),(0,8,42)))
def trunk(x,y,w,h,col):
    return poly([(x-w*.75,y),(x-w*.42,y-40),(x-w*.3,y-h),(x+w*.3,y-h),(x+w*.45,y-40),(x+w*.8,y)],col,2)+''.join(P(f'M{x+d},{y-h*k} v{h*.12}','none',2,INK,.5) for d,k in ((-w*.12,.7),(w*.14,.45),(-w*.05,.25)))
def fire(x,y,t=0):
    f=math.sin(t*9)*10
    s=glow(x,y-70,330,'#ffa030',.55)
    s+=''.join(P(f'M{x+dx},{y+10} L{x-dx*.3},{y-22}','none',18,'#5a2c14') for dx in (-90,-45,48,95))
    return s+F(f'M{x-68},{y-8} C{x-100},{y-90} {x-20},{y-120} {x-40+f},{y-230} C{x+40},{y-160} {x+92},{y-80} {x+55},{y-8}Z','#ff9a20')+F(f'M{x-34},{y-6} C{x-48},{y-60} {x},{y-80} {x-f},{y-140} C{x+25},{y-90} {x+50},{y-40} {x+28},{y-6}Z','#ffe060')
def house(x,y,w,h,wall,roof,lit=False,depth=True):
    s=shadow(x+w/2,y,w*.62)+rect(x,y-h,w,h,wall)
    if depth: s+=F(f'M{x+w*.78},{y-h} h{w*.22} v{h} h{-w*.22}Z','#000',.2)
    s+=poly([(x-28,y-h+6),(x+w*.2,y-h-h*.55),(x+w*.82,y-h-h*.55),(x+w+28,y-h+6)],roof)
    s+=''.join(P(f'M{x+w*.2+i*w*.62/8},{y-h-h*.55} L{x-28+i*(w+56)/8},{y-h+6}','none',2,INK,.5) for i in range(1,8))
    s+=door(x+w*.12,y-h*.68,w*.17,h*.68,'#1e3238')
    wx,wy,ww,wh=x+w*.58,y-h*.68,w*.2,h*.34
    if lit: s+=glow(wx+ww/2,wy+wh/2,w*.5,'#ffe27a',.6)
    return s+rect(wx,wy,ww,wh,'#ffe680' if lit else '#38505a')+P(f'M{wx+ww/2},{wy} v{wh} M{wx},{wy+wh/2} h{ww}')+ticks(int(x),6,(x,y-h,x+w,y))
def block(x,y,w,h,col,rows=3,cols=3,roof=True):
    s=rect(x,y-h,w,h,col,2.5)+F(f'M{x+w*.72},{y-h} h{w*.28} v{h} h{-w*.28}Z','#000',.18)
    if roof: s+=rect(x-8,y-h-12,w+16,14,col,2.5)
    for i in range(cols):
        for j in range(rows):
            ww,wh=w/(cols*1.8),h/(rows*2.2)
            s+=rect(x+w*(i+.3)/cols,y-h+h*(j+.3)/rows,ww,wh,'#dff6f8',3,1,'#6a3a3a')
    return s
def road(y0,col='#8a6a74'):
    return poly([(470,y0),(640,y0),(1150,H+5),(20,H+5)],col,2)+''.join(F(f'M{556-i*2},{y0+i*i*9+12} l8,0 {4+i*3},{14+i*9} {-12-i*6},0Z','#f0d080') for i in range(5))
def truck(x,y,t=0):
    b=math.sin(t*20)*2
    return shadow(x+200,y,220)+rect(x+150,y-230+b,240,190,'#d4d2d8',4)+P(f'M{x},{y-40+b} V{y-110} L{x+40},{y-200+b} H{x+150} V{y-40+b}Z','#d32a40',4)+poly([(x+50,y-188+b),(x+135,y-188+b),(x+135,y-115+b),(x+18,y-115+b)],'#c8f4f8')+E(x+10,y-75+b,9,26,'#ffd040',3)+''.join(E(x+d,y-30,38,38,'#33454a',5)+E(x+d,y-30,13,13,'#8a9a9a',3) for d in (75,310))+''.join(cloud(x+430+i*55,y-40-i*12,.35+i*.1,'#aebcc4') for i in range(3))
def bicycle(x,y):
    s=''.join(f'<circle cx="{x+d}" cy="{y-46}" r="44" fill="none" stroke="{INK}" stroke-width="7"/>' for d in (0,150))
    return s+P(f'M{x},{y-46} L{x+50},{y-110} H{x+125} L{x+75},{y-46}Z M{x+75},{y-46} L{x+42},{y-128} h-20 M{x+150},{y-46} L{x+118},{y-135} h28','none',6)
def scooter(x,y,col='#4a7aa8'):
    return shadow(x+80,y,110)+P(f'M{x},{y-40} q10,-60 80,-50 l20,40 h35 l20,-100 h22 l-8,100 q20,0 20,30 H{x}Z',col)+rect(x+15,y-108,70,16,'#2a2030')+''.join(E(x+d,y-26,26,26,'#22202a',3)+E(x+d,y-26,9,9,'#999') for d in (30,165))
def cow(x,y,s_=1.0,patch='#4a3fa0'):
    g=(shadow(0,0,190)+''.join(poly([(a,-120),(a+28,-120),(a+22,-8),(a+4,-8)],'#d8cdb8')+rect(a+2,-14,24,14,'#2a2030') for a in (-150,-95,30,80))
       +P('M-175,-270 C-60,-305 90,-300 130,-270 C155,-200 140,-120 90,-100 C-20,-80 -130,-90 -165,-120 C-190,-160 -190,-230 -175,-270Z','#ece6d8')
       +F('M-150,-250 q60,-20 80,30 q-10,70 -60,50 q-30,-20 -20,-80Z',patch)+F('M10,-290 q70,-5 70,30 q-30,40 -70,10Z',patch)
       +P('M80,-330 L175,-325 L190,-180 Q165,-145 120,-160 Z','#ece6d8')+E(155,-185,38,30,'#e8a0a8',3)+E(143,-190,5,7,INK)+E(170,-190,5,7,INK)
       +''.join(E(a,-265,18,15,'#fff',3)+E(a+2,-263,5,4,INK) for a in (118,158))+P('M88,-328 l-38,-20 12,36Z M170,-325 l36,-24 -6,40Z','#e8b8a8')+P('M100,-330 l-6,-34 20,30 M150,-330 l18,-32 2,34','#3a2a2e')+P('M-175,-260 q-35,60 -15,130','none',6))
    return f'<g transform="translate({x},{y}) scale({s_})">{g}</g>'
def eyes_dark(seed,n,t=0,box=(0,60,W,400)):
    r=R(seed); s=''
    for _ in range(n):
        x,y=r.uniform(box[0],box[2]),r.uniform(box[1],box[3])
        if (t*1.3+r.random())%3>.18: s+=E(x-11,y,10,5,'#ff2a4a')+E(x+11,y,10,5,'#ff2a4a')
    return s

# ---------- shells ----------
def interior(wall,floor,floor_line='#000',horizon=520,ceil=None,tiles='planks'):
    s=rect(0,0,W,H,wall,0)+rect(0,horizon,W,H-horizon,floor,0)
    if tiles=='planks':
        s+=''.join(P(f'M{640+i*95},{horizon} L{640+i*190},{H}','none',2,floor_line,.4) for i in range(-8,9))+''.join(P(f'M0,{y} H{W}','none',1.5,floor_line,.3) for y in (horizon+55,horizon+125))
    else:
        s+=''.join(P(f'M{640+i*110},{horizon} L{640+i*260},{H}','none',2,floor_line,.4) for i in range(-8,9))+''.join(P(f'M0,{horizon+k*k*14+k*14} H{W}','none',2,floor_line,.4) for k in range(1,5))
    s+=rect(-5,horizon-18,W+10,18,floor,3)+F(f'M0,{horizon-18}h{W}v18h{-W}Z','#000',.25)
    if ceil: s+=rect(-5,-5,W+10,62,ceil,3)
    return s

# ---------- scenes ----------
def narrator(t,o):
    s=interior(o.get('wall','#77705c'),'#5a3a34',horizon=690)+beam([(215,0),(950,0),(1250,720),(450,720)],o.get('light','#ffe98a'),.92)
    s+=stains(2,3,'#b88820',(280,40,1000,650),.08)+stains(3,3,'#000',(960,0,1280,720),.14)+shelf_cabinet(-40,-10,275,740)+picture(365,22,180,255)+cat_art(365,22)+picture(690,100,228,275)+food_art(690,100)+ticks(4,16,(250,30,1100,650))+speckle(5,220,(0,0,W,H))
    return s,''
def haunted_room(t,o):
    s=interior('#2a2440','#1b1622',horizon=560,ceil='#171424')
    s+=poly([(0,0),(200,150),(200,560),(0,700)],'#1c1830')+poly([(1010,0),(1280,0),(1280,720),(1010,620)],'#17132a')+poly([(200,150),(460,200),(460,560),(200,560)],'#0f0d1c')
    s+=window(760,240,95,230,'#6a5ac8','#35283c',True)+''.join(P(f'M{760+i*24},240 l95,95 M{855-i*24},240 l-95,95','none',5,'#35283c') for i in range(5))
    s+=cupboard(20,180,150,400,'#2c2a30')+table(0,625,295,100,'#4a1c24')+candle(35,625,t)+candle(88,625,t+1)+skull(150,622)+rect(1042,345,125,92,'#b8b4c0')+E(1073,392,12,24,'#8a8696',3)+E(1117,392,12,24,'#8a8696',3)
    s+=cobweb(0,0,170,10)+cobweb(1008,0,150,72)+cobweb(1165,420,130,10)+ticks(7,10)+vignette(.6)
    return s,''
def forest_camp(t,o):
    s=sky('#141a34','#252c4a')+eyes_dark(3,o.get('eyes',0),t)
    s+=''.join(trunk(x,500,w,520,'#2f3552') for x,w in ((110,70),(470,88),(790,75),(1100,120)))
    s+=''.join(bush(x,y,1.5,'#1e2440') for x,y in ((60,330),(330,300),(640,320),(1180,380),(900,360)))+''.join(bush(x,455,1.8,'#232a48') for x in (20,240,480,760,1010,1250))
    s+=''.join(bush(x,10,2.4,'#10142a') for x in (60,300,900,1150))
    s+=F('M0,510 Q640,450 1280,520 V720 H0Z','#8a5a52')+E(370,640,440,85,'#e8925a',0,.75)+speckle(9,150,(0,530,W,H))
    s+=fire(350,665,t)+trunk(1100,700,80,190,'#4a3a50')+ticks(11,14,(0,540,W,710))
    return s,bush(20,740,1.8,'#0c1022')+bush(1270,745,2,'#0c1022')
def village_night(t,o):
    s=sky('#0a2c40','#2b8088')+speckle(1,110,(0,0,W,330),'#fff',.7)
    s+=''.join(pine(x,470,h) for x,h in ((40,230),(100,300),(200,180),(350,260),(1190,330),(1250,240),(1120,200)))
    s+=house(70,440,130,90,'#2a5560','#163038',True)+house(230,445,90,60,'#2a5560','#163038')
    s+=F('M0,450 Q400,420 700,470 T1280,455 V720 H0Z','#3f6a55')+E(120,530,330,75,'#35b8c0')+''.join(P(f'M{x},{y} h{l}','none',3,'#bdf4f0',.7) for x,y,l in ((40,510,90),(180,545,60),(90,575,110)))
    s+=''.join(E(x,y,26,15,'#4a7a80',2) for x,y in ((370,590),(420,560),(330,610),(440,520)))+E(760,575,420,70,'#e8e8a0',0,.35)+house(600,545,430,200,'#3f6a6c','#2a4248',True)
    s+=''.join(E(x+math.sin(t+i)*20,470+i*9,230,24,'#cfeeee',0,.12) for i,x in enumerate((150,560,1000)))+ticks(12,20,(0,560,W,710))
    s+=P('M770,650 L1010,600 M790,690 L1030,640','none',9,'#2a1c1c')+''.join(P(f'M{800+i*38},{644-i*8} l20,40','none',7,'#2a1c1c') for i in range(6))
    return s,''
def classroom(t,o):
    s=interior('#e9e6c6','#9ab884','#3a5a3a',500,tiles='tiles')+rect(-5,-5,W+10,150,'#b0946c',3)+beam([(240,145),(1280,20),(1280,145)],'#e8d8a0',.7)+bricks(1,60,200)+bricks(2,1180,400)
    s+=door(30,135,180,355,'#b8b890',True)+blackboard(340,180,500,210,o.get('words',('2 + 2 = 5',)))+noticeboard(930,160,300,200)+fan(640,75,t)+stains(4,9,'#7a8a50',(0,160,W,480))+ticks(5,18,(220,150,W,480))+speckle(6,200,(0,0,W,500))
    s+=''.join(bench(x,575,.8) for x in (150,520,900))
    return s,''.join(bench(x,760,1.5) for x in (30,800)) if o.get('front',True) else ''
def corridor(t,o):
    s=interior('#cfd09a','#93a878','#2a4a2a',520,tiles='tiles')+stains(1,10,'#6a7a3a',(0,0,W,500))+noticeboard(40,160,250,190)+door(390,90,190,420,'#2a7a80',True)+F('M400,100h170v400h-170Z','#3ab0b0',.45)
    s+=rect(420,40,130,40,'#3a7a3a')+text(485,70,o.get('sign','TOILET'),30,'#fff')+rect(640,300,60,90,'#a8603a')
    s+=''.join(rect(800+i*55,500-(i+1)*48,500,48,'#b8a888',3) for i in range(8))+P('M815,380 L1250,0','none',16,'#6a2a20')+plant(720,540)+ticks(3,20,(0,0,780,500))+bricks(8,690,120)
    return s,''
def toilet(t,o):
    s=interior('#4a5a2e','#4a4230','#000',540,tiles='tiles')+glow(120,0,520,'#c8f050',.55)+poly([(0,0),(230,0),(330,500),(0,720)],'#38481e',3,.55)
    s+=stains(1,22,'#0a1006',(0,0,W,540),.3)+speckle(2,500,(0,0,W,540),'#0a1006',.5)+P('M95,0 V200 q0,25 -25,25 M245,0 L215,500','none',12,'#5a2a20')
    s+=''.join(poly([(820+i*85,250-i*55),(895+i*100,245-i*60),(905+i*110,620+i*30),(825+i*92,575+i*30)],'#1e221c' if i%2 else '#262a22')+E(862+i*92,330-i*20,9,11,'#c8b880',2) for i in range(4))
    s+=''.join(E(60,y,85,44,'#b8b8a8',3)+E(60,y-12,62,22,'#5a5a4a',2) for y in (420,520))+cobweb(330,20,110,30)+cobweb(880,60,90,60)+vignette(.65)
    return s,E(1190,700,150,42,'#14100c')
def living_room(t,o):
    s=interior('#56603e','#b0844c','#5a2a20',490,ceil='#4a4438',tiles='tiles')+F('M0,230 Q640,150 1280,230 V490 H0Z','#6e7448',.6)
    s+=cupboard(25,200,320,295)+E(85,180,38,18,'#8a9a90',3)+E(145,172,18,26,'#b87860',3)+rect(170,160,56,38,'#8a6a40')
    s+=rect(355,292,140,10,'#c8b890')+E(385,275,18,17,'#e8e0d0',3)+E(450,282,36,12,'#e8e0d0',3)+rect(505,245,110,85,'#6a2a1c')+''.join(E(525+i*18,285,15,30,'#e8d8c0',3) for i in range(5))+picture(628,240,55,80)+picture(695,250,55,80)+picture(760,268,55,72)
    s+=table(600,460,260,110,'#5a2a1a')+chair(690,590,'#8a2a20')+fan(690,70,t)+lamp(690,70) +ticks(2,14,(0,80,W,480))+vignette(.35)
    return s,''
def tv_room(t,o):
    s=interior('#8a8498','#8a4a34','#3a1a10',480)+beam([(430,480),(560,330),(900,190),(1280,150),(1280,480)],'#e8ecf0',.5)+F('M900,0 H1280 V200 Q1050,120 900,0Z','#a82858',.45)
    s+=''.join(rect(x,y,w,h,'#4a4a66',0,.28) for x,y,w,h in ((180,160,110,310),(300,190,80,100),(560,0,150,150)))+calendar(962,28)+rect(1075,100,45,104,'#a8501c')+rug(690,625,560,130)
    s+=rect(1170,0,130,470,'#6a2c1e',4)+clock(1232,35,36)+E(1232,230,48,105,'#3a140e',8)+P(f'M1232,140 L{1232+25*math.sin(t*3)},270','none',5,'#d8a840')+E(1232+25*math.sin(t*3),270,20,20,'#d8a840',3)
    s+=tv(195,325,o.get('news',('BREAKING','NEWS !')))+ticks(8,16,(0,0,W,470))+stains(9,7,'#2a2a50',(0,0,W,470))
    return s,table(520,585,500,95)+E(700,570,38,20,'#f4f0ea',3)
def bedroom(t,o):
    s=interior('#3a4474','#2a2440','#000',550)+lamp(230,250,'#c060ff')+rect(225,290,10,200,'#2a1a30',0)+cupboard(160,470,140,85,'#4a2a50')+picture(430,190,100,110,'#8ab8c8','#3a2a50')+door(930,130,190,420,'#3a1c40')
    s+=bed(30,620,520)+ticks(1,10)+vignette(.55)
    return s,''
def study_room(t,o):
    s=interior('#a8b45a','#8a7a40','#3a2a10',540,tiles='tiles')+window(20,30,200,420,'#2a8a98','#2a5a50')+shelf_cabinet(250,20,190,520,'#2a5a30')+bunk(560,540)+picture(470,120,70,95,'#b84a5a','#4a2a40')+picture(1010,40,110,80)+stains(2,9,'#5a6a20',(0,0,W,520))+ticks(3,16,(440,0,W,520))
    return s,table(230,600,820,160,'#2a6a78')+books(880,586,6)+books(950,590,4)+rect(300,540,62,58,'#c88a30')+''.join(P(f'M{310+i*11},540 l{-6+i*4},-34','none',6,'#3a5a9a') for i in range(5))+P('M520,590 Q580,545 640,575 Q700,545 760,590 L750,600 Q700,575 640,595 Q580,575 530,600Z','#f4f0e4')
def street(t,o):
    s=sky('#bfe2fa','#eef8ff')+''.join(bush(x,110,1.3,'#d0b860',True) for x in (175,705))
    s+=block(-30,480,180,310,'#9a5a68',3,2)+block(40,460,170,270,'#b89080',2,2)+block(210,490,250,420,'#9a7098',3,3)+block(470,470,330,330,'#d08078',2,3)+block(790,480,240,400,'#c0a0b8',4,3)+block(1030,450,70,220,'#88b0a0',3,1)+block(1150,640,200,470,'#c8a868',2,2)
    s+=F('M0,400 L470,500 H800 L1280,520 V720 H0Z','#b88090')+road(470)+poly([(0,395),(360,495),(330,515),(0,420)],'#e0d0d8',2)+poly([(1090,440),(1280,660),(1280,720),(1210,720),(1060,455)],'#e0d0d8',2)+rect(262,315,100,52,'#e8e0c0')+E(322,340,19,19,'#777',3)+speckle(3,260,(0,480,W,H))+ticks(4,20)
    if o.get('truck',False): s+=truck(330+((t*180)%500 if o.get('moving') else 0),660,t)
    return s,''
def city_curve(t,o):
    s=sky('#72d6f4','#f4fcff')+glow(700,180,190,'#fffbe0',1)+E(700,180,102,92,'#fffbe8')
    s+=''.join(block(x,520,w,h,c,3,2,False) for x,w,h,c in ((100,90,250,'#d8c0d8'),(230,90,270,'#e8c8d8'),(440,90,190,'#c8c0d8'),(530,80,230,'#c0909c'),(1010,100,310,'#c8c4d0'),(1140,110,300,'#a87880')))
    r=R(4)
    for cx,cy,rad,a0 in ((60,1000,550,-105),(1400,1010,560,-150)):
        for i in range(7):
            a=math.radians(a0+i*13); x,y=cx+rad*math.cos(a),cy+rad*math.sin(a)
            s+=f'<g transform="rotate({math.degrees(a)+90:.0f} {x:.0f} {y:.0f})">'+block(x-55,y+8,r.uniform(90,125),r.uniform(130,240),r.choice(('#b83868','#e89058','#f0c070','#a04858','#9868a0')),3,3)+'</g>'
        s+=E(cx,cy,rad,rad,'#33202e',4)+f'<circle cx="{cx}" cy="{cy}" r="{rad-60}" fill="none" stroke="#e8b860" stroke-width="13" stroke-dasharray="80 75" stroke-dashoffset="{-t*120:.0f}"/>'
    s+=poly([(600,575),(800,540),(900,720),(520,720)],'#7a6a78',2)+P('M690,575 V420 M660,432 H720 M665,450 H715','none',7,'#4a4a30')+P('M690,440 Q850,470 960,400 M690,440 Q610,500 560,560','none',2)
    return s,''
def school_night(t,o):
    s=sky('#14243c','#4a7a9a')+''.join(cloud(x,y,s_,'#1c2a48') for x,y,s_ in ((160,60,2.2),(520,10,1.7),(1010,50,2.4),(1230,110,1.6)))
    s+=poly([(0,370),(90,400),(80,720),(0,720)],'#2a2c38')+poly([(1125,380),(1280,210),(1280,560),(1130,545)],'#4a4c54')+poly([(1055,380),(1130,380),(1135,545),(1055,540)],'#55575e')
    s+=rect(748,95,80,95,'#2a2a68')+P('M818,95 v95 M842,100 v90','none',4)+''.join(P(f'M818,{105+i*18} h24','none',3) for i in range(5))
    body='#a8a8a0'
    s+=poly([(205,385),(390,305),(440,335),(505,320),(505,600),(215,640)],body)+poly([(505,245),(825,190),(1015,240),(1010,305),(1055,325),(1070,540),(505,580)],body)
    s+=''.join(P(d,'none',16,'#2f4a34') for d in ('M200,378 L392,292 L440,325 L503,312','M497,240 L825,184 L1022,240','M845,295 L1060,320'))
    s+=poly([(535,365),(808,320),(765,425),(595,450)],'#5a6660')+poly([(595,450),(765,425),(775,550),(598,568)],'#6a6e68')+rect(660,485,60,72,'#6a5a38')
    s+=rect(532,248,262,62,'#8a5a40',4)+text(663,290,o.get('sign','SARKARI SCHOOL'),31,'#dce8f0',-9)
    s+=''.join(window(x,y,w,h,'#2a3a44','#4a5258') for x,y,w,h in ((228,522,48,70),(325,492,46,70),(455,368,48,55),(458,488,44,40),(880,362,58,72),(985,370,55,70)))
    s+=F('M0,720 L215,630 L1070,535 L1280,545 V720Z','#2c3a30')+poly([(585,570),(835,545),(1035,720),(350,720)],'#7a7a84',2)+''.join(P(f'M{585-i*47},{570+i*30} L{835+i*40},{545+i*35}','none',2) for i in range(1,5))+P('M660,562 L550,720 M740,555 L800,720','none',2)
    s+=''.join(bush(x,y,.9,'#24402c') for x,y in ((250,645),(400,590),(980,540),(1090,530)))+P('M0,360 Q60,250 40,160 M30,250 Q140,190 210,0 M110,200 Q180,170 212,90 M40,160 L0,60','none',20,'#0e0e1a')
    s+=bricks(1,860,230)+bricks(2,520,265)+bricks(3,1000,480)+stains(4,14,'#3a3a30',(210,300,1060,580))+F('M0,0H1280V720H0Z','#102048',.28)+vignette(.5)
    return s,''
def forest_eyes(t,o):
    s=rect(0,0,W,H,'#0a160e',0)+''.join(trunk(x,470,w,520,'#1e2a24') for x,w in ((60,60),(190,45),(310,80),(880,55),(1000,75),(1150,50),(1240,60)))
    s+=poly([(330,500),(520,400),(560,-20),(780,-20),(820,400),(1000,500)],'#24362a',2)+eyes_dark(8,16,t,(20,60,330,360))+eyes_dark(9,14,t,(900,60,1260,360))
    s+=''.join(beam([(1280,i*75),(1280,i*75+40),(330+i*90,520),(250+i*90,520)],'#e8f4c0',.15) for i in range(3))
    s+=F('M0,450 Q640,420 1280,450 V720 H0Z','#1c3a14')+E(640,560,430,100,'#6a8a2a',0,.6)+speckle(2,140,(290,500,1000,620),'#f4e060',.9)+''.join(P(f'M{x},{470+x%37} l8,-26 6,24 8,-18','none',2) for x in range(10,1270,23))+vignette(.6)
    return s,''
def heaven(t,o):
    s=sky('#a8d8f8','#fbe8e0')+''.join(cloud(x+math.sin(t*.4+i)*14,y,s_,c) for i,(x,y,s_,c) in enumerate(((150,130,1.4,'#fff'),(1050,200,2.2,'#f8c8a8'),(620,80,.8,'#fbe898'),(1150,430,1.8,'#c8d8f8'),(300,380,1.6,'#f8d8d0'),(820,330,1.3,'#fff'))))
    s+=''.join(poly([(150+i*75,720-i*42),(560+i*62,720-i*42),(556+i*62,702-i*42),(168+i*75,702-i*42)],'#f8dc98',2)+poly([(150+i*75,740-i*42),(560+i*62,740-i*42),(560+i*62,720-i*42),(150+i*75,720-i*42)],'#e8a858',2) for i in range(9))
    for x,h in ((195,480),(390,300)):
        s+=rect(x,560-h,108,h,'#f8b8d0',3)+rect(x+22,590-h,62,h-60,'#fbd8b0',2)+rect(x-8,540-h,124,24,'#f8c860')+E(x+54,500-h,44,52,'#f8d060',3)+P(f'M{x+54},{600-h} q-30,60 0,120 q30,60 0,120','none',7,'#e8b040')
    s+=''.join(beam([(x,0),(x+90,0),(x-260,720),(x-350,720)],'#fff',.2) for x in (500,900,1350))
    return s,cloud(80,660,2.3,'#9ab0ec')+cloud(1230,690,2.6,'#a8b8f0')
def hell(t,o):
    s=sky('#2a0a24','#8a1a3a')+poly([(330,560),(640,330),(720,360),(820,300),(1090,560)],'#4a0e2a',0)
    s+=poly([(15,185),(75,180),(400,310),(410,340),(330,345),(300,390),(270,330),(230,355),(215,300),(150,295),(130,420),(100,290),(40,230)],'#5a2a5a')+rect(70,330,70,250,'#3a0c28',0)
    r=R(5)
    for base,col in ((540,'#5a0a24'),(640,'#8a0a30')):
        pts=[(0,H),(0,base-120)]
        for x in range(60,1300,85): pts+=[(x,base-r.uniform(20,190) if (x<380 or x>880) else base-r.uniform(0,35)),(x+42,base)]
        s+=poly(pts+[(W,H)],col,2)
        s+=''.join(P(f'M{x},{base-70} l12,30 -8,25 16,35 -6,30','none',6,'#ff9a20') for x in (100,250,940,1210))
    s+=F('M180,720 Q420,590 640,610 T1140,720Z','#e8341c')+F('M330,700 q120,-60 240,-40 t250,45Z','#ffb030',.8)+glow(640,660,520,'#ff6020',.35)
    s+=''.join(E(200+i*97%900,640-((t*60+i*53)%420),3+i%3,3+i%3,'#ffb040',0,.85) for i in range(28))+vignette(.55)
    return s,''
def office(t,o):
    s=rect(0,0,W,H,'#d0b8bc',0)+poly([(0,0),(1280,0),(1205,150),(510,150)],'#8a5a68')+''.join(P(f'M{510+i*116},150 L{i*214},0','none',2) for i in range(7))+P('M140,45 H1262 M330,98 H1232','none',2)
    s+=poly([(0,0),(510,150),(510,520),(0,660)],'#c4aaae')+poly([(1205,150),(1280,0),(1280,660),(1205,520)],'#b89ca4')+F('M0,70 L410,250 L190,470 L0,470Z','#e8d8d8',.55)+poly([(0,660),(510,520),(1205,520),(1280,660),(1280,720),(0,720)],'#c88aa4')
    s+=door(480,190,240,350,'#8a727e')+P('M600,190 v350')+rect(735,190,200,170,'#e8dcd8')+P('M722,60 v110 M934,60 v110','none',7)+rect(700,165,260,18,'#7a3a40')+glow(830,190,230,'#fff',.55)
    s+=poly([(478,612),(620,560),(960,580),(900,640)],'#5a78b0',2)+rect(570,465,320,120,'#e8d0c0')+rect(562,462,336,22,'#c8a898')+books(600,462,3)+rect(90,500,335,160,'#a08060')+rect(90,485,345,22,'#b89870')+rect(200,520,100,128,'#b89a70')+rect(320,510,100,128,'#b89a70')+books(170,484,2)+rect(980,465,190,100,'#8a7268')+picture(1045,400,60,70)+ticks(1,18)
    return s,''
def farm(t,o):
    s=sky('#70c8d0','#f4fce0')+cloud(600,175,2.2,'#eefcf0')+cloud(80,20,1.4,'#f8fff8')
    s+=''.join(bush(x,y,1.5,'#a8c494') for x,y in ((40,360),(200,410),(560,440),(700,430),(840,440),(1150,400),(1240,340),(960,455)))+F('M0,470 Q640,455 1280,465 V720 H0Z','#e8a81c')+F('M0,590 Q640,540 1280,600 V720 H0Z','#d88c10',.6)
    s+=''.join(P(f'M{x},495 V428','none',13,'#6a3420')+P(f'M{x},495 l48,24','none',7,'#000',.25) for x in (765,902,1035,1172))+P('M760,442 Q980,430 1280,442 M0,458 H90','none',6,'#e8c890')+speckle(1,300,(0,490,W,H),'#8a5a10',.35)+ticks(2,26,(0,520,W,710),.35)
    if o.get('cow',False): s+=cow(300,650,1.15)
    return s,''
def kitchen(t,o):
    s=interior('#c8c878','#8a6a44','#3a2a10',600,tiles='tiles')+window(30,70,190,250,'#e8f8f0','#b8a878',bars=True)+stains(1,14,'#5a7a5a',(240,60,1000,500),.2)
    s+=rect(420,455,880,180,'#a8b0a8')+rect(410,440,900,24,'#d8d4c0')+''.join(rect(450+i*170,490,140,130,'#889888') for i in range(5))+rect(920,40,340,250,'#e8d890')+''.join(rect(940+i*70,190-i%2*30,54,95+i%2*30,c) for i,c in enumerate(('#c84a3a','#e8b830','#5a8ab0','#d8d0c0')))
    s+=E(640,445,115,36,'#34343c',4)+E(640,435,92,18,'#6a9a3a',2)+P(f'M{615+20*math.sin(t*5)},435 L560,300','none',9,'#8a6a40')+''.join(P(f'M{600+i*40},400 q{20*math.sin(t*3+i)},-40 0,-80','none',7,'#fff',.35) for i in range(3))+rect(1100,370,55,75,'#c86a30')+rect(1170,390,45,55,'#8a2a2a')+rect(60,520,190,20,'#8a3a24')
    return s,''

SCENES=dict(narrator=narrator,haunted_room=haunted_room,forest_camp=forest_camp,village_night=village_night,classroom=classroom,corridor=corridor,toilet=toilet,
  living_room=living_room,tv_room=tv_room,bedroom=bedroom,study_room=study_room,kitchen=kitchen,street=street,city_curve=city_curve,school_night=school_night,forest_eyes=forest_eyes,heaven=heaven,hell=hell,office=office,farm=farm)

def speedburst(t,o):
    r=R(int(t*12)); s=rect(0,0,W,H,o.get('color','#e89028'),0)
    for a in range(0,360,5):
        an=math.radians(a+r.uniform(-2,2)); d=math.radians(r.uniform(.6,1.8)); k=r.uniform(270,470)
        s+=F(f'M{640+k*math.cos(an):.0f},{360+k*math.sin(an):.0f} L{640+900*math.cos(an-d):.0f},{360+900*math.sin(an-d):.0f} L{640+900*math.cos(an+d):.0f},{360+900*math.sin(an+d):.0f}Z','#7a3208')
    return s,''
def flat(t,o): return rect(0,0,W,H,o.get('color','#f0b0b8'),0)+F('M0,520 Q640,480 1280,520 V720 H0Z','#000',.12),''
def title_card(t,o):
    lines=o.get('lines',('TO BE','CONTINUED..'))
    return rect(0,0,W,H,'#000',0)+''.join(text(640,330+i*100,m,92,'#eee') for i,m in enumerate(lines))+speckle(3,500,(300,240,980,460),'#000',.8),''
SCENES.update(speedburst=speedburst,flat=flat,title_card=title_card)

def scene(name,t=0,**o):
    """Returns (back, front) SVG strings. Draw characters between them."""
    return SCENES[name](t,o)
def compose(body,zoom=1,cx=640,cy=360,i='p'):
    """Full 1280x720 SVG with camera (zoom toward cx,cy) and paper grain over everything."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
      f'<filter id="{i}" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="2" seed="4"/>'
      '<feColorMatrix values="0 0 0 0 .5  0 0 0 0 .5  0 0 0 0 .5  .9 0 0 0 0"/></filter>'
      f'<g transform="translate({cx},{cy}) scale({zoom}) translate({-cx},{-cy})">{body}</g>'
      f'<rect width="{W}" height="{H}" filter="url(#{i})" opacity=".28" style="mix-blend-mode:overlay"/></svg>')

if __name__=='__main__':
    from playwright.sync_api import sync_playwright
    mode,out=sys.argv[1],sys.argv[2]
    with sync_playwright() as pw:
        br=pw.chromium.launch(); pg=br.new_page(viewport={'width':W,'height':H})
        def shot(n,path=None):
            b,f=scene(n,1.2); pg.set_content('<body style="margin:0">'+compose(b+f)); return pg.screenshot(path=path)
        if mode=='one': shot(sys.argv[3],out)
        else:
            import io
            from PIL import Image, ImageDraw
            names=list(SCENES); sheet=Image.new('RGB',(1280,270*math.ceil(len(names)/3)),'white'); d=ImageDraw.Draw(sheet)
            sheet=Image.new('RGB',(1440,294*math.ceil(len(names)/3)),'#111'); d=ImageDraw.Draw(sheet)
            for k,n in enumerate(names):
                x,y=(k%3)*480,(k//3)*294
                sheet.paste(Image.open(io.BytesIO(shot(n))).resize((480,270)),(x,y)); d.text((x+8,y+276),n,fill='#ff0')
            sheet.save(out)
        br.close()
