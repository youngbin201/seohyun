"""BOOTH pictures, step 1: shot lists for look.cjs (always dressed).  python shots.py <folder>"""
import json,sys
D={"Shrink_Hoodie":1,"Shrink_Shorts":1}; s=lambda name,clip,t,az,at,d,sh={},**k:dict(name=name,clip=clip,t=t,az=az,at=at,d=d,off=["Bra","Panty"],shapes=dict(D,**sh),clear=1,**k); w=lambda n,l:json.dump(l,open(f'{sys.argv[1]}/{n}.json','w'))
w('hero',[s('hero','hello',1.1,-12,[0,1.02,0],3.75,{"Expr_Smile":1},el=1)])
w('turn',[s(f'turn{i}','stand',1,a,[0,.775,0],4.95,el=2) for i,a in enumerate((0,35,90,180))])
F='Smile Happy Grin Wink Shy Cat Surprise Angry Sad Pout Bored'.split()
w('face',[s('face0','apose',0,10,[0,1.42,0],1.28)]+[s(f'face{i+1}','apose',0,-10 if f in('Shy','Pout') else 10,[0,1.42,0],1.28,{'Expr_'+f:1}) for i,f in enumerate(F)])
H={"HemUp_L":1,"HemUp_R":1}
w('pose',[s('pose0','walkhappy',.35,30,[0,.80,0],4.9,{"Expr_Happy":1},el=2),s('pose1','sit',1.2,38,[0,.64,.1],4.9,dict(H),el=2),s('pose2','thumb',1.1,-38,[0,.80,0],4.9,{"Expr_Grin":1},el=2),s('pose3','salute',1,24,[0,.80,0],4.9,el=2),s('pose4','phone',1,-24,[0,.80,0],4.9,{"Expr_Smile":1},el=2),s('pose5','clap',.6,20,[0,.80,0],4.9,{"Expr_Happy":1},el=2)])
# the same cameras as unity/Editor/HanSeohyunCheck.cs, for ../kit
f=lambda n,a,y,d,sh={}:dict(s(n,'tpose',0,a,[0,y,0],d,sh),clear=0)
w('ref1',[f('1_front',0,.8,5.4),f('2_quarter',35,.8,5.4),f('3_side',90,.8,5.4),f('4_back',180,.8,5.4)]); w('ref2',[f('5_face',10,1.42,1.5),f('6_smile',10,1.42,1.5,{"Expr_Smile":1}),f('7_happy',10,1.42,1.5,{"Expr_Happy":1}),f('8_mouth_aa',10,1.42,1.5,{"vrc.v_aa":1})])
