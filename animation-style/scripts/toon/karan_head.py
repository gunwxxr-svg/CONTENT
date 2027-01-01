"""Karan's head, redrawn as clean vector paths measured on his art. No image data.
expr: normal angry surprised happy sad smug | mouth: grit closed smile half open o wide"""
from hero import P,E
INK='#0b0807'; HAIR='#1c1816'; SKIN='#eda67e'
W,NECK=835,(515,838)
def path(d,fill,w=9,stroke=INK):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke if w else "none"}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
EYES=(('ke_l','M277,467 L523,468 C520,535 470,590 400,590 C330,590 282,535 277,467Z',470,490,400,(277,523)),
      ('ke_r','M600,470 L798,470 C795,535 745,593 686,593 C645,593 612,565 604,530 C600,510 599,490 600,470Z',755,497,696,(602,796)))
BROWS=('M276,420 C278,380 320,345 405,338 C450,338 500,345 520,352 C528,370 532,392 526,411 C470,402 420,396 380,398 C340,400 300,410 276,420Z',
       'M612,411 C608,390 612,365 622,353 C660,340 690,340 720,343 C760,348 790,362 802,378 L804,425 C760,400 700,397 665,402 C645,405 628,409 612,411Z')
# brow (lift, inner-end angle)
BROW=dict(normal=(0,0),angry=(22,14),surprised=(-42,-3),happy=(-16,-5),sad=(-6,-15),smug=(10,0))

def eyes(expr,blink,look):
    s=''
    for i,(cid,d,px,py,cx,(x0,x1)) in enumerate(EYES):
        if blink or expr=='happy':
            bend=55 if blink else -45
            s+=path(f'M{x0+8},505 Q{cx},{505+bend} {x1-8},505','none',13); continue
        if expr=='surprised':
            s+=E(cx,510,100 if i==0 else 88,88,'#fff',11)+E(cx+look*40,520,30,30,INK,1); continue
        dx=look*(62 if look<0 else 10); dy={'sad':18,'smug':4}.get(expr,0)
        s+=f'<clipPath id="{cid}"><path d="{d}"/></clipPath>'+path(d,'#fff',0)
        s+=f'<g clip-path="url(#{cid})"><circle cx="{px+dx*(1 if i==0 else 1)}" cy="{py+dy}" r="49" fill="{INK}"/>'
        if expr=='smug': s+=f'<rect x="{x0-10}" y="440" width="{x1-x0+20}" height="75" fill="{SKIN}"/>'+path(f'M{x0},515 H{x1}','none',10)
        if expr=='angry': s+=path(f'M{x0-10},{455 if i==0 else 520} L{x1+10},{520 if i==0 else 455} V430 H{x0-10}Z',SKIN,10)
        s+='</g>'+path(d,'none',10)
    return s

def brows(expr):
    lift,ang=BROW[expr]
    return ''.join(f'<g transform="translate(0,{lift}) rotate({ang if i==0 else -ang} {400 if i==0 else 710} 380)">{path(d,INK,3)}</g>' for i,d in enumerate(BROWS))

def mouth(m):
    if m=='grit':
        return (path('M436,728 C455,700 500,688 545,690 C580,692 615,696 657,712 L640,716 C622,735 620,755 632,776 C570,757 500,736 436,728Z','#fff',11)
                +path('M614,700 L642,712 C626,732 620,755 628,771 L600,764Z',INK,6)+path('M466,707 L608,733','none',9))
    if m=='closed': return path('M470,732 Q545,745 625,722','none',12)
    if m=='smile': return path('M458,712 Q545,775 642,702','none',12)
    if m=='o': return E(550,733,36,42,'#5a171c',11)
    h={'half':26,'open':48,'wide':72}[m]
    d=f'M455,718 C500,692 600,690 645,706 C635,{730+h} 590,{745+h} 545,{743+h} C500,{740+h} 465,{722+h} 455,718Z'
    return (f'<clipPath id="km"><path d="{d}"/></clipPath>'+path(d,'#4a1014',0)+f'<g clip-path="url(#km)">'
            +path('M440,690 H660 V722 Q550,712 440,732Z','#fff',5)+f'<ellipse cx="560" cy="{748+h}" rx="62" ry="28" fill="#d9605a"/></g>'+path(d,'none',11))

def head(expr='normal',m='grit',blink=False,look=0.0,turn=0.0):
    """turn: -1..1. Negative mirrors the head to face the other way."""
    a=abs(turn); f=30*a; look=look if turn>=0 else -look
    s=path('M152,258 L760,232 C785,275 800,340 808,400 C815,450 813,530 822,590 C830,650 833,690 832,735 C826,815 745,872 645,884 C590,893 505,892 452,882 '
           'C360,868 262,832 222,775 C200,745 195,710 192,675 L150,500 C118,470 112,425 112,380 C112,320 125,278 152,258Z',HAIR)
    s+=path('M248,245 L756,235 C783,280 798,345 804,425 L810,510 L820,620 C798,665 762,712 714,713 C706,690 703,668 690,655 C660,628 600,621 530,620 C460,621 420,630 398,660 C386,680 386,700 384,713 '
            'C300,700 235,645 205,580 L200,535 C205,460 225,395 258,357 C250,320 248,280 248,245Z',SKIN,0)
    s+=f'<g transform="translate({-14*a},0)">'+path('M192,548 C180,490 142,463 102,463 C46,468 3,506 3,556 C3,630 65,692 128,692 C162,691 188,678 194,660',SKIN,10)
    s+=path('M62,530 C105,522 142,558 153,604 C118,598 92,624 111,655','none',9,'#b0745a')+'</g>'
    face=path('M415,722 C418,682 450,655 530,653 C612,654 672,668 682,702 C684,750 668,802 630,803 C590,792 520,783 450,786 C425,786 414,765 415,722Z',SKIN,0)
    face+=eyes(expr,blink,look)+brows(expr)+path('M608,438 C594,462 591,505 601,532 C610,556 630,578 622,596 C606,620 555,622 527,600','none',10)+mouth(m)
    s+=f'<g transform="translate({f},0)">{face}</g>'
    s+=path('M150,262 C150,190 182,133 252,94 C332,46 430,22 537,5 L515,45 C545,22 578,12 617,12 L588,45 C640,28 700,28 742,55 C786,86 792,130 790,162 C788,192 776,216 760,232 C600,224 360,234 150,262Z',HAIR)
    s+=path('M498,18 C440,50 405,90 418,140 C426,180 445,205 465,228 M590,32 C520,65 490,115 492,160 C492,190 495,210 500,228 M668,36 C690,62 702,95 692,128 C670,180 600,215 520,230','none',7,'#000')
    return s
