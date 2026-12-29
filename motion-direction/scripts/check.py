#!/usr/bin/env python3
"""Measure a render's editing and motion timing against the style targets. Usage: check.py video.mp4"""
import sys, subprocess, numpy as np
def frames(v):
    p=subprocess.Popen(['ffmpeg','-v','error','-i',v,'-vf','fps=24,scale=320:180,format=gray','-f','rawvideo','-'],stdout=subprocess.PIPE)
    while True:
        b=p.stdout.read(57600)
        if len(b)<57600: break
        yield np.frombuffer(b,np.uint8).astype(np.int16)
prev=None; cuts=[0]; ch=[]; n=0
for i,f in enumerate(frames(sys.argv[1])):
    n=i+1
    if prev is not None:
        d=np.abs(f-prev)
        if d.mean()>28 and i-cuts[-1]>4: cuts.append(i)
        elif (d>25).sum()>12: ch.append(i)
    prev=f
if n<2: sys.exit('could not read video')
L=np.diff(cuts+[n])/24; h=np.diff(ch); T=max(len(h),1)
starts=[any(c<x<=c+6 for x in ch) for c in cuts[1:]]
still=max(np.diff([0]+sorted(ch+cuts[1:])+[n]))/24
rows=[('median shot (s)',np.median(L),1.0,2.9),('share of shots under 1 s',(L<1).mean(),.1,.35),
 ('1-frame gaps',(h==1).sum()/T,.35,.65),('2-frame gaps',(h==2).sum()/T,.25,.5),
 ('shots already moving after cut',np.mean(starts) if starts else 0,.7,1.0),('longest still (s)',still,0.5,2.6)]
print(f'{n/24:.1f} s, {len(L)} shots')
for name,v,lo,hi in rows: print(f'{"OK " if lo<=v<=hi else "FIX"} {name}: {v:.2f} (target {lo}-{hi})')
