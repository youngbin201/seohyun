"""VRChat, step 3: numbers for the Unity script (unity/Editor/setup.json) and the list of shots for the menu icons. Run from ../model"""
import pickle,json,numpy as np
C=pickle.load(open('../vrchat/build/vrc.pkl','rb')); VERSION='1.0'; r=lambda v,n=5:[round(float(x),n) for x in v]
srgb=lambda v:[float(12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055) for x in v]
mats=[]
for n,(tex,shade,shift,toony,width,line,two) in C['toon'].items():      # MToon numbers -> lilToon: border of the shade and its softness on the half-lambert scale, outline in cm
    if n not in C['mats']: continue
    mats.append(dict(name=n,tex=tex,shade=r(srgb(shade),4),line=r(srgb(line or [0,0,0]),4),border=round(.5-shift/2,4),blur=round(1-toony,4),width=round(width*100,4),twoSided=bool(two),lines=n=='Face_Lines',normal=tex!='faceparts',vertexWidth=n=='Hoodie'))
tex=[dict(name=n+'_albedo',size=s,alpha=n=='faceparts') for n,s in(('face',2048),('body',2048),('hair',4096),('hoodie',2048),('inner',2048),('faceparts',2048))]+[dict(name=n+'_normal',size=s,alpha=False) for n,s in(('face',1024),('body',1024),('hair',2048),('hoodie',2048),('inner',2048))]
mx=np.array([-1.,1,1]); col=[]      # Unity's X runs the other way
def add(name,k): c=[c for c in C['col'] if c['grp'] in k[0] and c['bone']==k[1]][k[2]]; a,b=c['a']*mx,None if c['b'] is None else c['b']*mx; col.append(dict(name=name,bone=c['bone'],pos=r(a if b is None else (a+b)/2),dir=r([0,1,0] if b is None else (b-a)/np.linalg.norm(b-a)),radius=round(c['r'],4),height=0. if b is None else round(float(np.linalg.norm(b-a))+2*c['r'],4)))
add('Upper',(['torso'],'UpperChest',0)); add('Hood',(['torso'],'UpperChest',1)); add('Chest',(['torso'],'Chest',0)); add('Bust_L',(['bust'],'Breast_L',0)); add('Bust_R',(['bust'],'Breast_R',0))
P=lambda root,pull,spring,gravity,immobile,angle,radius,touch=True,colliders=(),squish=0.,falloff=1.:dict(root=root,pull=pull,spring=spring,gravity=gravity,falloff=falloff,immobile=immobile,angle=angle,radius=radius,squish=squish,touch=touch,colliders=list(colliders))
phys=[P('Hair_Back',.18,.35,.45,.35,60,.016,colliders=['Hood','Chest']),P('Hair_Side',.18,.35,.45,.35,55,.014,colliders=['Upper','Bust_L','Bust_R']),P('Hair_Cheek',.35,.3,.2,.35,25,.008),P('Hair_Bang',.4,.3,.15,.35,18,.008),P('Hair_Fly',.3,.55,.1,.35,30,.004),P('String',.2,.45,.6,.35,60,.006,colliders=['Bust_L','Bust_R'])]
phys+=[P(f'Breast_{S}',.32,.55,0.,.5,14,.05,touch=False,falloff=0.) for S in 'LR']
con=[dict(bone=b,source=s,weight=w,twist=a=='y') for b,s,w,a in C['con']]
face=[dict(name=n,shape='Expr_'+n,id=i+1,gesture=g,eyes=e,mouth=m) for i,(n,g,e,m) in enumerate((('Smile',7,0,0),('Happy',4,1,1),('Grin',0,0,0),('Wink',3,1,0),('Shy',6,0,0),('Cat',5,0,0),('Surprise',2,0,1),('Angry',1,0,0),('Sad',0,0,0),('Pout',0,0,0),('Bored',0,0,0)))]
for f in face: f['eyes']=bool(f['eyes']); f['mouth']=bool(f['mouth'])
vis=['vrc.v_'+k.lower() if k not in('PP','FF','TH','DD','kk','CH','SS','nn','RR') else 'vrc.v_'+k.lower() for k in('sil','PP','FF','TH','DD','kk','CH','SS','nn','RR','aa','E','ih','oh','ou')]
sh=[p for p in C['parts'] if p['obj']=='Body'][0]['morph']; assert all(v in sh for v in vis),[v for v in vis if v not in sh]; assert all(f['shape'] in sh for f in face)
json.dump(dict(version=VERSION,materials=mats,textures=tex,colliders=col,physbones=phys,constraints=con,human=[dict(bone=b,human=h) for b,h in C['hum'].items()],faces=face,visemes=vis,view=r([0,C['eye'][1],C['eye'][2]+.004]),lookSide=C['look']['side'],lookUp=C['look']['up'],lookDown=C['look']['down']),open('../vrchat/unity/Editor/setup.json','w'),indent=1)
wear=dict(off=['Bra','Panty'],shapes=dict(Shrink_Hoodie=1,Shrink_Shorts=1)); f=lambda n:dict(wear,shapes=dict(wear['shapes'],**{'Expr_'+n:1}),at=[0,1.437,0],d=.74,az=0)
all_=['Body','Body_base','Hair','Bra','Panty','Hoodie','Shorts']; only=lambda k,**a:dict(name=k,off=[x for x in all_ if x!=k],clip='tpose' if k=='Shorts' else 'stand',t=1,shapes={},clear=1,**a)
json.dump([dict(f(q['name']),name='Face_'+q['name'],clear=1) for q in face]+[only('Hoodie',at=[0,1.08,0],d=2.5,az=12),only('Shorts',at=[0,.80,0],d=1.15,az=12)],open('../vrchat/build/icons.json','w'))
# colliders must not push anything that hangs at rest
at={b['name']:b for b in C['bones']}
for p in phys:
    bs=[b for b in C['bones'] if b.get('chain') and (b['name'].startswith(p['root']) or p['root']==b['name'])]
    for cn in p['colliders']:
        c=next(c for c in col if c['name']==cn); B=at[c['bone']]; X=np.array([(B['O'].T@(b['pos']-B['pos']))*mx for b in bs if not b['name'][:-2].endswith('_1') and not b['name'].endswith('_1')]); a=np.array(c['pos']); h=max(0,c['height']/2-c['radius']); t=np.clip((X-a)@np.array(c['dir']),-h,h); d=np.linalg.norm(X-a-t[:,None]*np.array(c['dir']),axis=1)-c['radius']-p['radius']; print(' ',p['root'],cn,'nearest at rest',round(float(d.min())*1000,1),'mm')
n=sum(1 for b in C['bones'] if b.get('chain') or b['name'].startswith(('Breast','Hair_','String'))); print('materials',len(mats),'physics',len(phys),'moving bones',n,'constraints',len(con),'colliders',len(col))
