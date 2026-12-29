"""Animation library for EVERY character (Red + crew share one skeleton).
 figure(who,x,y,scale,**play('wave',t))        shot list: {"who":"papa","anim":"wave",...}
 anims.py list | anims.py preview out.mp4 [who] [category]
Add your own: one line in LIB ->  name seconds L(loop)/O(once) : shared ; key1 ; key2
"""
import sys, math, subprocess

# wrist spots, for one arm: (distance away from body, height from shoulder). Works for both sides.
SPOT={'down':(45,155),'relax':(30,150),'side':(150,60),'out':(225,0),'low':(120,110),'up':(130,-190),'high':(85,-222),
 'vee':(195,-135),'wave':(165,-110),'wave2':(215,-75),'hi':(135,-60),'chest':(-55,55),'heart':(-90,35),'belly':(-75,105),
 'front':(-55,110),'fwd':(10,45),'hip':(18,105),'chin':(-90,-40),'mouth':(-100,-100),'cheek':(-20,-105),'eye':(-55,-190),
 'forehead':(-70,-230),'brow':(-5,-220),'ear':(45,-170),'headside':(40,-205),'headtop':(-40,-240),'point':(235,-15),
 'pointup':(105,-205),'pointdn':(160,130),'me':(-70,50),'shrug':(145,45),'fist':(105,-110),'cross':(-160,55),'cross2':(-150,85),
 'clap':(-92,40),'open':(-20,40),'push':(70,10),'pull':(-40,30),'knee':(15,170),'back':(-15,95),'punch':(240,-40),
 'guard':(-30,-40),'type':(-45,95),'type2':(-55,75),'thigh':(20,135),'nape':(10,-150),'belt':(-30,120),'pray':(-97,50)}

LIB='''
# idle
breathe 2.4 L : ; b=0 ; b=5 s=.012
idle_look 3.2 L : ; lx=-1,0 tn=-18 ; lx=-1,0 tn=-18 ; lx=1,0 tn=18 ; lx=1,0 tn=18
idle_shift 2.8 L : ; t=-3 hx=-10 f=0,0 ; b=3 ; t=3 hx=10
idle_bored 3 L : e=bored ; hy=0 ; hy=12 t=6 ; hy=12 t=6
idle_hips 2.6 L : l=hip r=hip hl=fist hr=fist ; ; b=5 t=2
idle_hands_back 2.8 L : l=back r=back e=happy m=smile ; t=-3 ; t=3
idle_foot_tap 1 L : l=hip r=hip e=bored ; g=20,0 ; g=20,-22
idle_scratch_head .9 L : r=headtop hr=relaxed e=bored t=-5 ; ar=-18 ; ar=18
idle_yawn 3 O : ; ; r=mouth hr=open e=sleepy m=O hy=-12 s=-.03 ; r=mouth hr=open e=sleepy m=A hy=-14 s=-.04 ; e=sleepy
idle_stretch 2.8 O : ; ; l=high r=high hl=open hr=open e=sleepy m=O s=-.07 ; l=vee r=vee e=smug s=-.05 ; e=happy m=smile
idle_sleepy 3 L : e=sleepy ; hy=0 ; hy=26 t=9 ; hy=4 t=1
idle_dust 1.2 L : r=chest hr=open hy=8 lx=0,1 ; r=belly ; r=chest
# greet
wave .8 L : e=happy m=smile hr=open ; r=wave ar=-22 ; r=wave2 ar=24
wave_both .8 L : e=happy m=grin hl=open hr=open ; l=wave r=wave al=-20 ar=-20 ; l=wave2 r=wave2 al=20 ar=20
wave_small .6 L : e=happy m=smile hr=open ; r=hi ar=-18 ; r=hi ar=18
hello 2.2 O : e=happy ; ; r=wave hr=open m=A ar=-20 t=5 ; r=wave2 hr=open m=E ar=25 t=5 ; r=wave hr=open m=O ar=-20 ; m=smile
namaste 2.4 O : ; ; l=pray r=pray hl=open hr=open al=8 ar=8 e=happy m=smile ; l=pray r=pray hl=open hr=open e=smug m=smile hy=22 bend=10 ; l=pray r=pray hl=open hr=open e=happy m=smile ; l=pray r=pray hl=open hr=open e=happy m=smile
salute 1.8 O : ; ; r=brow hr=open ar=-60 e=normal s=-.03 ; r=brow hr=open ar=-60 s=-.03 ; r=brow hr=open ar=-60 ;
bow_greet 2 O : l=belly r=belly e=happy ; ; bend=45 hy=20 e=smug ; bend=45 hy=20 e=smug ; m=smile
nod_hi 1.1 O : e=happy m=smile ; ; hy=24 ; hy=-4 ;
handshake .7 L : r=fwd hr=open ar=60 e=happy m=smile ; b=0 ; r=front ar=75 b=5
highfive 1.6 O : e=happy ; ; r=hi hr=open ; r=high hr=open m=grin s=-.05 ; r=up hr=open m=grin t=6 ;
flying_kiss 2.2 O : ; ; r=mouth hr=open e=smug m=o ; r=mouth hr=open e=smug m=o ; r=point hr=open e=happy m=smile t=6 ;
bye .9 L : hr=open e=sad m=smile ; r=up ar=-25 ; r=vee ar=25
come_here .7 L : hr=open e=happy ; r=fwd ar=40 ; r=fwd ar=-50
thumbs_up 1.8 O : ; ; r=fist hr=thumb e=happy m=grin t=6 s=-.04 ; r=fist hr=thumb e=happy m=grin t=6 ; r=fist hr=thumb e=happy m=grin
# talk
talk 1.6 L : m=talk e=talk ; r=shrug hr=open ; r=belly ; l=shrug hl=open ;
talk_both 1.4 L : m=talk e=talk hl=open hr=open ; l=shrug r=shrug t=-3 ; l=front r=front t=3
talk_happy 1.2 L : m=talk e=happy hl=open hr=open ; l=low r=hi b=-4 ; l=hi r=low b=4
talk_angry .8 L : m=talk e=angry ; r=point hr=point bend=7 ; r=fwd hr=point ; r=point hr=point bend=10
talk_sad 2.4 L : m=talk e=sad ; hy=18 t=5 ; hy=22 t=-3 r=chest
explain 2 L : m=talk e=talk hl=open hr=open ; l=front r=side t=4 ; l=side r=front t=-4 ; l=shrug r=shrug
explain_count 3 O : m=talk e=talk l=front hl=open ; r=chest hr=point ; r=chest hr=two ; r=chest hr=three ; r=chest hr=open
lecture 1.2 L : m=talk e=smug l=back ; r=pointup hr=point ; r=ear hr=point t=4
point_left 1.4 O : ; ; l=point hl=point e=surprised m=O tn=-22 lx=-1,0 ; l=point hl=point m=talk tn=-22 lx=-1,0 ; l=point hl=point tn=-22 lx=-1,0
point_right 1.4 O : ; ; r=point hr=point e=surprised m=O tn=22 lx=1,0 ; r=point hr=point m=talk tn=22 lx=1,0 ; r=point hr=point tn=22 lx=1,0
point_up 1.6 O : ; ; r=pointup hr=point e=surprised m=O lx=0,-1 hy=-8 ; r=pointup hr=point lx=0,-1 ; r=pointup hr=point e=happy m=smile
point_down 1.6 O : ; ; r=pointdn hr=point e=angry m=A lx=1,1 hy=10 ; r=pointdn hr=point e=angry m=E ; r=pointdn hr=point e=angry
point_me 1.6 O : ; ; r=me hr=thumb e=smug m=smirk ; r=me hr=thumb e=smug m=talk t=6 ; r=me hr=thumb e=smug m=smirk t=6
whisper 1.4 L : r=cheek hr=open e=sly m=talk bend=8 ; lx=1,0 ; lx=-1,0
shout .5 L : l=cheek r=cheek al=-35 ar=35 hl=open hr=open e=angry m=A ; bend=6 ; bend=10 s=.03
ask .9 O : ; ; l=shrug r=shrug hl=open hr=open e=surprised m=o t=10
shrug 1.6 O : ; ; l=shrug r=shrug hl=open hr=open e=bored m=sad hy=14 b=-10 t=8 ; l=shrug r=shrug hl=open hr=open e=bored m=sad hy=14 b=-10 t=8 ;
yes_nod .8 L : e=happy m=smile ; hy=0 ; hy=22
no_shake .9 L : e=angry m=M ; tn=-26 hx=-8 ; tn=26 hx=8
stop_hand 1.6 O : ; ; r=push hr=open e=angry m=E s=-.03 ; r=push hr=open e=angry m=E ; r=push hr=open e=angry
shush 1.8 O : ; ; r=mouth hr=point e=sly m=o bend=6 ; r=mouth hr=point e=sly m=o bend=6 ; r=mouth hr=point e=sly m=o
secret 2 L : l=front r=chin hr=point e=evil m=smirk ; lx=-1,0 t=-5 ; lx=1,0 t=5
# emotion
happy 1.2 L : e=happy m=grin ; b=0 t=-4 ; b=-12 t=4
excited .5 L : l=fist r=fist hl=fist hr=fist e=happy m=grin ; b=8 s=.04 ; b=-16 s=-.04
laugh .4 L : l=belly r=belly e=smug m=grin ; b=0 hy=-6 ; b=12 hy=4
laugh_hard .5 L : l=belly r=belly e=smug m=A ; bend=-14 t=-8 ; bend=16 t=8 b=10
laugh_point .5 L : r=point hr=point l=belly e=smug m=grin ; b=0 ; b=12 t=-6
giggle .3 L : r=mouth hr=open e=smug m=smile t=8 ; b=0 ; b=7
cry .6 L : l=eye r=eye hl=fist hr=fist e=cry m=A hy=14 ; b=0 al=-15 ar=-15 ; b=9 al=15 ar=15
sob 1.2 L : e=cry m=sad ; hy=24 b=0 ; hy=30 b=10 s=.03
sad 3 L : e=sad m=sad l=relax r=relax ; hy=22 t=7 lx=0,1 ; hy=28 t=7 b=5 lx=0,1
angry 1 L : l=hip r=hip e=angry m=grit ; s=0 ; s=.035 hy=6
rage .16 L : l=fist r=fist hl=fist hr=fist e=rage m=scream ; hx=-9 s=.03 ; hx=9 s=-.03
stomp .6 L : l=low r=low hl=fist hr=fist e=angry m=grit ; g=0,-55 ; b=12 s=.06
huff 1.6 L : l=cross r=cross2 hl=fist hr=fist e=angry m=M ; tn=26 lx=1,0 b=0 ; tn=26 lx=1,0 b=-7
scared .18 L : l=guard r=guard hl=open hr=open e=scared m=grit d=20 ; hx=-5 ; hx=5
terrified .2 L : l=cheek r=cheek hl=open hr=open e=scared m=scream ; hx=-8 s=.04 ; hx=8
shock 1.4 O : ; ; l=vee r=vee hl=open hr=open e=surprised m=O s=-.1 lift=50 ; l=side r=side hl=open hr=open e=surprised m=O s=.06 ; l=side r=side hl=open hr=open e=surprised m=o
surprise 1.2 O : ; ; l=cheek r=cheek hl=open hr=open e=surprised m=o s=-.05 ; l=cheek r=cheek hl=open hr=open e=surprised m=O
confused 2.2 L : r=headtop e=bored m=sad ; t=-10 ar=-16 lx=-1,-1 ; t=-10 ar=16 lx=1,-1
thinking 3 L : r=chin hr=gun l=belly e=smug m=M ; lx=1,-1 t=6 ; lx=-1,-1 t=-6
idea 2 O : e=bored ; r=chin hr=gun lx=1,-1 ; r=chin hr=gun lx=-1,-1 ; r=pointup hr=point e=surprised m=O s=-.09 ; r=pointup hr=point e=happy m=grin
shy 2 L : l=front r=front e=happy m=smile ; t=10 lx=-1,1 hx=-8 g=-18,0 ; t=12 lx=-1,1 b=5
proud 2.4 L : l=hip r=hip hl=fist hr=fist e=smug m=smirk ; hy=-10 s=-.02 ; hy=-14 s=-.04
evil_plot .9 L : l=clap r=clap hl=relaxed hr=relaxed e=evil m=grin ; al=-20 ar=-20 hy=6 ; al=20 ar=20
disgust 1.8 O : ; ; l=push r=push hl=open hr=open e=angry m=sad bend=-14 tn=-24 ; l=push r=push hl=open hr=open e=angry m=sad bend=-14 tn=-24
relief 2.4 O : ; r=forehead hr=open e=sad m=o ; r=brow hr=open e=smug m=o ; r=chest hr=open e=smug m=smile b=8 ; e=happy m=smile
facepalm 2.4 O : ; e=bored ; r=eye hr=open e=smug m=sad hy=20 t=8 ; r=eye hr=open e=smug m=sad hy=26 t=10 ; r=eye hr=open e=smug m=sad hy=26 t=10
love 1.6 L : l=heart r=heart hl=open hr=open e=happy m=smile ; t=-8 b=0 ; t=8 b=-6
nervous .9 L : l=clap r=clap e=scared m=grit ; al=-20 lx=-1,0 ; ar=-20 lx=1,0
victory 1 L : l=vee r=vee hl=fist hr=fist e=happy m=A ; lift=0 s=.05 ; lift=70 s=-.05
defeat 2 O : ; ; e=sad m=sad d=25 hy=30 bend=14 ; e=sad m=sad d=53 hy=46 bend=18 l=knee r=knee ; e=cry m=sad d=53 hy=46 bend=18 l=knee r=knee
jealous 2.4 L : l=cross r=cross2 e=sly m=sad ; lx=1,0 tn=14 ; lx=1,0 tn=20 b=4
# move
walk .8 L : ; f=34,-30 g=-34,0 l=side r=relax b=0 ; b=-8 l=relax r=relax ; f=-34,0 g=34,-30 l=relax r=side ; b=-8 l=relax r=relax
walk_happy .7 L : e=happy m=smile ; f=40,-45 l=hi r=low t=5 ; b=-14 ; g=40,-45 l=low r=hi t=-5 ; b=-14
walk_sad 1.4 L : e=sad m=sad l=relax r=relax hy=26 bend=12 ; f=22,-14 ; ; g=-22,-14 ;
walk_angry .6 L : e=angry m=grit hl=fist hr=fist bend=8 ; f=36,-52 l=side r=front ; b=10 s=.04 ; g=-36,-52 l=front r=side ; b=10 s=.04
sneak 1.2 L : e=sly m=M l=fwd r=fwd hl=relaxed hr=relaxed d=45 ; f=30,-55 lx=-1,0 bend=10 ; lx=-1,0 ; g=-30,-55 lx=1,0 bend=10 ; lx=1,0
march .9 L : hl=fist hr=fist ; f=0,-70 r=fwd l=down ; l=down r=down ; g=0,-70 l=fwd r=down ; l=down r=down
run .42 L : e=normal hl=fist hr=fist bend=14 ; f=60,-65 g=-50,0 l=fwd r=side ; lift=22 ; f=-50,0 g=60,-65 l=side r=fwd ; lift=22
run_scared .36 L : e=scared m=scream l=vee r=vee hl=open hr=open bend=10 ; f=65,-65 al=-25 ; lift=20 ; g=-65,-65 ar=25 ; lift=20
tiptoe .9 L : l=side r=side hl=open hr=open e=sly m=o lift=12 ; f=18,-24 t=-4 ; ; g=-18,-24 t=4 ;
jump 1.2 O : ; ; d=60 s=.08 l=low r=low ; lift=190 s=-.08 l=vee r=vee e=happy m=A ; d=50 s=.1 l=side r=side ;
hop .5 L : e=happy m=smile l=side r=side ; s=.07 d=22 ; lift=75 s=-.05
skip .7 L : e=happy m=grin ; f=50,-60 lift=45 l=hi r=low ; ; g=-50,-60 lift=45 l=low r=hi ;
limp 1.3 L : e=sad m=grit r=thigh ; f=26,-22 t=-4 ; ; g=-6,0 t=8 d=26 ;
crawl 1.4 L : l=fwd r=fwd ; rot=90 bend=0 st=1 ; rot=50 bend=90 st=.95
spin 1 L : l=out r=out hl=open hr=open e=happy m=A ; tn=-30 hx=-14 f=20,-16 ; tn=30 hx=14 g=-20,-16
slide_in .8 O : e=happy m=grin l=side r=vee hr=open ; dx=-600 bend=-18 ; dx=40 bend=12 ; dx=0
exit_run 1.2 O : e=scared m=A hl=fist hr=fist bend=16 ; f=50,-55 dx=0 ; g=-50,-55 dx=300 ; f=50,-55 dx=650 ; g=-50,-55 dx=1100
enter_walk 2 O : e=happy m=smile ; dx=-700 f=34,-30 ; dx=-520 g=-34,-30 ; dx=-340 f=34,-30 ; dx=-160 g=-34,-30 ; dx=0
# sit
sit 2.6 L : d=53 l=thigh r=thigh f=-75,0 g=75,0 ; b=0 ; b=4
sit_talk 1.6 L : d=53 f=-75,0 g=75,0 m=talk e=talk ; r=shrug hr=open ; r=thigh l=shrug hl=open
sit_sad 3 L : d=55 f=-75,0 g=75,0 e=sad m=sad l=front r=front ; hy=34 t=8 ; hy=40 t=8
sit_think 3 L : d=53 f=-75,0 g=75,0 r=chin hr=gun l=thigh e=smug ; lx=1,-1 ; lx=-1,-1
sit_down 1.2 O : ; ; d=28 bend=18 l=low r=low ; d=57 s=.05 l=side r=side ; d=53 l=thigh r=thigh f=-75,0 g=75,0
stand_up 1.2 O : ; d=53 l=thigh r=thigh ; d=37 bend=22 l=knee r=knee ; s=-.04 ; 
sit_cheer .7 L : d=53 f=-75,0 g=75,0 e=happy m=A ; l=up r=up b=-8 ; l=vee r=vee b=4
kneel_beg .5 L : d=62 f=-90,0 g=90,0 l=pray r=pray e=cry m=A ; hy=0 b=0 ; hy=-8 b=8
squat 1.4 L : f=-75,0 g=75,0 l=fwd r=fwd ; d=0 ; d=56 bend=12
sleep_stand 3 L : e=sleepy m=o ; t=12 hy=24 ; t=14 hy=32 b=6
lie_sleep 3 L : rot=90 e=sleepy ; m=o st=1 ; m=rest st=1.03
# do
phone_call 1.6 L : r=ear hr=fist prop=phone m=talk e=talk t=-5 ; lx=-1,0 l=hip ; lx=1,-1 l=shrug hl=open
phone_scroll 1.2 L : r=chest hr=fist prop=phone e=bored hy=20 lx=0,1 l=belly ; ar=-8 ; ar=12
selfie 2.4 O : prop=phone ; ; r=up hr=fist e=happy m=grin t=10 ; r=up hr=fist l=hi hl=two e=happy m=grin t=12 ; r=up hr=fist l=hi hl=two e=smug m=smirk t=12
drink 2.6 O : prop=cup ; r=belly hr=fist ; r=mouth hr=fist hy=-14 e=smug m=o ; r=mouth hr=fist hy=-20 e=smug m=o ; r=belly hr=fist e=happy m=smile
eat .7 L : prop=food hr=fist l=belly ; r=mouth m=A e=happy ; r=chest m=M e=happy b=4
read 3 L : l=chest r=chest hl=fist hr=fist prop=book hy=20 e=normal ; lx=-1,1 ; lx=1,1
write .4 L : prop=pen l=type r=type hr=fist hy=20 lx=0,1 m=M ; ; r=type2 ar=18
typing .3 L : hl=relaxed hr=relaxed lx=0,1 e=normal ; l=type r=type2 ; l=type2 r=type
cook .8 L : prop=stick l=belt e=happy m=smile ; r=fwd hr=fist ar=160 t=4 ; r=front hr=fist ar=200 t=-4
sweep .9 L : prop=broom hl=fist hr=fist hy=14 lx=0,1 ; l=chest r=side bend=14 t=-4 ; l=side r=chest bend=-6 t=4
wash_face .5 L : l=cheek r=cheek hl=open hr=open e=smug ; hy=6 al=-20 ar=-20 ; hy=20 al=20 ar=20
brush_teeth .22 L : r=mouth hr=fist prop=pen m=grit l=hip ; ar=-70 ; ar=-105
comb .8 L : r=headtop hr=fist prop=pen e=smug m=smirk ; ar=-60 t=-6 ; r=headside ar=-90 t=6
exercise .8 L : hl=fist hr=fist e=normal m=grit ; l=chest r=chest ; l=high r=high s=-.04
jumping_jack .7 L : hl=open hr=open e=happy ; l=down r=down d=14 ; l=high r=high f=-50,0 g=50,0 lift=30
toe_touch 1.6 L : hl=open hr=open ; l=up r=up ; l=knee r=knee d=55 bend=40 e=angry m=grit
carry 1 L : l=front r=front prop=gift hl=open hr=open e=angry m=grit bend=-6 ; f=20,-18 ; g=-20,-18
push .8 L : l=push r=push hl=open hr=open e=angry m=grit bend=18 ; f=20,0 hx=0 ; b=8 s=.04
pull .9 L : hl=fist hr=fist e=angry m=grit ; l=fwd r=fwd bend=10 ; l=pull r=pull bend=-20
pick_up 2 O : ; ; d=50 bend=30 r=knee hr=open lx=1,1 ; d=50 bend=30 r=knee hr=fist ; r=chest hr=fist e=happy m=smile
give 2 O : prop=gift ; l=belly r=belly ; l=fwd r=fwd e=happy m=smile bend=14 ; l=fwd r=fwd e=happy m=talk bend=14 ; l=fwd r=fwd e=happy m=grin bend=14
show_item 2 O : prop=flower ; r=belly hr=fist ; r=side hr=fist e=happy m=smile t=7 ; r=side hr=fist e=happy m=grin t=7
throw 1.4 O : ; r=chest prop=ball ; r=nape prop=ball bend=-18 e=angry m=grit ; r=punch hr=open bend=22 e=angry m=A ; r=low hr=open bend=10
catch 1.4 O : ; l=fwd r=fwd hl=open hr=open e=surprised lx=0,-1 ; l=chest r=chest prop=ball s=.07 e=surprised m=o ; l=chest r=chest prop=ball e=happy m=grin
sing 1 L : r=mouth hr=fist prop=mic l=side hl=open e=smug ; m=A t=-9 ; m=O t=9
knock .35 L : l=belt tn=20 ; r=fwd hr=fist ; r=chest hr=fist
search 2.4 L : r=brow hr=open ar=-60 bend=8 m=o e=surprised ; tn=-28 lx=-1,0 t=-8 ; tn=28 lx=1,0 t=8
peek 2 O : e=sly m=M ; ; t=-22 bend=-20 lx=1,0 ; t=-22 bend=-20 lx=1,0 ;
swim .9 L : hl=open hr=open e=happy rot=0 ; l=up r=side bend=10 ; l=side r=up bend=-10
drive .9 L : d=53 f=-75,0 g=75,0 hl=fist hr=fist e=normal ; l=chest r=fwd t=-7 ; l=fwd r=chest t=7
bag_walk .9 L : prop=bag r=down hr=fist e=happy m=smile ; f=34,-30 ; b=-7 ; g=-34,-30 ; b=-7
umbrella_hold 2.4 L : prop=umbrella r=side hr=fist e=happy m=smile ; t=-2 ; t=2
balloon_hold 2.4 L : prop=balloon r=hi hr=fist e=happy m=smile lx=1,-1 ; b=0 ; lift=28
flag_wave .9 L : prop=flag r=hi hr=fist e=happy m=A ; t=-6 r=up ; t=6 r=hi
clap .34 L : hl=open hr=open e=happy m=grin al=20 ar=20 ; l=open r=open ; l=clap r=clap b=4
pray 3 L : l=pray r=pray hl=open hr=open al=8 ar=8 e=smug m=M ; hy=14 ; hy=20 b=4
vote_hand 1.6 O : ; ; r=high hr=open e=happy m=A s=-.05 ; r=high hr=open e=happy m=E ; r=high hr=open e=happy m=smile
# comedy
punch .9 O : hl=fist hr=fist e=angry ; l=guard r=guard ; r=nape bend=-10 m=grit ; r=punch l=guard bend=16 m=A ; l=guard r=guard
fight_ready .6 L : l=guard r=guard hl=fist hr=fist e=angry m=grit ; b=0 g=20,0 ; b=8 g=20,0
slap_self 1.4 O : ; e=bored ; r=side hr=open e=angry ; r=cheek hr=open e=surprised m=O t=-18 hx=-20 ; r=cheek hr=open e=cry m=sad t=-6
hit_reaction 1.2 O : ; ; l=vee r=side hl=open hr=open e=surprised m=O bend=-35 dx=-60 ; l=side r=side e=cry m=A bend=-15 dx=-80 ; e=sad m=sad dx=-80
fall 1.4 O : ; e=surprised m=O ; l=vee r=vee hl=open hr=open e=scared m=scream rot=-35 lift=40 ; l=out r=out rot=-90 e=scared m=A s=.08 ; l=out r=out rot=-90 e=sleepy m=o
get_up 1.6 O : ; rot=-90 e=sleepy l=out r=out ; rot=-45 e=sad d=31 ; d=37 bend=20 l=knee r=knee e=sad ; e=bored
trip 1.2 O : ; f=30,-30 ; bend=50 f=-50,-70 l=up r=up hl=open hr=open e=scared m=scream lift=50 ; bend=65 d=43 l=low r=low e=cry m=grit s=.08 ; bend=10 d=43 e=sad m=sad
dizzy 1.6 L : e=sleepy m=o l=side r=side hl=open hr=open ; t=-14 hx=-22 bend=-10 lx=-1,-1 ; lx=1,-1 bend=0 ; t=14 hx=22 bend=10 lx=1,1 ; lx=-1,1
faint 2 O : e=sad ; r=forehead hr=open ; r=forehead hr=open e=sleepy m=o t=14 bend=-12 ; rot=-90 e=sleepy m=o ; rot=-90 e=sleepy m=rest
hide_face 2 L : l=eye r=eye hl=open hr=open e=smug m=M ; t=-4 d=30 ; t=4 d=30
victory_dance .7 L : l=fist r=side hl=fist hr=open e=smug m=grin ; l=side r=fist hl=open hr=fist t=8 b=8 ; t=-8
# dance
dance_bhangra .6 L : l=vee r=vee hl=point hr=point e=happy m=grin ; f=0,-60 t=-9 b=-10 ; l=up r=up b=8 ; g=0,-60 t=9 b=-10 ; l=up r=up b=8
dance_disco 1 L : hr=point l=hip e=smug m=smirk ; r=vee t=-8 g=30,0 hx=-12 ; r=pointdn t=8 f=-30,0 hx=12
dance_wave .9 L : hl=open hr=open e=happy m=smile ; l=out r=low bend=14 ; l=shrug r=shrug bend=0 ; l=low r=out bend=-14 ; l=shrug r=shrug
dance_twist .7 L : l=fwd r=fwd hl=fist hr=fist e=happy m=A ; d=35 bend=16 hx=-14 ; d=10 bend=-16 hx=14
dance_hands_up .55 L : l=up r=up hl=open hr=open e=happy m=A ; t=-8 bend=-9 al=-25 ar=-25 ; t=8 bend=9 al=25 ar=25
dance_robot 1.2 L : hl=open hr=open e=normal m=M ; l=out r=down tn=-20 ; l=out r=down tn=-20 ; l=down r=up tn=20 ; l=down r=up tn=20
dance_shoulder .45 L : l=shrug r=shrug hl=open hr=open e=smug m=smirk ; t=-9 b=0 hx=-10 ; t=9 b=10 hx=10
dance_jump .6 L : l=vee r=vee hl=open hr=open e=happy m=grin ; d=30 s=.05 ; lift=80 f=-30,-20 g=30,-20
'''

NUM={'al':'handaL','ar':'handaR','d':'drop','b':'bob','s':'squash','t':'tilt','hx':'hx','hy':'hy','tn':'turn','dx':'dx'}
DEF={'bend':'bend','lift':'lift','rot':'rot','st':'stretch'}
def reach(side,spot):
    """side -1 = left arm, 1 = right. Returns wrist and elbow; the elbow always bends outward/down."""
    S=(945+side*(95 if side<0 else 110),535); out,dy=SPOT[spot]; W=(S[0]+side*out,S[1]+dy)
    vx,vy=W[0]-S[0],W[1]-S[1]; d=math.hypot(vx,vy) or 1
    bone=max(78,d*.535); h=math.sqrt(max(0,bone*bone-(d/2)**2))*.8
    cands=[((S[0]+W[0])/2-vy/d*h*k,(S[1]+W[1])/2+vx/d*h*k) for k in (1,-1)]
    return W,max(cands,key=lambda p:side*p[0]+.6*p[1])

def pose(tokens):
    k={t.split('=')[0]:t.split('=')[1] for t in tokens}
    n={v:float(k.get(s,0)) for s,v in NUM.items()}
    n.update(bend=float(k.get('bend',0)),lift=float(k.get('lift',0)),rot=float(k.get('rot',0)),stretch=float(k.get('st',1)))
    for s,v in (('f','footL'),('g','footR'),('lx','look')): n[v]=tuple(map(float,k.get(s,'0,0').split(',')))
    for s,side,name in (('l',-1,'L'),('r',1,'R')):
        W,El=reach(side,k.get(s,'down')); n['wrist'+name]=W; n['elbow'+name]=El
    words=dict(handL=k.get('hl','fist'),handR=k.get('hr','fist'),expr=k.get('e','normal'),mouth_=k.get('m','rest'),prop=k.get('prop'))
    return n,words

ANIMS={}; CATS={}; cat=''
for line in LIB.strip().split('\n'):
    if line.startswith('#'): cat=line[1:].strip(); continue
    head,body=line.split(':',1); name,dur,kind=head.split(); parts=body.split(';')
    base=parts[0].split(); keys=[pose(base+p.split()) for p in parts[1:]]
    ANIMS[name]=(float(dur),kind=='L',keys); CATS.setdefault(cat,[]).append(name)

def mix(a,b,u): return tuple(p+(q-p)*u for p,q in zip(a,b)) if isinstance(a,tuple) else a+(b-a)*u

def play(name,t,speed=1.0):
    """All the character arguments for animation `name` at time t (seconds)."""
    dur,loop,keys=ANIMS[name]; n=len(keys); t*=speed
    u=(t/dur%1)*n if loop else min(t/dur,1)*(n-1)
    i=min(int(u),n-1); j=(i+1)%n if loop else min(i+1,n-1); f=u-i
    e=f*f*(3-2*f)                                   # ease in / out between keys
    (a,wa),(b,wb)=keys[i],keys[j]
    out={k:mix(a[k],b[k],e) for k in a}
    out.update(wa if e<.5 else wb)                  # hands, face and props switch half way
    deform={k:out.pop(k) for k in ('bend','lift','rot','stretch')}
    if deform!=dict(bend=0,lift=0,rot=0,stretch=1): out['deform']=deform
    out['bob']+=2.5*math.sin(t*2.6)                 # keeps breathing on holds
    out['blink']=(t%3.1)>2.98
    if out['mouth_']=='talk': out['mouth_']=('A','E','M','O','E','rest')[int(t*9)%6]
    return out

def preview(out,who=None,only=None):
    from playwright.sync_api import sync_playwright
    from motion import figure,load,T,frame,ALL
    names=[n for c,v in CATS.items() if only in (None,c) for n in v]
    pages=[names[i:i+8] for i in range(0,len(names),8)]
    with sync_playwright() as pw:
        br=pw.chromium.launch(); pg=br.new_page(viewport={'width':1280,'height':720})
        ff=subprocess.Popen(['ffmpeg','-y','-v','error','-f','image2pipe','-framerate','12','-i','-','-c:v','libx264','-crf','23','-r','24','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
        for p,page in enumerate(pages):
            for f in range(24):
                body=''
                for k,n in enumerate(page):
                    x,y=160+(k%4)*320,310+(k//4)*350; w=who or ALL[(p*8+k)%len(ALL)]
                    a=play(n,f/12)
                    a['dx']=max(-90,min(90,a['dx']*.1))
                    body+=figure(w,x,y,.27,**a)+T(x,y+32,f'{n} ({w})')
                load(pg,frame(body,1280,720)); ff.stdin.write(pg.screenshot())
        ff.stdin.close(); ff.wait(); br.close()

if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='preview': preview(*sys.argv[2:])
    else: print(len(ANIMS)); [print(c,v) for c,v in CATS.items()]
