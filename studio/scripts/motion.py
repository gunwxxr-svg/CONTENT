#!/usr/bin/env python3
"""Seamless deformer + moves for every character.
 motion.py demo out.mp4 | motion.py sheet out.png
deform keys: bend (deg, spine arc), wave (px side ripple), squeeze (px inchworm ripple), phase (0..1),
 stretch (1 = none, volume kept), rot (deg, 90 = lying), lift (px off the ground).
The whole drawing (fills, lines, clips) bends as one skin, so no joint or cut ever shows."""
import sys, math, subprocess
from playwright.sync_api import sync_playwright

JS=r"""()=>{
document.querySelectorAll('[data-rig]').forEach((root,ri)=>{
 const d=JSON.parse(root.getAttribute('data-rig')); if(!Object.keys(d).length) return;
 root.querySelectorAll('clipPath,mask').forEach(c=>{const o=c.id,n=o+'_r'+ri, at=c.tagName==='mask'?'mask':'clip-path'; c.id=n;
   root.querySelectorAll(`[${at}="url(#${o})"]`).forEach(g=>g.setAttribute(at,`url(#${n})`));});
 const items=[...root.querySelectorAll('path,ellipse,circle')].map(el=>{
   let m=new DOMMatrix(); const chain=[]; for(let e=el;e&&e!==root;e=e.parentNode) chain.unshift(e);
   chain.forEach(e=>{const t=e.transform&&e.transform.baseVal.consolidate(); if(t) m=m.multiply(DOMMatrix.fromMatrix(t.matrix));});
   const parts=el.tagName==='path'?el.getAttribute('d').split(/(?=M)/).filter(s=>s.trim()):[null];
   const subs=parts.map(p=>{let g=el; if(p!==null){g=document.createElementNS(el.namespaceURI,'path'); g.setAttribute('d',p);}
     const L=g.getTotalLength(), n=Math.max(2,Math.ceil(L/5)), pts=[];
     for(let i=0;i<=n;i++){const q=g.getPointAtLength(L*i/n); pts.push(new DOMPoint(q.x,q.y).matrixTransform(m));}
     return {pts,closed:p===null||/z\s*$/i.test(p)};});
   return {el,subs,vis:!el.closest('clipPath,mask,[clip-path]'),k:Math.sqrt(Math.abs(m.a*m.d-m.b*m.c))};});
 let H=1; items.filter(i=>i.vis).forEach(it=>it.subs.forEach(s=>s.pts.forEach(p=>H=Math.max(H,-p.y))));
 const px=H/500, ph=(d.phase||0), th=Math.max(-160,Math.min(160,d.bend||0))*Math.PI/180, st=d.stretch||1, a=(d.rot||0)*Math.PI/180;
 const warp=p=>{
   let x=p.x/Math.sqrt(st), h=-p.y*st; const u=h/H, w=2*Math.PI*(u*1.4-ph);
   x+=(d.wave||0)*px*Math.sin(w); h+=(d.squeeze||0)*px*Math.sin(w);
   let y=-h;
   if(Math.abs(th)>.01){const R=H*st/th, f=h/R; x=R-(R-x)*Math.cos(f); y=-(R-p.x/Math.sqrt(st)-(d.wave||0)*px*Math.sin(w))*Math.sin(f); x=R-(R-(p.x/Math.sqrt(st)+(d.wave||0)*px*Math.sin(w)))*Math.cos(f);}
   const cy=y+H/2; return [x*Math.cos(a)-cy*Math.sin(a), x*Math.sin(a)+cy*Math.cos(a)-H/2];};
 let low=-1e9; items.forEach(it=>it.subs.forEach(s=>{s.out=s.pts.map(warp); if(it.vis) s.out.forEach(q=>low=Math.max(low,q[1]));}));
 const drop=(d.rot||d.bend)?-low:0, lift=d.lift||0;
 items.forEach(it=>{
   const p=document.createElementNS(it.el.namespaceURI,'path');
   for(const at of it.el.attributes) if(!['d','transform','cx','cy','rx','ry','r'].includes(at.name)) p.setAttribute(at.name,at.value);
   if(p.hasAttribute('stroke-width')) p.setAttribute('stroke-width',p.getAttribute('stroke-width')*it.k);
   p.setAttribute('stroke-linejoin','round');
   p.setAttribute('d',it.subs.map(s=>'M'+s.out.map(q=>q[0].toFixed(1)+','+(q[1]+drop-lift).toFixed(1)).join(' L')+(s.closed?'Z':'')).join(' '));
   it.el.replaceWith(p);});
 root.querySelectorAll('g[transform]').forEach(g=>g.removeAttribute('transform'));
});}"""

def load(page,svg):
    page.set_content('<body style="margin:0">'+svg); page.evaluate(JS)

def move(name,t):
    """Keyword arguments for any character at time t (seconds). Works for hero, gyani, side, extra."""
    s=math.sin(t*2*math.pi); c=math.cos(t*2*math.pi)
    if name=='idle': return dict(bob=3*s,blink=(t%3)<.12)
    if name=='walk': return dict(footL=(34*s,-max(0,c)*30),footR=(-34*s,-max(0,-c)*30),bob=-6*abs(c),deform=dict(bend=4))
    if name=='run': return dict(footL=(60*s,-max(0,c)*60),footR=(-60*s,-max(0,-c)*60),bob=-12*abs(c),deform=dict(bend=16,lift=10*abs(s)))
    if name=='jump':
        u=t%1; air=math.sin(math.pi*min(1,max(0,(u-.2)/.6)))
        return dict(deform=dict(lift=170*air,stretch=.78 if u<.2 or u>.8 else 1+.16*air))
    if name=='crawl':
        b=110*(.5-.5*c)  # inchworm: hump up, both ends on the ground, then stretch forward
        return dict(deform=dict(rot=90-b/2,bend=b,squeeze=14,wave=8,phase=t))
    if name=='sleep': return dict(expr='sleepy',mouth_='o' if s>0 else 'rest',deform=dict(rot=90,stretch=1+.02*s))
    if name=='bow': return dict(deform=dict(bend=70*abs(math.sin(t*math.pi))))
    if name=='dance': return dict(deform=dict(bend=20*s,wave=12,phase=t,stretch=1+.06*abs(c)))
    if name=='shiver': return dict(expr='scared',mouth_='grit',deform=dict(wave=5,phase=t*9))
    raise ValueError(name)
MOVES=('idle','walk','run','jump','crawl','sleep','bow','dance','shiver')

def figure(who,x,y,scale,**kw):
    from hero import hero; from crew import crew
    if who=='red': return hero(x,y,scale=scale,**kw)
    return crew(who,x,y,scale=scale,**kw)
ALL=('red','gyani','papa','mummy','chotu','nun','teacher','angel','uncle','capboy','toad','ghost','blob')
EXPRS=('normal','happy','talk','surprised','shock','angry','evil','rage','sad','cry','scared','bored','smug','sleepy')

def T(x,y,s): return f'<text x="{x}" y="{y}" font-family="sans-serif" font-weight="bold" font-size="20" text-anchor="middle" fill="#120508">{s}</text>'
def frame(body,w,h): return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}"><rect width="{w}" height="{h}" fill="#f4e7b0"/>{body}</svg>'

def sheet():
    s=''
    for i,n in enumerate(ALL):
        x,y=130+(i%7)*260,330+(i//7)*320; s+=figure(n,x,y,.36)+T(x,y+32,n)
    for i,m in enumerate(MOVES[1:]):
        x,y=200+(i%4)*440,990+(i//4)*330
        s+=figure(('red','gyani','papa','red','red','chotu','teacher','toad')[i],x,y,.4,**move(m,.3 if m!='bow' else .5))+T(x,y+32,m)
    for i,e in enumerate(EXPRS):
        x,y=130+(i%7)*260,1800+(i//7)*300
        s+=figure('mummy',x,y,.36,expr=e,mouth_={'happy':'smile','talk':'E','surprised':'o','shock':'O','angry':'grit','evil':'grin','rage':'scream','sad':'sad','cry':'A','scared':'grit','smug':'smirk'}.get(e,'rest'))+T(x,y+30,e)
    for i in range(6):
        x=170+i*295; s+=figure('red',x,2450,.34,**move('crawl',i/6))+T(x,2485,f'crawl {i+1}')
    return frame(s,1820,2520),1820,2520

def demo_frame(f):
    t=(f//2)/12; n=len(ALL)
    if t<3: body=figure('red',120+t*330,640,.9,**move('crawl',t*.9))+figure('gyani',1000,640,.55,**move('dance',t))
    elif t<6: body=''.join(figure(w,190+i*300,650,.55,**move(m,t*1.3)) for i,(w,m) in enumerate((('red','walk'),('gyani','jump'),('papa','run'),('ghost','dance'))))
    else: body=''.join(figure(w,110+(i%7)*176,320+(i//7)*330,.3,**move(MOVES[(i+int(t))%len(MOVES)],t)) for i,w in enumerate(ALL))
    return frame(body,1280,720)

if __name__=='__main__':
    mode,out=sys.argv[1],sys.argv[2]
    with sync_playwright() as pw:
        br=pw.chromium.launch(); pg=br.new_page(viewport={'width':1280,'height':720})
        if mode=='sheet':
            s,w,h=sheet(); pg.set_viewport_size({'width':w,'height':h}); load(pg,s); pg.screenshot(path=out)
        else:
            ff=subprocess.Popen(['ffmpeg','-y','-v','error','-f','image2pipe','-framerate','24','-i','-','-c:v','libx264','-crf','20','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
            png=None
            for i in range(216):
                if i%2==0: load(pg,demo_frame(i)); png=pg.screenshot()
                ff.stdin.write(png)
            ff.stdin.close(); ff.wait()
        br.close()
