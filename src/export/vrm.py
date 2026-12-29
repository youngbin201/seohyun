"""export, step 5: VRM 1.0 (toon material, spring bones, expressions, look-at, helper bones as constraints) and the 25 motions as .vrma. Run from model"""
import sys,os,pickle,json,struct,cv2,numpy as np
sys.path[:0]=['.','../export']
from scipy.spatial.transform import Rotation as Ro
from helpers import cap
import glb; from glb import W as Glb,unit,thin
M=pickle.load(open('../export/build/model.pkl','rb')); B={b['name']:b for b in M['bones']}; EX='../../export/'; qm=lambda q:Ro.from_quat(q).as_matrix(); I3=np.eye(3)
# ------------------------------------------------ skeleton: the humanoid bones carry the whole turn, helpers follow by constraints
HUM=dict(hips='hips',spine='spine',chest='chest',upperChest='upperChest',neck='neck',head='head')
for S,s in(('L','left'),('R','right')):
    HUM.update({f'shoulder_{S}':s+'Shoulder',f'upperArm_{S}':s+'UpperArm',f'lowerArm_{S}':s+'LowerArm',f'hand_{S}':s+'Hand',f'thigh_{S}':s+'UpperLeg',f'calf_{S}':s+'LowerLeg',f'foot_{S}':s+'Foot',f'toes_{S}':s+'Toes'})
    for f,g in(('thumb','Thumb'),('index','Index'),('middle','Middle'),('ring','Ring'),('pinky','Little')):
        for i,k in enumerate(('Metacarpal','Proximal','Distal') if f=='thumb' else ('Proximal','Intermediate','Distal')): HUM[f'{f}{i+1}_{S}']=s+g+k
bones=[]; at={}
def bone(name,parent,like,pos=None): at[name]=len(bones); bones.append(dict(name=name,parent=parent,like=like,pos=B[like]['pos'] if pos is None else pos,O=B[like]['O']))
FOLD={}
def add(b):
    n=b['name']
    if b['helper']: return
    bone(n,b['parent'],n); FOLD[n]=n
for b in M['bones']: add(b)
CON={}; VRC='vrchat' in sys.argv      # python vrm.py vrchat: only data for ../vrchat, with the plainer helper bones that VRChat's own constraints can move for certain
for S in 'LR':
    def helper(n,par,like,con): bone(f'{n}_{S}',f'{par}_{S}' if par!='hips' else 'hips',f'{like}_{S}'); CON[f'{n}_{S}']=(con[0],f'{con[1]}_{S}',con[2])
    if not VRC:
        helper('upperArmSwing','shoulder','upperArm',('aim','lowerArm',1.)); helper('shoulderHalf','shoulder','upperArm',('rotation','upperArmSwing',.5)); helper('elbowHalf','upperArm','lowerArm',('rotation','lowerArm',.5)); helper('lowerArmTwist','lowerArm','lowerArm',('roll','hand',.62))
        helper('thighSwing','hips','thigh',('aim','calf',1.)); helper('hipHalf','hips','thigh',('rotation','thighSwing',.5)); helper('kneeHalf','thigh','calf',('rotation','calf',.5)); helper('calfTwist','calf','calf',('roll','foot',.45))
        helper('sleeve','shoulder','upperArm',('aim','lowerArm',1.)); helper('sleeveHalf','shoulder','upperArm',('rotation','sleeve',.5)); helper('sleeveLower','sleeve','lowerArm',('aim','hand',1.)); helper('sleeveElbow','sleeve','lowerArm',('rotation','sleeveLower',.5)); helper('sleeveCuff','sleeveLower','hand',('aim','middle1',.72))
        FOLD.update({f'upperArm_{S}':f'upperArmSwing_{S}',f'upperArmTwist_{S}':f'upperArm_{S}',f'thigh_{S}':f'thighSwing_{S}',f'thighTwist_{S}':f'thigh_{S}'}); FOLD.update({f'{h}_{S}':f'{h}_{S}' for h in('shoulderHalf','elbowHalf','lowerArmTwist','hipHalf','kneeHalf','calfTwist','sleeve','sleeveHalf','sleeveLower','sleeveElbow','sleeveCuff')})
    else:
        helper('shoulderHalf','shoulder','upperArm',('rotation','upperArm',.5)); helper('elbowHalf','upperArm','lowerArm',('rotation','lowerArm',.5)); helper('lowerArmTwist','lowerArm','lowerArm',('roll','hand',.55)); helper('hipHalf','hips','thigh',('rotation','thigh',.5)); helper('kneeHalf','thigh','calf',('rotation','calf',.5))
        FOLD.update({f'{a}_{S}':f'{b}_{S}' for a,b in dict(upperArmTwist='upperArm',thighTwist='thigh',calfTwist='calf',sleeve='upperArm',sleeveHalf='shoulderHalf',sleeveLower='lowerArm',sleeveElbow='elbowHalf',sleeveCuff='hand').items()}); FOLD.update({f'{h}_{S}':f'{h}_{S}' for h in('shoulderHalf','elbowHalf','lowerArmTwist','hipHalf','kneeHalf')})
    e=B[f'breast_{S}']; bone(f'breast_{S}_end',f'breast_{S}',f'breast_{S}',e['pos']+e['O'][:,1]*.085)
import re
SH={}
for b in bones:
    m=re.match(r'string_(\d+|end)',b['name'])
    if m: k=8 if m[1]=='end' else int(m[1]); SH[b['name']]=np.array([0,0,.0055])*min(1,(k-1)/1.); b['pos']=b['pos']+SH[b['name']]
PAR={b['name']:b['parent'] for b in bones}; T_=lambda n:(bones[at[PAR[n]]]['O'].T@(bones[at[n]]['pos']-bones[at[PAR[n]]]['pos'])) if PAR[n] else bones[at[n]]['pos']; OFF={n:T_(n) for n in at}
order=[]
def walk(n):
    order.append(n); [walk(c['name']) for c in bones if c['parent']==n]
walk('root'); assert len(order)==len(bones)
def full(rot,f):
    """local turns of the humanoid bones of one frame of a clip: upper arm and thigh take their whole twist"""
    q={n:rot[n][f] for n in HUM}
    for S in 'LR':
        for a in('upperArm','thigh'): q[f'{a}_{S}']=(Ro.from_quat(rot[f'{a}_{S}'][f])*Ro.from_quat(rot[f'{a}Twist_{S}'][f])).as_quat()
    return q
def fromto(a,b):
    a,b=unit(a),unit(b); v=np.cross(a,b); s=np.linalg.norm(v); c=a@b
    return I3 if s<1e-12 else Ro.from_rotvec(v/s*np.arctan2(s,c)).as_matrix()
def slerp(A,Bm,w): return A@Ro.from_rotvec(Ro.from_matrix(A.T@Bm).as_rotvec()*w).as_matrix()
Y=np.array([0,1.,0])
def pose(loc,hips,rest=None):
    """world turn and place of every bone; rest = local turns of the rest pose, needed for the constraints"""
    R={}; P={}; L={}
    def fk(n):
        p=PAR[n]; t=hips if n=='hips' else OFF[n]; R[n]=(R[p] if p else I3)@L[n]; P[n]=(P[p]+R[p]@t) if p else np.asarray(t,float)
    for n in order: L[n]=loc.get(n,rest[n] if rest else None)
    for n in order: fk(n)
    if rest:
        for _ in range(3):
            for n in order:
                if n in CON:
                    kind,src,w=CON[n]; dr=rest[n]
                    if kind=='rotation': L[n]=slerp(dr,dr@(rest[src].T@L[src]),w)
                    elif kind=='aim': pw=R[PAR[n]]; q=fromto(pw@dr@Y,P[src]-P[n]); L[n]=slerp(dr,pw.T@q@pw@dr,w)
                    else: d=rest[src].T@L[src]; d=dr.T@(rest[src]@d@rest[src].T)@dr; L[n]=slerp(dr,dr@fromto(Y,d@Y).T@d,w)
                fk(n)
    return R,P,L
own={n:(bones[at[PAR[n]]]['O'].T if PAR[n] else I3)@bones[at[n]]['O'] for n in order}   # local turns in the A-pose the character was made in
tp=next(a for a in M['anims'] if a['id']=='tpose'); q=full(tp['rot'],0); rest=dict(own); rest.update({n:qm(v) for n,v in q.items()}); like={'upperArmSwing':'upperArm','shoulderHalf':'upperArm','elbowHalf':'lowerArm','thighSwing':'thigh','hipHalf':'thigh','kneeHalf':'calf','sleeve':'upperArm','sleeveHalf':'upperArm','sleeveLower':'lowerArm','sleeveElbow':'lowerArm','sleeveCuff':'hand'}
for S in 'LR':
    for h,k in like.items():
        if f'{h}_{S}' in at: rest[f'{h}_{S}']=rest[f'{k}_{S}']
    for h in('lowerArmTwist','calfTwist'):
        if f'{h}_{S}' in at: rest[f'{h}_{S}']=I3
hipT=tp['loc']['hips'][0]; RT,PT,_=pose({},hipT,rest); low=min(PT['foot_L'][1],PT['foot_R'][1]); RT0,PT0,_=pose(rest,hipT)
print('constraints leave the T-pose alone:',max(np.abs(RT[n]-RT0[n]).max() for n in order).round(5))
RA,PA,_=pose({n:own[n] for n in HUM},bones[at['hips']]['pos'],rest); names=order; ix={n:i for i,n in enumerate(names)}
Mx=np.zeros((len(names),3,4))
for n in names: r=RA[n]@RT[n].T; Mx[ix[n],:,:3]=r; Mx[ix[n],:,3]=PA[n]-r@PT[n]
# ------------------------------------------------ meshes: shaped so that the A-pose comes out exactly as sculpted
old=[b['name'] for b in M['bones']]
def turn(p):
    D=np.zeros((len(p['V']),len(names))); 
    for c in range(p['J'].shape[1]):
        for j in np.unique(p['J'][:,c][p['W'][:,c]>0]): k=(p['J'][:,c]==j)&(p['W'][:,c]>0); D[k,ix[FOLD[old[j]]]]+=p['W'][k,c]
    D=np.asarray(cap(D,4),float); J=np.argsort(-D,1,kind='stable')[:,:4]; w=np.take_along_axis(D,J,1); w=np.where(w<2e-3,0,w); w/=w.sum(1,keepdims=True); J=np.where(w>0,J,0); A=np.einsum('nk,nkij->nij',w,Mx[J]); Li=np.linalg.inv(A[:,:,:3]); off=np.zeros_like(p['V']); [np.add(off,D[:,[ix[n]]]*d,out=off) for n,d in SH.items()]; V=np.einsum('nij,nj->ni',Li,p['V']+off-A[:,:,3]); N=unit(np.einsum('nji,nj->ni',A[:,:,:3],p['N'])); t=np.c_[unit(np.einsum('nij,nj->ni',Li,p['tan'][:,:3])),p['tan'][:,3]]
    return dict(p,V=V,N=N,tan=t,J=J,W=w,morph={k:np.einsum('nij,nj->ni',Li,d) for k,d in p['morph'].items()})
src=[]
for p in M['parts']:   # the folds under the arms get no drawn line: its shell would show there as a black patch
    if p['obj']!='Hoodie': src.append(p); continue
    c=p['V'][p['T']].mean(1); near=np.minimum(np.linalg.norm(c-[.14,1.115,-.005],axis=1),np.linalg.norm(c-[-.14,1.115,-.005],axis=1))<.085
    for q,mt in((~near,'Hoodie'),(near,'Hoodie_Fold')):
        u,i=np.unique(p['T'][q],return_inverse=True); src.append(dict(p,mat=mt,T=i.reshape(-1,3),morph={k:v[u] for k,v in p['morph'].items()},**{k:p[k][u] for k in('V','N','uv','J','W','tan')}))
parts=[turn(p) for p in src]; print('points',sum(len(p['V']) for p in parts),'height',max(p['V'][:,1].max() for p in parts).round(3),'lowest',min(p['V'][:,1].min() for p in parts).round(4))
# ------------------------------------------------ write
def skeleton(g,use):
    N=g.j['nodes']; id={}
    for n in use:
        t=hipT if n=='hips' else OFF[n]; q=Ro.from_matrix(rest[n]).as_quat(); k=dict(name=n,translation=[round(float(v),7) for v in t])
        if abs(q[3])<1-1e-12: k['rotation']=[float(v) for v in q]
        id[n]=len(N); N.append(k)
    for n in use:
        if PAR[n]: N[id[PAR[n]]].setdefault('children',[]).append(id[n])
    return id
srgb=lambda *c:[round(float((v/255)**2.2),5) for v in c]; tint=lambda *c:[round(float(v**2.2),5) for v in c]
#        picture     shade tint          shift toony outline (m) colour of the line   normal map
TOON=dict(Skin_Face=('face',tint(.975,.845,.815),.30,.80,.0007,srgb(66,26,27),False),Skin_Body=('body',tint(.930,.735,.700),.06,.72,.0007,srgb(96,42,38),False),Hoodie=('hoodie',tint(.62,.59,.65),.02,.72,.0009,srgb(26,24,26),True),Hoodie_Fold=('hoodie',tint(.62,.59,.65),.02,.72,0,None,True),Shorts=('inner',tint(.56,.54,.60),.02,.72,.0009,srgb(12,11,12),True),Underwear=('inner',tint(.76,.69,.71),.06,.72,.0006,srgb(150,128,126),True),Hair=('hair',tint(.68,.63,.68),.02,.78,.00042,srgb(28,20,20),True),Face_Parts=('faceparts',tint(.93,.90,.93),.45,.9,0,None,False),Face_Lines=('faceparts',tint(1,1,1),.8,.9,0,None,False))
def materials(g):
    ix={}
    for n,(t,sh,shift,toony,line,lc,nm) in TOON.items():
        c=g.tex(t+'_albedo'); mt=dict(specVersion='1.0',transparentWithZWrite=False,renderQueueOffsetNumber=0,shadeColorFactor=sh,shadeMultiplyTexture=dict(index=c),shadingShiftFactor=shift,shadingToonyFactor=toony,giEqualizationFactor=.9,parametricRimColorFactor=[.05,.045,.045] if n not in('Face_Parts','Face_Lines') else [0,0,0],parametricRimFresnelPowerFactor=4.,parametricRimLiftFactor=0.,rimLightingMixFactor=1.,outlineWidthMode='worldCoordinates' if line else 'none',outlineWidthFactor=line,outlineColorFactor=lc or [0,0,0],outlineLightingMixFactor=1.)
        m=dict(name=n,doubleSided=not n.startswith('Skin'),pbrMetallicRoughness=dict(baseColorTexture=dict(index=c),metallicFactor=0.,roughnessFactor=.9),extensions=dict(VRMC_materials_mtoon=mt))
        if nm: m['normalTexture']=dict(index=g.tex(t+'_normal'),scale=1.)
        if n=='Face_Lines': m['alphaMode']='BLEND'
        ix[n]=len(g.j['materials']); g.j['materials'].append(m)
    return ix
g=Glb(); g.j['scenes'][0]['nodes']=[]; id=skeleton(g,names); g.j['scenes'][0]['nodes'].append(id['root']); mi=materials(g)
ib=np.tile(np.eye(4),(len(names),1,1))
for k,n in enumerate(names): ib[k,:3,:3]=RT[n].T; ib[k,:3,3]=-RT[n].T@PT[n]
g.j['skins'].append(dict(name='Skeleton',joints=[id[n] for n in names],skeleton=id['root'],inverseBindMatrices=g.add(np.swapaxes(ib,1,2).reshape(-1,16)))); node={}; shapes={}
for o in glb.OBJ:
    ps=[p for p in parts if p['obj']==o]; node[o]=len(g.j['nodes']); shapes[o]=list(ps[0]['morph']); g.j['nodes'].append(dict(name=o,mesh=glb.mesh(g,o,ps,mi,False,False),skin=0)); g.j['scenes'][0]['nodes'].append(node[o])
AX={0:'X',1:'Y',2:'Z'}
for n,(kind,src,w) in CON.items():
    c=dict(source=id[src],weight=w)
    if kind=='aim': c['aimAxis']='PositiveY'
    if kind=='roll': c['rollAxis']='Y'
    g.j['nodes'][id[n]]['extensions']=dict(VRMC_node_constraint=dict(specVersion='1.0',constraint={kind:c}))
# expressions
def ex(*b,**k): return dict(morphTargetBinds=[dict(node=node[o],index=shapes[o].index(s),weight=1.) for o,s in b],isBinary=False,overrideBlink=k.get('blink','none'),overrideLookAt=k.get('look','none'),overrideMouth=k.get('mouth','none'))
f=lambda s,**k:ex(('Face',s),**k); has=lambda s:[(o,s) for o in glb.OBJ if s in shapes[o]]
preset=dict(happy=f('Expr_Happy',blink='block',look='block',mouth='blend'),angry=f('Expr_Angry',mouth='blend'),sad=f('Expr_Sad',mouth='blend'),relaxed=f('Expr_Smile',mouth='blend'),surprised=f('Expr_Surprise',mouth='blend'),aa=f('Mouth_A'),ih=f('Mouth_I'),ou=f('Mouth_U'),ee=f('Mouth_E'),oh=f('Mouth_O'),blink=f('Eye_Blink'),blinkLeft=f('Eye_Blink_L'),blinkRight=f('Eye_Blink_R'),lookUp=f('Look_Up'),lookDown=f('Look_Down'),lookLeft=f('Look_L'),lookRight=f('Look_R'))
custom=dict(grin=f('Expr_Grin',mouth='blend'),shy=f('Expr_Shy',mouth='blend'),pout=f('Expr_Pout',mouth='blend'),cat=f('Expr_Cat',mouth='blend'),wink=f('Expr_Wink',mouth='blend',blink='block'),bored=f('Expr_Bored'),hoodieOff=ex(*has('HoodieOff')),shortsOff=ex(*has('ShortsOff')),hemUpL=ex(('Hoodie','HemUp_L')),hemUpR=ex(('Hoodie','HemUp_R')))
# hair, cords, bust: colliders first, no wider than the hair at rest allows
eye=next(p for p in parts if p['obj']=='Face' and p['mat']=='Face_Parts')['V']; eye=eye[eye[:,2]>np.quantile(eye[:,2],.6)].mean(0)
def seg(p,a,b): d=b-a; t=np.clip(((p-a)@d)/max(d@d,1e-12),0,1); return np.linalg.norm(p-a-t[:,None]*d,axis=1)
chains={}
for n in names:
    if n.startswith(('hair','string')): m=re.match(r'(.+?)_(\d+|end)(_[LR])?$',n); chains.setdefault(m[1]+(m[3] or ''),[]).append(n)
fam=lambda c:next(k for k in('hairBack','hairSide','hairCheek','hairBang','hairFly','string') if c.startswith(k)); up=lambda c,*k:c.startswith(k)
#            stiffness root->tip  gravity drag radius groups
SPR=dict(hairBack=(1.0,.26,.26,.46,.010,('head','torso','arms')),hairSide=(.95,.22,.34,.50,.007,('head','torso','bust','arms')),hairCheek=(1.6,1.0,.02,.45,.003,('head',)),hairBang=(1.8,1.1,.01,.45,.003,('head',)),hairFly=(1.3,.8,.0,.5,.003,('head',)),string=(1.5,.75,.10,.45,.003,('cord',)))
pt=lambda n,x,y,z:RT[n].T@(np.array([x,y,z])-PT[n]); dz=PT['upperChest']-bones[at['upperChest']]['pos']; COL=[]
def col(grp,n,a,b,r):
    """place in the A-pose of the character; turned into the space of the bone"""
    a=np.asarray(a,float)+dz; b=None if b is None else np.asarray(b,float)+dz; COL.append(dict(grp=grp,node=n,a=a,b=b,r=r))
col('head','head',(0,1.474,-.012),None,.090); col('head','head',(0,1.42,.012),None,.062); col('head','neck',(0,1.31,-.018),(0,1.365,-.008),.046)
col('torso','upperChest',(-.075,1.225,-.030),(.075,1.225,-.030),.085); col('torso','chest',(-.055,1.06,-.005),(.055,1.06,-.005),.100); col('torso','upperChest',(-.03,1.275,-.075),(.03,1.275,-.075),.060); col('torso','upperChest',(0,1.15,.0),None,.120)
for S,s in(('L',1),('R',-1)):
    col('torso',f'shoulder_{S}',(.050*s,1.262,-.012),(.118*s,1.238,-.012),.056); col('bust',f'breast_{S}',(.066*s,1.150,.060),None,.076); col('cord',f'breast_{S}',(.056*s,1.150,.060),None,.110); col('cord','upperChest',(.030*s,1.215,.030),(.048*s,1.180,.045),.110)
    A,Bp,C=PT[f'upperArm_{S}'],PT[f'lowerArm_{S}'],PT[f'hand_{S}']; COL.append(dict(grp='arms',node=f'upperArm_{S}',a=A+(Bp-A)*.12,b=Bp,r=.052)); COL.append(dict(grp='arms',node=f'lowerArm_{S}',a=Bp,b=C,r=.044)); COL.append(dict(grp='arms',node=f'hand_{S}',a=PT[f'middle1_{S}'],b=None,r=.040))
for c in COL:
    nom=c['r']; who=''
    for k,js in chains.items():
        s=SPR[fam(k)]
        if c['grp'] in s[5]:
            p=np.array([PT[n] for n in js[1:]]); p=np.concatenate([p,(p[1:]+p[:-1])/2]); d=(seg(p,c['a'],c['b']) if c['b'] is not None else np.linalg.norm(p-c['a'],axis=1)).min()-s[4]-.0005
            if d<c['r']: c['r']=d; who=k
    print('  collider',c['grp'].ljust(6),c['node'].ljust(12),'wanted',round(nom*1000),'mm, room for',round(float(c['r'])*1000),who)
COL=[c for c in COL if c['r']>.02]; cj=[]; grp={}
for c in COL:
    o=[round(float(v),5) for v in RT[c['node']].T@(c['a']-PT[c['node']])]; sh=dict(sphere=dict(offset=o,radius=round(float(c['r']),5))) if c['b'] is None else dict(capsule=dict(offset=o,radius=round(float(c['r']),5),tail=[round(float(v),5) for v in RT[c['node']].T@(c['b']-PT[c['node']])])); grp.setdefault(c['grp'],[]).append(len(cj)); cj.append(dict(node=id[c['node']],shape=sh))
gn=list(grp); springs=[]
for k,js in chains.items():
    s0,s1,gr,dr,r,gs=SPR[fam(k)]; m=len(js)-1; js_=[dict(node=id[n],hitRadius=r,stiffness=round(s0+(s1-s0)*(i/max(m-1,1))**.7,3),gravityPower=gr,gravityDir=[0,-1,0],dragForce=dr) for i,n in enumerate(js)]; springs.append(dict(name=k,joints=js_,colliderGroups=[gn.index(q) for q in gs if q in gn]))
for S in 'LR': springs.append(dict(name=f'breast_{S}',joints=[dict(node=id[f'breast_{S}'],hitRadius=.02,stiffness=1.15,gravityPower=0.,gravityDir=[0,-1,0],dragForce=.16),dict(node=id[f'breast_{S}_end'],hitRadius=.02,stiffness=1.15,gravityPower=0.,gravityDir=[0,-1,0],dragForce=.16)]))
if VRC: pickle.dump(dict(names=names,parent=PAR,R=RT,P=PT,rest=rest,own=own,hipT=hipT,parts=parts,con=CON,hum=HUM,chains=chains,col=COL,eye=eye,toon=TOON),open('../export/build/tpose_vrc.pkl','wb')); sys.exit()
meta=dict(name='한서현',version='1.0',authors=['youngbin201'],copyrightInformation='youngbin201',licenseUrl='https://vrm.dev/licenses/1.0/',avatarPermission='everyone',allowExcessivelyViolentUsage=True,allowExcessivelySexualUsage=True,commercialUsage='corporation',allowPoliticalOrReligiousUsage=False,allowAntisocialOrHateUsage=False,creditNotation='unnecessary',allowRedistribution=False,modification='allowModification')
th='../export/build/thumb.png'
if os.path.exists(th): g.j['images'].append(dict(name='thumbnail',mimeType='image/png',bufferView=g.view(open(th,'rb').read()))); meta['thumbnailImage']=len(g.j['images'])-1
rm=lambda a,b:dict(inputMaxValue=a,outputScale=b)
g.j['extensionsUsed']=['VRMC_vrm','VRMC_materials_mtoon','VRMC_springBone','VRMC_node_constraint']
g.j['extensions']=dict(VRMC_vrm=dict(specVersion='1.0',meta=meta,humanoid=dict(humanBones={v:dict(node=id[k]) for k,v in HUM.items()}),firstPerson=dict(meshAnnotations=[dict(node=node[o],type='thirdPersonOnly' if o in('Face','Hair') else 'both') for o in glb.OBJ]),lookAt=dict(offsetFromHeadBone=[0.,round(float(eye[1]-PT['head'][1]),4),round(float(eye[2]-PT['head'][2]),4)],type='expression',rangeMapHorizontalInner=rm(45,1.),rangeMapHorizontalOuter=rm(45,1.),rangeMapVerticalDown=rm(30,1.),rangeMapVerticalUp=rm(30,1.)),expressions=dict(preset=preset,custom=custom)),VRMC_springBone=dict(specVersion='1.0',colliders=cj,colliderGroups=[dict(name=k,colliders=v) for k,v in grp.items()],springs=springs))
g.j['asset'].pop('copyright',None); s=g.write(EX+'HanSeohyun.vrm'); print('VRM',round(s/1e6,1),'MB; springs',len(springs),'joints',sum(len(q['joints']) for q in springs),'colliders',len(cj),'constraints',len(CON),'eye',eye.round(3))
# ------------------------------------------------ motions as .vrma
os.makedirs(EX+'vrma',exist_ok=True); use=[n for n in names if n in HUM or n=='root']; tot=0
for a in M['anims']:
    g=Glb(); g.j.update(scenes=[dict(name=a['id'],nodes=[0])]); [g.j.pop(k) for k in('samplers',)]; id2=skeleton(g,use); ch=[]; sa=[]; F=len(a['t']); fr=dict(a['rot'])
    for S in 'LR':
        for b in('upperArm','thigh'): fr[f'{b}_{S}']=(Ro.from_quat(a['rot'][f'{b}_{S}'])*Ro.from_quat(a['rot'][f'{b}Twist_{S}'])).as_quat()
    def track(t,v,n,path): sa.append(dict(input=g.add(t,mm=True),output=g.add(v),interpolation='LINEAR')); ch.append(dict(sampler=len(sa)-1,target=dict(node=n,path=path)))
    for n in HUM:
        q=fr[n]; q=q*np.sign(np.r_[1,np.cumprod(np.where((q[1:]*q[:-1]).sum(1)<0,-1,1))])[:,None]; t,v=thin(a['t'],q,4e-4,True); track(t,v,id2[n],'rotation')
    track(a['t'],a['loc']['hips'],id2['hips'],'translation'); cus={}
    for i,k in enumerate(('hemUpL','hemUpR')):
        h=np.clip(a['hem'][:,i],0,1)
        if h.max()>.02: g.j['nodes'].append(dict(name=k)); cus[k]=dict(node=len(g.j['nodes'])-1); g.j['scenes'][0]['nodes'].append(cus[k]['node']); track(a['t'],np.stack([h,0*h,0*h],1),cus[k]['node'],'translation')
    g.j['animations'].append(dict(name=a['id'],channels=ch,samplers=sa)); g.j['extensionsUsed']=['VRMC_vrm_animation']; g.j['extensions']=dict(VRMC_vrm_animation=dict(specVersion='1.0',**(dict(expressions=dict(custom=cus)) if cus else {}),humanoid=dict(humanBones={v:dict(node=id2[k]) for k,v in HUM.items()}))); tot+=g.write(EX+f"vrma/{a['id']}.vrma")
print('vrma',len(M['anims']),'files',round(tot/1e6,1),'MB')
