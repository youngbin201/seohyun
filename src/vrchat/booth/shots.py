"""BOOTH pictures, step 1: shot lists for look.cjs (always dressed).  python shots.py <folder>"""
import json,sys
D={"Shrink_Hoodie":1,"Shrink_Shorts":1}; s=lambda name,clip,t,az,at,d,sh={},**k:dict(name=name,clip=clip,t=t,az=az,at=at,d=d,off=["Bra","Panty"],shapes=dict(D,**sh),clear=1,**k); w=lambda n,l:json.dump(l,open(f'{sys.argv[1]}/{n}.json','w'))
w('hero',[s('hero','hello',1.1,-12,[0,1.02,0],3.75,{"Expr_Smile":1},el=1)])
w('turn',[s(f'turn{i}','stand',1,a,[0,.775,0],4.95,el=2) for i,a in enumerate((0,35,90,180))])
F='Smile Happy Grin Wink Shy Cat Surprise Angry Sad Pout Bored'.split()
w('face',[s('face0','apose',0,10,[0,1.42,0],1.28)]+[s(f'face{i+1}','apose',0,-10 if f in('Shy','Pout') else 10,[0,1.42,0],1.28,{'Expr_'+f:1}) for i,f in enumerate(F)])
H={"HemUp_L":1,"HemUp_R":1}
w('pose',[s('pose0','walkhappy',.35,30,[0,.80,0],4.9,{"Expr_Happy":1},el=2),s('pose1','sit',1.2,38,[0,.64,.1],4.9,dict(H),el=2),s('pose2','thumb',1.1,-38,[0,.80,0],4.9,{"Expr_Grin":1},el=2),s('pose3','salute',1,24,[0,.80,0],4.9,el=2),s('pose4','phone',1,-24,[0,.80,0],4.9,{"Expr_Smile":1},el=2),s('pose5','clap',.6,20,[0,.80,0],4.9,{"Expr_Happy":1},el=2)])
