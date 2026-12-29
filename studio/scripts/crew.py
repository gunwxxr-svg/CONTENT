"""Every character except Red, built on Red's own skeleton (hero.py): same head, eyes, mouths,
torso, shoulders, arms, hands and legs. Only colours, hair, clothes and a small size change differ."""
from hero import pose_arms,props,P,F,E,clip,arm,foot,reach_to,eyes,brows,mouth,rig,POSES,JAW,SHADE_X,BODY,INK,WHITE

def dark(c,k=.76): return '#'+''.join(f'{int(int(c[i:i+2],16)*k):02x}' for i in (1,3,5))

# outfit: top, band, pant, long dress, bare body
OUTFITS={'tshirt':('#a9c98a','#5f8f52','#2f4a7a',False,False),'vest':('#e4e2dc',None,'#6b5a50',False,False),
 'kurti':('#7fc4ad','#2e6b60','#2e6b60',True,False),'saree':('#a8bc6c',None,'#6a57a8',True,False),
 'nun':('#4a474d',None,'#4a474d',True,False),'school':('#fdf8ef',None,'#3b3f6e',False,False),
 'kurta':('#e8a23a','#8c2f2f','#efe8da',False,False),'gyani':('#fdf8ef',None,'#4a2350',False,False),
 'angel':('#fdf0f4','#f7d23e','#fdf0f4',True,False),'ghost':('#e4dde6',None,'#e4dde6',True,False),
 'bare':(None,None,'#3fae7c',False,True)}
# size = height next to Red (Red = 1), wide = body width
PEOPLE={
 'gyani':dict(skin='#e0a074',hair='#4a2a18',style='patka',wear='gyani',size=.98,wide=1.1),
 'papa':dict(skin='#e9b163',hair='#3a1830',style='tuft',wear='vest',size=1.12,wide=1.14),
 'mummy':dict(skin='#e4ad78',hair='#2c1522',style='bun',wear='kurti',size=1.08,wide=1.0),
 'chotu':dict(skin='#f2a79c',hair='#3d0f1c',style='flick',wear='tshirt',size=.82,wide=.94),
 'nun':dict(skin='#dca574',hair=None,style='veil',wear='nun',size=1.06,wide=1.0),
 'teacher':dict(skin='#f0c3a0',hair='#24131c',style='bun',wear='saree',size=1.14,wide=.98),
 'angel':dict(skin='#f9ccc0',hair='#f0c95e',style='angel',wear='angel',size=.9,wide=.92),
 'uncle':dict(skin='#f4c586',hair='#3a2418',style='bald',wear='bare',size=1.06,wide=1.0),
 'capboy':dict(skin='#bd8055',hair='#2c1810',style='cap',wear='school',size=.86,wide=.94),
 'toad':dict(skin='#4fcac3',hair=None,style='toad',wear='bare',size=1.0,wide=1.2),
 'ghost':dict(skin='#ecc3cd',hair='#1d1118',style='long',wear='ghost',size=1.02,wide=.96),
 'blob':dict(skin='#edd5c6',hair=None,style='spots',wear='bare',size=.94,wide=1.08)}
EXTRA_POSES={'point':(((840,535),(745,520),(650,500),'point',-80,1),((1050,525),(1100,610),(1098,690),'fist',175,-1))}
ALIAS={'chest':'explain'}

def head(c,expr,mouth_,look,blink,tilt,hx=0,hy=0,turn=0):
    sk=c['skin']; st=c['style']; h=c['hair']; d=JAW.get(mouth_,0)
    fp=(f'M806,330 C792,390 788,{440+d*.4} 808,{462+d*.8} C830,{486+d} 872,{492+d} 920,{490+d} C975,{490+d} 1030,{480+d} 1062,{455+d*.8} '
        f'C1096,{428+d*.4} 1094,390 1082,345 C1076,240 1025,196 945,196 C865,196 812,240 806,330Z')
    s=''
    if st=='long': s+=P('M945,165 C770,165 758,330 762,470 L745,600 L815,560 L850,610 L880,500 H1020 L1045,610 L1080,555 L1145,595 L1128,460 C1135,300 1110,165 945,165Z',h)
    if st=='angel': s+=P('M945,160 C785,160 755,320 775,470 Q820,520 870,480 H1025 Q1080,525 1118,470 C1138,320 1105,160 945,160Z',h)
    if st=='veil': s+=P('M945,150 C765,150 755,330 748,540 Q945,600 1142,540 C1135,330 1125,150 945,150Z','#4a474d')
    if st=='bun': s+=E(1055,200,58,52,h)
    s+=P(fp,sk)+clip(f'cf{st}{d}',fp,F('M1058,190 C1052,360 1048,430 995,520 L1150,520 L1150,190Z',dark(sk,.82)))+P(fp)
    if st not in('veil','long','angel','toad'):
        for ex,k in ((800,1),(1092,-1)):
            s+=f'<g transform="translate({ex},362) scale({k},1)">'+E(0,0,19,25,sk)+P('M6,-12 C-10,-16 -14,6 -4,12 M-7,-2 q10,-2 8,9')+'</g>'
    top='M800,340 C785,215 860,165 945,165 C1035,165 1108,215 1090,345 C1075,290 1055,262 1025,255 '
    if st=='bun': s+=P(top+'C995,250 965,235 945,212 C920,245 875,255 850,265 C822,285 808,310 800,340Z',h)
    if st=='flick': s+=P(top+'Q985,225 930,262 Q940,232 915,230 Q860,240 800,340Z',h)+P('M925,172 q-12,-48 40,-46 q-24,20 4,44Z',h)
    if st=='tuft': s+=P('M915,200 q-12,-45 20,-32 q8,-28 28,0 q32,-6 18,34 q-32,-10 -66,-2Z',h)
    if st=='patka':
        s+=E(975,148,58,45,'#c8773d')+P('M940,135 q36,-18 72,12','none',3)
        s+=P('M795,330 C775,205 855,162 945,162 C1040,162 1115,205 1096,330 C1045,240 845,240 795,330Z','#c8773d')+P('M808,292 C860,222 1030,222 1084,292','none',3)
    if st=='cap': s+=P(top+'C990,235 900,235 850,265 C822,285 808,310 800,340Z',h)+P('M880,178 Q945,115 1012,178 Q945,160 880,178Z',WHITE)
    if st=='veil':
        s+=P('M806,300 C815,165 1075,165 1084,300 C1030,235 860,235 806,300Z','#f4f1ec')+P('M932,120 h26 v22 h22 v24 h-22 v36 h-26 v-36 h-22 v-24 h22Z','#f7d23e')
    if st=='long': s+=P('M806,345 C790,185 880,170 945,170 C1030,170 1105,200 1084,345 C1070,270 1020,232 960,228 C975,290 945,320 925,365 C925,300 915,260 930,225 C860,235 820,275 806,345Z',h)
    if st=='angel':
        s+=P(top+'C985,240 960,225 945,205 C915,250 850,270 800,340Z',h)+P('M835,225 Q945,165 1055,225','none',12,'#d9508c')
        s+='<ellipse cx="945" cy="118" rx="80" ry="17" fill="none" stroke="#f5c842" stroke-width="12"/>'
    if st=='bald': s+=P('M900,200 l-10,-42 M945,196 v-48 M990,200 l12,-42 M806,310 l-34,-8 M808,335 l-36,4 M1083,310 l34,-8 M1086,335 l36,4','none',5)
    if st=='toad': s+=''.join(E(a,b,13,11,'#2a9c98',0) for a,b in ((870,225),(912,208),(1020,230),(1045,262)))
    if st=='spots': s+=''.join(E(a,b,14,11,'#cf9a88',0) for a,b in ((885,222),(920,205),(1035,248)))
    s+=f'<g transform="translate({turn},0)">'+eyes(expr,look,blink)+brows(expr)+mouth(mouth_)
    if c['name'] in('papa','uncle'): s+=P('M878,385 Q910,355 937,372 Q968,355 1000,383 Q965,378 937,386 Q905,378 878,385Z',h,3)
    s+='</g>'
    return f'<g transform="translate({hx},{hy}) rotate({tilt} 945 480)">{s}</g>'

def torso(c,wear):
    top,band,pant,long,bare=OUTFITS[wear]; top=c['skin'] if bare else top
    body='M845,478 C815,488 808,520 828,560 C815,620 790,720 775,825 Q945,858 1115,825 C1100,720 1075,620 1062,560 C1085,525 1068,490 1040,478 C990,462 895,462 845,478Z' if long else BODY
    bd='M740,590 Q945,612 1150,584 L1150,662 Q945,690 740,668Z'
    inner=(F(bd,band) if band else '')+(F('M740,470 H1150 L1150,540 L740,690Z','#a8bc6c')+P('M1150,540 L760,686','none',4) if wear=='saree' else '')
    base=pant if wear=='saree' else top
    s=P(body,base)+clip(f'ct{wear}{int(bare)}',body,inner+F(SHADE_X,INK).replace('/>',' opacity=".2"/>'))+P(body)
    if bare: s+=E(945,628,62,52,'#f0b36a' if c['name']=='toad' else dark(c['skin'],.93),0)+P('M938,648 q8,7 16,0','none',3)
    else:
        s+=P('M892,488 C898,520 975,522 984,486Z',dark(c['skin'],.8))+P('M884,486 C892,534 980,536 992,484','none',14)+P('M884,486 C892,534 980,536 992,484','none',7,band or dark(base))
    if wear=='school': s+=P('M928,525 h24 l10,100 -22,26 -22,-26Z','#3f6fb5')
    return s

def legs(c,wear,footL,footR,drop=0):
    top,band,pant,long,bare=OUTFITS[wear]; sk=c['skin']; s=''
    for k,(dx,dy) in ((-1,footL),(1,footR)):
        x=945+k*62; shape='M-18,836 C-24,872 10,874 44,870 C54,848 24,838 20,834Z'; g=f'<g transform="translate({x+dx},{dy}) scale({k},1)">'
        s+=foot(f'M{x},{760+drop} Q{x+dx*.5+k*(max(0,-dy)*.7+drop*.9)},{801+dy*.5+drop*.5} {x+k*4+dx},{842+dy}',lambda w,f:g+P(shape,f,w)+'</g>',sk,38,sk)
    if long: return s
    p='M814,712 L1076,712 C1082,750 1086,775 1086,792 L962,798 L945,752 L928,798 L806,792 C806,765 810,740 814,712Z'
    return s+f'<g transform="translate(0,{drop})">'+P(p,pant)+clip(f'cl{wear}',p,F(SHADE_X,INK).replace('/>',' opacity=".2"/>'))+P(p)+'</g>'

def crew(name,x,y,pose='idle',expr='normal',mouth_='rest',scale=1.0,flip=False,look=(0,0),blink=False,tilt=0,bob=0,squash=0,
         handL=None,handR=None,wristL=None,wristR=None,footL=(0,0),footR=(0,0),elbowL=None,elbowR=None,handaL=0,handaR=0,drop=0,hx=0,hy=0,turn=0,dx=0,prop=None,deform=None,outfit=None):
    """Same controls as hero(). (x,y) = ground point; the same scale as Red gives the right height next to him."""
    c=dict(PEOPLE[name],name=name); wear=outfit or c['wear']; top,band,pant,long,bare=OUTFITS[wear]; sk=c['skin']; w=c['wide']
    pose=ALIAS.get(pose,pose)
    L,R=[list(v) for v in {**POSES,**EXTRA_POSES}[pose]]
    for A,h,wr,side in ((L,handL,wristL,-1),(R,handR,wristR,1)):
        if h: A[3]=h
        for i in (0,1,2): A[i]=(945+(A[i][0]-945)*w,A[i][1])   # arms move out with the body width
        if wr: A[1],A[2]=reach_to(A[0],wr,side),wr
    pose_arms(L,R,wristL,wristR,elbowL,elbowR,handaL,handaR,w)
    sleeve=sk if bare else (OUTFITS[wear][0])
    cuff=sk if bare else (band or dark(sleeve,.85))
    arms=''.join(arm(*A,skin=sk,sleeve=sleeve,sleeve_d=sk if bare else dark(sleeve,.81),cuff=cuff,cuff_d=dark(cuff)) for A in (L,R))
    wings=''
    if name=='angel':
        wings=''.join(f'<g transform="translate(945,0) scale({k},1)">'+P('M90,540 C170,420 320,430 330,500 C336,540 290,535 300,570 C300,610 250,600 240,625 C200,650 130,620 90,600Z','#eefbe8')+'</g>' for k in (-1,1))
    wide=lambda g:f'<g transform="translate(945,0) scale({w},1) translate(-945,0)">{g}</g>'
    up=wings+wide(torso(c,wear))+head(c,expr,mouth_,look,blink,tilt,hx,hy,turn)+arms+props(prop,L,R)
    g=wide(legs(c,wear,footL,footR,drop))+f'<g transform="translate(0,{bob+drop}) translate(945,718) scale({1+squash},{1-squash}) translate(-945,-718)">{up}</g>'
    z=scale*c['size']; x+=dx*z
    return (f'<ellipse cx="{x}" cy="{y}" rx="{170*z*w}" ry="{18*z}" fill="#000" opacity=".22"/>'
            f'<g transform="translate({x},{y}) scale({-z if flip else z},{z})">{rig(f"<g transform=\"translate(-945,-872)\">{g}</g>",deform)}</g>')
