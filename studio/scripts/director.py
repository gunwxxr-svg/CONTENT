#!/usr/bin/env python3
"""Turns a shot list into a video: backgrounds + characters + camera + effects.
 director.py shots.json out.mp4 [voice.wav]   |   director.py demo out.mp4
Shot: {"scene","dur"(s),"opts"{},"cam":[zoom0,zoom1,cx,cy],"tilt":deg,"shake":px,
       "chars":[{"who","x","y","scale","move", ...any character argument, "to":[x,y]}]}"""
import sys, json, math, subprocess
from playwright.sync_api import sync_playwright
from bg import scene, compose
from motion import figure, move, load
from anims import play

def frame(shot,t):
    u=min(1,t/shot['dur']); back,front=scene(shot['scene'],t,**shot.get('opts',{}))
    body=back
    for c in shot.get('chars',[]):
        c=dict(c); who,x,y,sc=c.pop('who'),c.pop('x'),c.pop('y'),c.pop('scale',.6)
        mv,to=c.pop('move','idle'),c.pop('to',None)
        if to: x+=(to[0]-x)*u; y+=(to[1]-y)*u
        an=c.pop('anim',None)
        kw={**(play(an,t) if an else move(mv,t)),**c}
        if mv=='idle' and kw.get('mouth_')=='talk': kw['mouth_']=('A','E','M','O','E','rest')[int(t*8)%6]
        body+=figure(who,x,y,sc,**kw)
    body+=front
    z0,z1,cx,cy=shot.get('cam',(1,1,640,360))
    k=shot.get('shake',0)*math.exp(-t*4)
    if shot.get('tilt'): body=f'<g transform="rotate({shot["tilt"]} 640 360)">{body}</g>'; z0*=1.15; z1*=1.15
    return compose(body,z0+(z1-z0)*u,cx+k*math.sin(t*90),cy+k*math.cos(t*70))

DEMO=[
 dict(scene='narrator',dur=2,cam=[1,1.06,900,450],chars=[dict(who='red',x=930,y=800,scale=.95,pose='reach',expr='talk',mouth_='talk')]),
 dict(scene='school_night',dur=1.5,cam=[1,1.12,660,400]),
 dict(scene='classroom',dur=2,opts={'front':False},chars=[dict(who='teacher',x=330,y=660,scale=.7,expr='angry',mouth_='talk'),dict(who='gyani',x=760,y=640,scale=.55,expr='shock',mouth_='O'),dict(who='capboy',x=1020,y=640,scale=.55,expr='scared',mouth_='grit')]),
 dict(scene='speedburst',dur=.8,shake=18,chars=[dict(who='red',x=640,y=1080,scale=1.35,pose='panic',expr='rage',mouth_='scream')]),
 dict(scene='haunted_room',dur=2,cam=[1.05,1.2,700,450],chars=[dict(who='red',x=760,y=800,scale=.85,pose='hips',expr='scared',mouth_='grit')]),
 dict(scene='forest_camp',dur=2,opts={'eyes':5},chars=[dict(who='gyani',x=760,y=660,scale=.55,expr='surprised',mouth_='o'),dict(who='toad',x=1010,y=640,scale=.5,expr='evil',mouth_='grin')]),
 dict(scene='title_card',dur=1.2)]

if __name__=='__main__':
    src,out=sys.argv[1],sys.argv[2]; wav=sys.argv[3] if len(sys.argv)>3 else None
    shots=DEMO if src=='demo' else json.load(open(src))
    cmd=['ffmpeg','-y','-v','error','-f','image2pipe','-framerate','24','-i','-']+(['-i',wav,'-shortest'] if wav else [])
    with sync_playwright() as pw:
        br=pw.chromium.launch(); pg=br.new_page(viewport={'width':1280,'height':720})
        ff=subprocess.Popen(cmd+['-c:v','libx264','-crf','20','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
        for sh in shots:
            png=None
            for i in range(round(sh['dur']*24)):
                if i%2==0: load(pg,frame(sh,i/24)); png=pg.screenshot()
                ff.stdin.write(png)
        ff.stdin.close(); ff.wait(); br.close()
