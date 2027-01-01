"""Hand props. Origin = wrist. Add a new one: one entry here, then prop=name in an animation."""
INK='#120508'
def p(d,f='none',w=4): return f'<path d="{d}" fill="{f}" stroke="{INK}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>'
def c(x,y,r,f): return f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r}" fill="{f}" stroke="{INK}" stroke-width="4"/>'
PROPS={
 'phone':p('M-22,-78 h44 v80 h-44Z','#33343c')+p('M-15,-68 h30 v54 h-30Z','#7ae8ff'),
 'cup':p('M-24,-58 h48 l-6,52 h-36Z','#f4efe4')+p('M24,-48 q26,2 2,30')+p('M-8,-68 q-8,-14 2,-26 M10,-68 q-8,-14 2,-26'),
 'book':p('M-62,-70 L0,-55 L62,-70 V0 L0,14 L-62,0Z','#c8603c')+p('M0,-55 V14'),
 'mic':p('M-7,-40 h14 v62 h-14Z','#555')+c(0,-52,19,'#888'),
 'broom':p('M-6,-90 h12 v230 h-12Z','#8a5a30')+p('M-22,135 h44 l18,70 h-80Z','#d9b04a'),
 'bag':p('M-18,0 q18,-34 36,0')+p('M-48,0 h96 l8,80 h-112Z','#b84a5a'),
 'food':c(0,-34,26,'#e8a030')+p('M-12,-42 q12,-8 24,0'),
 'pen':p('M-5,-70 h10 v66 l-5,12 -5,-12Z','#3f6fb5',3),
 'stick':p('M-6,-240 h12 v260 h-12Z','#8a5a30'),
 'flag':p('M-4,-220 h8 v240 h-8Z','#8a5a30')+p('M4,-220 q50,-18 110,4 v70 q-60,-22 -110,-4Z','#e8a030'),
 'umbrella':'<g transform="rotate(16)">'+p('M-4,-300 h8 v310 h-8Z','#555')+p('M-170,-270 C-150,-410 150,-410 170,-270 Q85,-300 0,-270 Q-85,-300 -170,-270Z','#bc3a68')+'</g>',
 'balloon':p('M0,0 q20,-80 0,-190')+c(0,-240,55,'#e8434b'),
 'ball':c(0,-45,44,'#f2c23a')+p('M-42,-52 q42,26 84,0'),
 'flower':p('M0,10 V-60')+''.join(c(dx,-70+dy,13,'#f27aa0') for dx,dy in ((-16,0),(16,0),(0,-16),(0,16)))+c(0,-70,10,'#f7d23e'),
 'gift':p('M-46,-70 h92 v76 h-92Z','#4fa870')+p('M0,-70 v76 M-46,-36 h92 M0,-70 q-34,-34 -30,0 M0,-70 q34,-34 30,0'),
}
def draw(n): return PROPS[n]
