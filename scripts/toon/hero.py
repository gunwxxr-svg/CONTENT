#!/usr/bin/env python3
"""MAIN CHARACTER (red curly hair). Usage:
 hero.py sheet out.png | hero.py pose out.png POSE EXPR MOUTH | hero.py demo out.mp4 [voice.wav]
Coordinates are traced on a 1280x720 reference frame; hero() moves the origin to the feet."""
import sys, math, subprocess, json
from playwright.sync_api import sync_playwright
from rig import mouths, snap, bg_room, speedlines

INK='#120508'; LW=4
HAIR='#6d0412'; HAIR_D='#540013'; SKIN='#f9ccd1'; SKIN_D='#b77788'
WHITE='#ffffff'; WHITE_D='#a88a9a'; RED='#bc3a68'; RED_D='#701943'
PANT='#4959b1'; PANT_D='#343f85'; MOUTH='#2a0308'; TONGUE='#c4285a'

def P(d,fill='none',w=LW,stroke=INK):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
def F(d,fill): return f'<path d="{d}" fill="{fill}"/>'
def E(x,y,rx,ry,fill,w=LW,rot=0):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" transform="rotate({rot} {x} {y})" fill="{fill}" stroke="{INK}" stroke-width="{w}"/>'
def clip(i,d,inner): return f'<clipPath id="{i}"><path d="{d}"/></clipPath><g clip-path="url(#{i})">{inner}</g>'

HAIR_OUT=('M775,415 C745,418 728,400 738,385 C712,380 708,350 728,338 C735,328 746,325 748,322 C736,300 744,268 768,258 C778,248 790,250 794,248 '
 'C786,208 815,176 856,178 C864,152 900,142 918,152 C925,136 958,136 978,158 C988,134 1010,130 1032,136 C1068,142 1092,170 1092,206 '
 'C1124,206 1152,240 1146,272 C1166,294 1164,322 1148,332 C1158,352 1150,388 1126,392 C1124,416 1096,420 1085,412 L1040,420 L850,420 Z')
JAW={'scream':68,'A':14,'O':16,'grin':12,'E':6,'grit':3}
def face_path(d=0):
    """Face outline; d = jaw drop in px, so no mouth can cross the chin."""
    return (f'M806,330 C792,390 788,{440+d*.4} 808,{462+d*.8} C830,{486+d} 872,{492+d} 920,{490+d} C975,{490+d} 1030,{480+d} 1062,{455+d*.8} C1096,{428+d*.4} 1094,390 1082,345 '
     'C1070,310 1060,305 1040,300 C1010,275 985,270 975,255 C968,268 968,285 952,268 C950,285 935,295 925,275 C915,295 900,295 888,283 C875,292 850,295 822,305 Z')

def hair_back(): 
    return P(HAIR_OUT,HAIR)+clip('hb',HAIR_OUT,F('M1092,190 C1108,260 1105,340 1070,420 L1200,430 L1200,190Z',HAIR_D))
def hair_detail():
    return (P('M748,322 q10,10 24,8 M794,248 q-4,12 2,22 M856,178 q-6,10 -4,20 M1092,206 q-2,14 -12,20 M1146,272 q-8,12 -20,14 M1148,332 q-12,6 -22,0','none',3)
      +P('M986,215 q-22,30 -14,45','none',3))

def ear(x,y,flip=1):
    return (f'<g transform="translate({x},{y}) scale({flip},1)">'+E(0,0,19,25,SKIN)+P('M6,-12 C-10,-16 -14,6 -4,12 M-7,-2 q10,-2 8,9')+'</g>')

# ---------- EYES / BROWS ----------
# style: (kind, pupil)  brows: (left(x,y,angle), right, thick)
def eyes(expr,look,blink):
    expr={'shock':'surprised','sly':'evil'}.get(expr,expr)
    lx,ly=look
    if blink or expr=='smug':
        return (P('M815,345 Q875,362 938,338')+P('M945,338 Q1002,358 1060,335')+P('M830,362 q14,6 28,3 M1015,358 q14,0 24,-7','none',3))
    geo={'normal':[(875,337,56,31,-6),(1002,335,57,39,-12)],
         'surprised':[(873,340,62,39,-8),(1003,333,62,50,-14)],
         'angry':[(872,338,52,28,18),(1004,328,52,34,-24)],
         'evil':[(870,345,58,30,16),(1000,315,56,40,-34)],
         'talk':[(874,345,62,21,-3),(1005,343,62,24,2)],
         'scared':[(868,335,52,47,0),(1000,330,52,48,0)],
         'bored':[(875,345,56,22,-3),(1002,340,57,24,-4)],
         'sad':[(873,342,54,30,-14),(1002,338,54,32,10)],'cry':[(873,342,56,24,-14),(1002,338,56,26,10)],
         'happy':[(875,338,56,33,-6),(1002,334,57,38,-10)],'sleepy':[(875,348,56,13,0),(1002,345,57,14,0)],
         'rage':[(868,335,56,28,14),(1002,325,52,32,-18)]}[expr]
    s=''
    for i,(x,y,rx,ry,r) in enumerate(geo):
        s+=E(x,y,rx,ry,WHITE,LW,r)
        px,py=x+lx*rx*.45+(6 if i==0 else -6),y+ly*ry*.45
        if expr=='rage':
            s+=E(px,py,21,20,'#e31b23',3)+E(px,py,7,7,INK,1)
        elif expr in ('talk','evil'):
            s+=E(px,py,17 if expr=='talk' else 22,5 if expr=='talk' else 8,WHITE if expr=='talk' else INK,4,-20 if expr=='evil' else 0)
        elif expr in ('scared','bored'): s+=E(px,py,8,6,INK,1)
        else: s+=E(px,py,13,6,WHITE,4)
    if expr=='cry': s+=''.join(P(f'M{x},368 q-14,40 2,58 q22,-6 -2,-58Z','#9fdcff',3) for x in (850,1035))
    s+=P('M826,372 q12,10 30,9 M838,384 q8,4 18,3 M1045,370 q-10,10 -28,11 M1040,384 q-8,4 -18,4','none',2.5)
    return s

def brows(expr):
    expr={'shock':'surprised','sly':'evil'}.get(expr,expr)
    L,R,h={'normal':((876,281,-20),(1003,271,4),10),'surprised':((870,268,-22),(1005,255,8),11),
      'angry':((868,295,24),(1000,285,-24),7),'evil':((872,288,38),(985,268,-55),5),'talk':((866,305,4),(1010,298,6),3),
      'scared':((850,272,-22),(1015,265,-6),9),'bored':((872,298,-4),(1005,292,4),8),'rage':((868,290,28),(1000,280,-28),4),
      'smug':((868,295,-2),(1005,285,3),7),'sad':((872,292,-24),(1003,285,24),6),
      'cry':((872,285,-28),(1003,278,28),6),'happy':((872,272,-12),(1005,262,8),9),'sleepy':((874,308,0),(1002,304,0),7)}[expr]
    s=''.join(E(x,y,32,h,INK,1,a) for x,y,a in (L,R))
    if expr in ('angry','evil','rage'): s+=P('M932,300 l8,14 M946,298 l-2,16','none',3)
    else: s+=P('M938,290 q6,6 6,16 M928,294 l4,10','none',2.5)
    return s

# ---------- MOUTHS ----------
def bez(c,t): return tuple((1-t)**3*c[0][i]+3*(1-t)**2*t*c[1][i]+3*(1-t)*t*t*c[2][i]+t**3*c[3][i] for i in (0,1))
def teeth(c,h,n,up=1):
    """Row of n rounded teeth hanging from lip curve c (4 bezier points). Call inside clip()."""
    pts=[bez(c,i/n) for i in range(n+1)]
    d=f'M{pts[0][0]},{pts[0][1]-30*up} L{pts[0][0]},{pts[0][1]+h*.45*up} '
    for (x0,y0),(x1,y1) in zip(pts,pts[1:]): d+=f'Q{(x0+x1)/2},{(y0+y1)/2+h*1.35*up} {x1},{y1+h*.45*up} '
    return P(d+f'L{pts[-1][0]},{pts[-1][1]-30*up}Z',WHITE,3)

def open_mouth(i,top,rest,tongue,th,n,bottom=None):
    d=f'M{top[0][0]},{top[0][1]} C{top[1][0]},{top[1][1]} {top[2][0]},{top[2][1]} {top[3][0]},{top[3][1]} {rest}Z'
    inner=tongue+teeth(top,th,n)+(teeth(bottom,th,n,-1) if bottom else '')
    return P(d,MOUTH)+clip(i,d,inner)+P(d)

def mouth(m):
    if m=='rest': return P('M893,386 Q932,377 972,387')
    if m=='M': return P('M905,388 Q932,384 962,389','none',5)
    if m=='o': return E(942,420,11,14,HAIR_D,LW,15)
    if m=='O': return E(938,424,26,34,MOUTH)+F('M922,444 q16,-18 32,0 q-16,18 -32,0',TONGUE)
    if m=='E': return open_mouth('mE',[(895,398),(915,386),(960,386),(986,396)],'C990,425 960,446 930,444 C900,444 885,420 895,398',E(955,446,40,20,TONGUE,0),10,5)
    if m=='A': return open_mouth('mA',[(890,398),(915,384),(965,384),(990,396)],'C1002,445 962,478 928,476 C892,472 875,430 890,398',E(955,478,44,26,TONGUE,0),12,5)
    if m=='sad': return P('M895,400 Q932,372 972,402')
    if m=='smile': return P('M888,380 Q932,420 978,378')+P('M882,376 l12,8 M984,374 l-12,8','none',3)
    if m=='smirk': return P('M890,392 Q935,405 975,375')+P('M970,368 q10,4 10,14','none',3)
    if m=='grin':
        return (open_mouth('mg',[(872,400),(915,418),(968,412),(1008,384)],'C1008,440 978,468 938,470 C900,470 874,440 872,400',E(955,474,46,26,TONGUE,0),14,7)
                +P('M864,398 q8,-2 14,6 M1000,377 q10,0 14,12','none',3))
    if m=='grit':
        d='M878,392 Q935,378 992,390 Q1002,418 978,424 Q935,430 890,422 Q870,416 878,392Z'
        return P(d,WHITE)+clip('mt',d,P('M860,406 Q935,398 1010,403 M908,370 v70 M937,370 v70 M966,370 v70','none',3))+P(d)
    if m=='scream':
        return open_mouth('ms',[(850,385),(895,366),(975,366),(1015,382)],'C1040,470 1010,540 935,544 C860,540 830,470 850,385',
            P('M850,520 C860,440 920,400 990,415 C1010,450 960,440 955,470 C950,505 960,540 940,550 L860,550Z','#8c1a10'),20,5,[(860,532),(895,546),(975,546),(1008,524)])
    raise ValueError(m)

# ---------- HANDS / ARMS ----------
# Finger rig. Order: thumb, index, middle, little. 1 = straight, 0 = folded, in between = half bent.
# base x, base y, angle (deg, 0 = up), length, width
FINGERS=((-20,-16,-62,32,19),(-15,-34,-17,42,17),(3,-37,3,45,17),(20,-31,24,37,16))
HANDS={'open':(1,1,1,1),'fist':(0,0,0,0),'point':(0,1,0,0),'thumb':(1,0,0,0),'two':(0,1,1,0),'gun':(1,1,0,0),
       'little':(0,0,0,1),'three':(0,1,1,1),'relaxed':(.6,.6,.5,.4)}
def hand(x,y,a,kind,mirror=1,skin=SKIN):
    """kind = preset name or (thumb,index,middle,little)."""
    f=HANDS[kind] if isinstance(kind,str) else kind
    shapes=[('M-13,2 L-11,-22 L13,-22 L12,2',26)]; folds=''
    for (bx,by,ang,ln,w),v in zip(FINGERS,f):
        r=math.radians(ang); l=4+(ln-4)*v
        shapes.append((f'M{bx},{by} L{bx+l*math.sin(r):.1f},{by-l*math.cos(r):.1f}',w))
        if v<.3: folds+=f'M{bx-7},{by+3} q7,8 14,0 '
    s=''.join(P(d,'none',w+2*LW) for d,w in shapes)+''.join(P(d,'none',w,skin) for d,w in shapes)
    s+=f'<ellipse cx="0" cy="-22" rx="22" ry="19" fill="{skin}"/>'+(P(folds,'none',3) if folds else '')
    return f'<g transform="translate({x},{y}) rotate({a}) scale({mirror},1)">{s}</g>'

def limb(d,color,t): return P(d,'none',t+2*LW)+P(d,'none',t,color)
def qpt(a,b,c,t): return tuple((1-t)**2*a[i]+2*(1-t)*t*b[i]+t*t*c[i] for i in (0,1))

def seg(S,El,W,t0,t1):
    """Exact piece t0..t1 of the arm curve, so sleeve and cuff always follow the arm."""
    a,c=qpt(S,El,W,t0),qpt(S,El,W,t1)
    k=[(1-t0)*(1-t1)*S[i]+(t0*(1-t1)+t1*(1-t0))*El[i]+t0*t1*W[i] for i in (0,1)]
    return f'M{a[0]:.1f},{a[1]:.1f} Q{k[0]:.1f},{k[1]:.1f} {c[0]:.1f},{c[1]:.1f}'

def joined(S,side,outline,k=1.0):
    """Hides the outline around the shoulder, on the body side, so the arm grows out of the torso."""
    cx,cy=S[0]-side*14*k,S[1]+8*k
    i=f'sj{int(cx*10)}_{int(cy*10)}'
    return (f'<mask id="{i}" maskUnits="userSpaceOnUse" x="-5000" y="-5000" width="10000" height="10000">'
            f'<path d="M-5000,-5000 H5000 V5000 H-5000Z" fill="#fff"/><circle cx="{cx}" cy="{cy}" r="{42*k}" fill="#000"/></mask>'
            f'<g mask="url(#{i})">{outline}</g>')

def flat(d,color,t,cap='round'):
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{t}" stroke-linecap="{cap}" stroke-linejoin="round"/>'

def arm(S,El,W,kind,ha,mir,skin=SKIN,sleeve=WHITE,sleeve_d=WHITE_D,cuff=RED,cuff_d=RED_D,reach=.38,hsize=1.0,k=1.0,side=None,shade=None):
    if side is None: side=1 if S[0]>945 else -1
    if shade is None: shade=side>0
    aw,sw=48*k,58*k
    bare=sleeve==skin
    whole=seg(S,El,W,0,1); top=seg(S,El,W,0,reach)
    col=sleeve_d if shade else sleeve
    # 1) all outlines first, 2) all fills after: the parts merge into one shape
    ball=lambda r,c:f'<circle cx="{S[0]}" cy="{S[1]}" r="{r}" fill="{c}"/>'
    out=flat(whole,INK,aw+2*LW)+('' if bare else flat(top,INK,sw+2*LW,'butt')+ball(sw/2+LW,INK))
    s=joined(S,side,out,k)+flat(whole,skin,aw)
    if not bare:
        s+=flat(top,col,sw,'butt')+ball(sw/2,col)
        s+=flat(seg(S,El,W,reach-.09,reach+.02),INK,sw+2*LW,'butt')+flat(seg(S,El,W,reach-.07,reach),cuff_d if shade else cuff,sw,'butt')
    s+=f'<g transform="translate({W[0]},{W[1]}) scale({hsize})">{hand(0,0,ha,kind,mir,skin)}</g>'
    return s+flat(seg(S,El,W,.82,1),skin,min(aw-8,40*hsize+6),'butt')   # wipes the line across the wrist

def foot(leg,shape,col,t,fill):
    """Leg and foot as one outline: no line across the ankle."""
    return flat(leg,INK,t+2*LW)+shape(2*LW,'none')+flat(leg,col,t)+shape(0,fill)

def reach_to(S,W,side,a=130,b=125):
    """Two-bone IK: elbow control point for a wrist target. side=-1 left, 1 right."""
    dx,dy=W[0]-S[0],W[1]-S[1]; d=max(1,min(math.hypot(dx,dy),a+b-.1))
    t=math.atan2(dy,dx)-side*-math.acos(max(-1,min(1,(a*a+d*d-b*b)/(2*a*d))))
    return (S[0]+a*math.cos(t),S[1]+a*math.sin(t))

# pose: ((shoulder,elbow,wrist,hand,handAngle,mirror) left, right)
POSES={
 'idle':(((840,525),(790,610),(792,690),'fist',185,1),((1050,525),(1100,610),(1098,690),'fist',175,-1)),
 'raise':(((835,540),(735,680),(765,525),'open',-8,1),((1055,540),(1170,690),(1140,590),'open',12,-1)),
 'reach':(((845,535),(760,570),(660,585),'open',-80,1),((1050,545),(990,620),(870,625),'open',-72,1)),
 'explain':(((840,535),(760,700),(800,610),'thumb',5,1),((1055,535),(1140,690),(1075,615),'thumb',-5,-1)),
 'hips':(((840,520),(700,600),(825,665),'fist',115,1),((1050,520),(1190,600),(1065,665),'fist',-115,-1)),
 'scheme':(((840,530),(770,680),(880,590),'point',55,1),((1052,540),(1040,710),(915,610),'fist',-55,-1)),
 'teach':(((840,530),(770,640),(700,580),'fist',-55,1),((1050,525),(1100,610),(1098,690),'fist',175,-1)),
 'panic':(((840,540),(690,640),(775,460),'open',15,1),((1055,540),(1200,640),(1110,460),'open',-15,-1)),
 'up':(((840,535),(680,500),(715,345),'open',8,1),((1055,535),(1210,500),(1175,345),'open',-8,-1)),
}

BODY='M845,478 C815,488 808,520 828,560 C822,610 814,660 810,718 L1078,718 C1072,650 1066,600 1062,560 C1085,525 1068,490 1040,478 C990,462 895,462 845,478Z'
SHADE_X='M1012,440 C1020,560 1018,650 1024,900 L1250,900 L1250,440Z'

def torso():
    s=P(BODY,WHITE)+clip('bd',BODY,
        F('M780,590 Q945,612 1100,584 L1100,662 Q945,690 780,668Z',RED)+F(SHADE_X,WHITE_D)
        +clip('sh',SHADE_X,F('M780,590 Q945,612 1100,584 L1100,662 Q945,690 780,668Z',RED_D)))+P(BODY)
    s+=P('M892,488 C898,520 975,522 984,486 Z',SKIN_D)+P('M884,486 C892,534 980,536 992,484','none',14)+P('M884,486 C892,534 980,536 992,484','none',7,RED)
    return s+P('M838,540 l10,28 M1045,535 l10,45','none',3)

def legs(footL=(0,0),footR=(0,0),drop=0):
    s=''
    for k,(dx,dy) in ((-1,footL),(1,footR)):
        x=945+k*62
        d='M-18,836 C-24,872 10,874 44,870 C54,848 24,838 20,834Z'; g=f'<g transform="translate({x+dx},{dy}) scale({k},1)">'
        s+=foot(f'M{x},{760+drop} Q{x+dx*.5+k*(max(0,-dy)*.7+drop*.9)},{801+dy*.5+drop*.5} {x+k*4+dx},{842+dy}',lambda w,f:g+P(d,f,w)+'</g>',SKIN,38,SKIN)
        s+=g+P('M32,868 q4,-8 0,-14','none',3)+'</g>'
    pant='M814,712 L1076,712 C1082,750 1086,775 1086,792 L962,798 L945,752 L928,798 L806,792 C806,765 810,740 814,712Z'
    return s+f'<g transform="translate(0,{drop})">'+P(pant,PANT)+clip('pt',pant,F(SHADE_X,PANT_D))+P(pant)+P('M945,715 v36 M830,728 q20,10 44,6','none',3)+'</g>'

def head(expr='normal',mouth_='rest',look=(0,0),blink=False,tilt=0,hx=0,hy=0,turn=0):
    s=hair_back()
    d=JAW.get(mouth_,0); fp=face_path(d)
    s+=P(fp,SKIN)+clip(f'fc{d}',fp,F('M1058,270 C1052,360 1048,430 995,500 L1150,500 L1150,270Z',SKIN_D))+P(fp)
    s+=ear(800,362)+ear(1100,366,-1)
    s+=f'<g transform="translate({turn},0)">'+eyes(expr,look,blink)+brows(expr)
    if expr=='scared': s+=P('M850,392 q14,8 30,4 M990,392 q14,4 26,-4','none',3)
    s+=mouth(mouth_)+'</g>'+hair_detail()
    return f'<g transform="translate({hx},{hy}) rotate({tilt} 945 480)">{s}</g>'

def hero(x,y,pose='idle',expr='normal',mouth_='rest',scale=1.0,flip=False,look=(0,0),blink=False,tilt=0,bob=0,squash=0,handL=None,handR=None,wristL=None,wristR=None,footL=(0,0),footR=(0,0),elbowL=None,elbowR=None,handaL=0,handaR=0,drop=0,hx=0,hy=0,turn=0,dx=0,prop=None,deform=None):
    """(x,y) = ground point."""
    L,R=[list(v) for v in POSES[pose]]
    for A,h,w,side in ((L,handL,wristL,-1),(R,handR,wristR,1)):
        if h: A[3]=h
        if w: A[1],A[2]=reach_to(A[0],w,side),w
    pose_arms(L,R,wristL,wristR,elbowL,elbowR,handaL,handaR,1.0)
    up=torso()+head(expr,mouth_,look,blink,tilt,hx,hy,turn)+arm(*L)+arm(*R)+props(prop,L,R)
    g=legs(footL,footR,drop)+f'<g transform="translate(0,{bob+drop}) translate(945,718) scale({1+squash},{1-squash}) translate(-945,-718)">{up}</g>'
    x+=dx*scale
    return (f'<ellipse cx="{x}" cy="{y}" rx="{170*scale}" ry="{18*scale}" fill="#000" opacity=".22"/>'
            f'<g transform="translate({x},{y}) scale({-scale if flip else scale},{scale})">{rig(f'<g transform="translate(-945,-872)">{g}</g>',deform)}</g>')

def pose_arms(L,R,wl,wr,el,er,al,ar,w):
    """Animation override: exact wrist + elbow points, hand follows the forearm."""
    for A,W,El,off in ((L,wl,el,al),(R,wr,er,ar)):
        if W and El:
            A[2]=(945+(W[0]-945)*w,W[1]); A[1]=(945+(El[0]-945)*w,El[1])
            A[4]=math.degrees(math.atan2(A[2][0]-A[1][0],-(A[2][1]-A[1][1])))+off

def props(prop,L,R):
    """prop = name or (name,'L'/'R'). Drawn at the hand."""
    if not prop: return ''
    from props import draw
    name,side=(prop,'R') if isinstance(prop,str) else prop
    A=L if side=='L' else R
    return f'<g transform="translate({A[2][0]},{A[2][1]})">{draw(name)}</g>'

def rig(body,deform=None):
    """Marks one character for the seamless deformer (motion.py). Its origin is the ground point."""
    return f"<g data-rig='{json.dumps(deform or {})}'>{body}</g>"
def doc(body,w=1280,h=720): return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">{body}</svg>'
def wall():
    return ('<rect width="1280" height="720" fill="#77705c"/>'+F('M215,0 L950,0 L1250,720 L450,720Z','#fbe58c')
      +P('M0,0 H215 V720 H0Z','#4a0f14')+P('M365,25 h180 v235 h-180Z','#8a2f27')+F('M380,45 h150 v195 h-150Z','#fdf0cf')
      +P('M400,330 l30,35 M418,325 l25,30 M610,110 l20,-20 M625,115 l15,-15','none',3))

def sheet():
    def T(x,y,t,z=20): return f'<text x="{x}" y="{y}" font-family="sans-serif" font-weight="bold" font-size="{z}" text-anchor="middle" fill="{INK}">{t}</text>'
    s='<rect width="1600" height="1780" fill="#f4e7b0"/>'+T(800,40,'MAIN CHARACTER - MODEL SHEET',30)
    for i,p in enumerate(POSES):
        x,y=200+(i%4)*400,460+(i//4)*430
        s+=hero(x,y,p,scale=.48)+T(x,y+32,p)
    ex=[('normal','rest'),('surprised','o'),('talk','E'),('talk','A'),('angry','rest'),('evil','grin'),('scared','grit'),('rage','scream'),('bored','M'),('smug','smirk'),('scared','O'),('normal','M')]
    for i,(e,m) in enumerate(ex):
        x,y=200+(i%4)*400,1030+(i//4)*230
        s+=f'<g transform="translate({x},{y}) scale(.45) translate(-945,-350)">{head(e,m)}</g>'+T(x,y+100,e+' / '+m)
    return doc(s,1600,1780)

def demo_frame(f,talk):
    t=(f//2)/12; m=talk[f//2]; m={'rest':'rest','M':'M','E':'E','A':'A','O':'O'}[m]
    blink=f%72<4; bob=3*math.sin(t*5)
    if t<3: return doc(wall()+hero(900,865,'idle' if t<1 else 'raise','normal' if t<1 else 'surprised',m,blink=blink,bob=bob))
    if t<6: return doc(wall()+hero(900,865,'explain' if t<4.5 else 'reach','talk',m,bob=bob,tilt=3*math.sin(t*3)))
    if t<7.5: return doc(speedlines(f//2)+hero(640,1080,'panic','rage','scream',1.35,squash=.1*math.exp(-(t-6)*5)*math.cos((t-6)*22)))
    return doc(bg_room()+hero(640,800,'scheme','evil','grin',.9,bob=bob))

if __name__=='__main__':
    mode,out=sys.argv[1],sys.argv[2]
    with sync_playwright() as pw:
        br=pw.chromium.launch(); pg=br.new_page(viewport={'width':1600 if mode=='sheet' else 1280,'height':1780 if mode=='sheet' else 720})
        def shot(x): from motion import load; load(pg,x); return pg.screenshot()
        if mode=='sheet': open(out,'wb').write(shot(sheet()))
        elif mode=='pose':
            a=sys.argv[3:]; open(out,'wb').write(shot(doc(wall()+hero(945,872,*a))))
        else:
            n=240; wav=sys.argv[3] if len(sys.argv)>3 else None; talk=mouths(wav,n)
            cmd=['ffmpeg','-y','-v','error','-f','image2pipe','-framerate','24','-i','-']
            if wav: cmd+=['-i',wav,'-shortest']
            ff=subprocess.Popen(cmd+['-c:v','libx264','-crf','18','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
            last=(None,None)
            for i in range(n):
                x=demo_frame(i,talk)
                if x!=last[0]: last=(x,shot(x))
                ff.stdin.write(last[1])
            ff.stdin.close(); ff.wait()
        br.close()
