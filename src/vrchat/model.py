"""VRChat, step 1: the finished character (T-pose data of ../export/vrm.py vrchat) with fewer triangles, plain bone names, fewer hair joints, eye bones, mouth shapes for speech and MMD names
-> build/vrc.pkl. Run from ../model:  python ../export/vrm.py vrchat && python ../vrchat/model.py"""
import sys,pickle,re,numpy as np
sys.path[:0]=['.','../export']
import meshoptimizer as mo, scipy.sparse as sp, scipy.sparse.csgraph as cg
from scipy.spatial import cKDTree
D=pickle.load(open('../export/build/tpose_vrc.pkl','rb')); R,P,PAR=D['R'],D['P'],D['parent']; unit=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
import ctypes as C_; _f=mo.simplifier.lib.meshopt_simplifyWithAttributes; _p=C_.POINTER; _f.restype=C_.c_size_t; _f.argtypes=[_p(C_.c_uint),_p(C_.c_uint),C_.c_size_t,_p(C_.c_float),C_.c_size_t,C_.c_size_t,_p(C_.c_float),C_.c_size_t,_p(C_.c_float),C_.c_size_t,_p(C_.c_ubyte),C_.c_size_t,C_.c_float,C_.c_uint,_p(C_.c_float)]      # the wrapper leaves the types out
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
# ------------------------------------------------ bones: names as usual for avatars, so that clothes tools find them
NAME=dict(root='Root',hips='Hips',spine='Spine',chest='Chest',upperChest='UpperChest',neck='Neck',head='Head')
for S in 'LR':
    for a,b in dict(shoulder='Shoulder',upperArm='UpperArm',lowerArm='LowerArm',hand='Hand',thigh='UpperLeg',calf='LowerLeg',foot='Foot',toes='Toe',shoulderHalf='ShoulderHelper',elbowHalf='ElbowHelper',lowerArmTwist='LowerArmTwist',hipHalf='HipHelper',kneeHalf='KneeHelper',breast='Breast').items(): NAME[f'{a}_{S}']=f'{b}_{S}'
    NAME[f'breast_{S}_end']=f'Breast_end_{S}'
    for f,g in(('thumb','Thumb'),('index','Index'),('middle','Middle'),('ring','Ring'),('pinky','Little')):
        for i,k in enumerate(('Proximal','Intermediate','Distal')): NAME[f'{f}{i+1}_{S}']=f'{g}{k}_{S}'
HUM=dict(Hips='Hips',Spine='Spine',Chest='Chest',UpperChest='UpperChest',Neck='Neck',Head='Head',Eye_L='LeftEye',Eye_R='RightEye')
for S,s in(('L','Left'),('R','Right')):
    for b in('Shoulder','UpperArm','LowerArm','Hand','UpperLeg','LowerLeg','Foot'): HUM[f'{b}_{S}']=s+b
    HUM[f'Toe_{S}']=s+'Toes'
    for g in('Thumb','Index','Middle','Ring','Little'):
        for k in('Proximal','Intermediate','Distal'): HUM[f'{g}{k}_{S}']=f'{s} {g} {k}'
bones=[]; at={}
def bone(n,parent,p,O,**k): at[n]=len(bones); bones.append(dict(name=n,parent=parent,pos=np.asarray(p,float),O=np.asarray(O,float),**k))
def along(y,z=(0,0,1)):
    """axes with Y along the bone and Z as far to the front as possible"""
    y=unit(np.asarray(y,float)); z=np.asarray(z,float); z=unit(z-(z@y)*y); return np.stack([np.cross(y,z),y,z],1)
AX={}      # arm bones share their axes, so that the constraints need no offsets
for S in 'LR':
    a,b,c=P[f'upperArm_{S}'],P[f'lowerArm_{S}'],P[f'hand_{S}']; AX[f'shoulder_{S}']=along(a-P[f'shoulder_{S}']); AX[f'upperArm_{S}']=AX[f'shoulderHalf_{S}']=along(b-a); AX[f'lowerArm_{S}']=AX[f'elbowHalf_{S}']=AX[f'lowerArmTwist_{S}']=AX[f'hand_{S}']=along(c-b)
    AX[f'thigh_{S}']=AX[f'hipHalf_{S}']=R[f'thigh_{S}']; AX[f'calf_{S}']=AX[f'kneeHalf_{S}']=R[f'calf_{S}']
for n in D['names']:
    if n.startswith(('hair','string')): continue
    p=PAR[n]; 
    if n=='root': continue
    bone(NAME[n],NAME[p] if p!='root' else None,P[n],AX.get(n,R[n]))
EYE=np.array([.0049,1.4533,0.]); LOOK=dict(side=4.,up=2.4,down=2.6)
for S,s in(('L',1),('R',-1)): bone(f'Eye_{S}','Head',EYE*[s,1,1],R['head'])
# hair and cords: fewer joints; what hung on a joint that goes is shared by its neighbours
KEEP=dict(hairBack=6,hairSide=6,hairCheek=3,hairBang=3,hairFly=3,string=5); fam=lambda c:next(k for k in KEEP if c.startswith(k)); GROUP=dict(hairBack='Hair_Back',hairSide='Hair_Side',hairCheek='Hair_Cheek',hairBang='Hair_Bang',hairFly='Hair_Fly',string='String'); share={}; chains={}
for k,g in GROUP.items(): top=[js[0] for c,js in D['chains'].items() if fam(c)==k]; p='Head' if k!='string' else 'UpperChest'; bone(g,p,P['head'] if k!='string' else np.mean([P[t] for t in top],0),np.eye(3))
for c,js in D['chains'].items():
    k=fam(c); q=np.array([P[j] for j in js]); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; n=KEEP[k]; t=[0]+[int(np.argmin(abs(s-s[-1]*i/(n-1)))) for i in range(1,n-1)]+[len(js)-1]; assert len(set(t))==n,(c,t)
    m=re.match(r'(hair)?([A-Z]?[a-z]+)(\d*)_?([LR]?)$',c); base=GROUP[k]+(m[3] and f'_{m[3]}'); sd=m[4]; nm=[f'{base}_{i+1}' if i<n-1 else f'{base}_end' for i in range(n)]; nm=[x+(f'_{sd}' if sd else '') for x in nm]; chains[nm[0]]=nm
    for i,j in enumerate(t): d=q[t[i+1]]-q[j] if i<n-1 else q[j]-q[t[i-1]]; bone(nm[i],GROUP[k] if i==0 else nm[i-1],q[j],along(d,R[js[j]][:,2]),chain=k)
    mid=(s[1:]+s[:-1])/2; new=np.array([(s[t[i]]+s[t[i+1]])/2 for i in range(n-1)])
    for i in range(len(js)-1):
        if i==0: share[js[i]]=[(nm[0],1.)]; continue
        x=np.interp(mid[i],new,np.arange(n-1)); a=int(np.floor(x)); w=x-a; share[js[i]]=[(nm[a],1-w)]+([(nm[a+1],w)] if w>1e-6 else [])
    share[js[-1]]=[(nm[-2],1.)]
for n in D['names']:
    if n not in share: share[n]=[(NAME[n] if n!='root' else 'Hips',1.)]
print('bones',len(bones),'moved by physics',sum(1 for b in bones if b.get('chain') or b['name'].startswith(('Breast','Hair_','String'))),'with the starting bones of the groups')
MIX=np.zeros((len(D['names']),len(bones)))
for i,n in enumerate(D['names']):
    for b,w in share[n]: MIX[i,at[b]]+=w
def dense(p): W=np.zeros((len(p['V']),len(D['names']))); np.add.at(W,(np.repeat(np.arange(len(W)),p['J'].shape[1]),p['J'].ravel()),p['W'].ravel()); return W@MIX
def four(W): J=np.argsort(-W,1,kind='stable')[:,:4]; w=np.take_along_axis(W,J,1); w=np.where(w<4e-3,0,w); w/=w.sum(1,keepdims=True); return np.where(w>0,J,0),w
# ------------------------------------------------ parts
def join(ps):
    """several pieces of one skin become one mesh again: points that are the same are kept once"""
    V=np.concatenate([p['V'] for p in ps]); uv=np.concatenate([p['uv'] for p in ps]); N=np.concatenate([p['N'] for p in ps]); W=np.concatenate([p['D'] for p in ps]); o=np.cumsum([0]+[len(p['V']) for p in ps]); T=np.concatenate([p['T']+a for p,a in zip(ps,o)]); piece=np.repeat(np.arange(len(ps)),np.diff(o)); mk={k:np.concatenate([p['morph'][k] for p in ps]) for k in ps[0]['morph']}
    _,i,inv=np.unique(np.c_[np.round(V*1e5),np.round(uv*1e5)].astype(np.int64),axis=0,return_index=True,return_inverse=True); inv=inv.ravel(); T=inv[T]; T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]; return dict(ps[0],V=V[i],uv=uv[i],N=N[i],D=W[i],T=T,morph={k:v[i] for k,v in mk.items()},piece=piece[i],tri=None)
def less(p,target,wn=.35,wuv=.0,ww=.25,lock=None,err=.02,extra=None):
    """fewer triangles: only edges are collapsed, no point is moved, so shapes, pictures and weights stay exact on what is left"""
    V=p['V'].astype(np.float32); W=p['D']; top=np.argsort(-W.sum(0))[:14]; A=[p['N']*wn,W[:,top]*ww]; 
    if wuv: A.append(p['uv']*wuv)
    if extra is not None: A.append(extra)
    A=np.concatenate(A,1); A=A[:,:32].astype(np.float32,order='C').copy(); T=p['T'].astype(np.uint32).ravel().copy(); o=np.zeros_like(T); e=np.zeros(1,np.float32)
    n=mo.simplify_with_attributes(o,T,V.copy(order='C'),A,np.ones(A.shape[1],np.float32),target_index_count=target*3,target_error=err,options=0,result_error=e,vertex_lock=None if lock is None else lock.astype(np.uint8))
    T=o[:n].reshape(-1,3).astype(int); u,i=np.unique(T,return_inverse=True); i=i.reshape(-1,3); q={k:(v[u] if isinstance(v,np.ndarray) and len(v)==len(p['V']) and k!='T' else v) for k,v in p.items()}; q['T']=i; q['morph']={k:v[u] for k,v in p['morph'].items()}
    d=cKDTree(q['V'][q['T']].mean(1)); print(f"  {p['obj']:9s} {len(p['T'])} -> {len(q['T'])} triangles, {len(p['V'])} -> {len(q['V'])} points, error {float(e[0]):.4f}"); return q
def graphdist(T,n,V,src):
    E=np.r_[T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]; w=np.linalg.norm(V[E[:,0]]-V[E[:,1]],axis=1)+1e-9; _,g=np.unique(np.round(V*1e5).astype(np.int64),axis=0,return_inverse=True); g=g.ravel(); m=g.max()+1; A=sp.coo_matrix((w,(g[E[:,0]],g[E[:,1]])),(m,m)).tocsr(); return cg.dijkstra(A,directed=False,indices=np.unique(g[src]),min_only=True)[g]
ps={}
for p in D['parts']: q=dict(p,D=dense(p)); [q.pop(k,None) for k in('J','W','tan')]; ps.setdefault(p['obj'],[]).append(q)
out=[]
# body: the free figure is the base, two shapes pull the skin in under the clothes
b=join(ps['Body']+ps['Body_UnderHoodie']+ps['Body_UnderShorts']); m=b['morph']; b['V']=b['V']+m['HoodieOff']+m['ShortsOff']; hid=[b['piece']==1,b['piece']==2]; edge=lambda h:np.unique(b['T'][(h[b['T']].any(1))&(~h[b['T']].all(1))])
sh={}
for k,h,dep in(('Shrink_Hoodie',hid[0],.009),('Shrink_Shorts',hid[1],.007)): d=graphdist(b['T'],len(b['V']),b['V'],np.where(~h)[0]); sh[k]=-m['HoodieOff' if 'Hoodie' in k else 'ShortsOff']-b['N']*(dep*ss(0,.05,d)*h)[:,None]
b['morph']=sh; b['obj']='Body_base'; out.append(less(b,15600,wn=.30,extra=np.concatenate(list(sh.values()),1)*20))
for k,t,o in(('Shorts',2900,1),('Panty',1800,0),('Bra',4300,0)):
    p=ps[k][0]; m=p['morph']; p['V']=p['V']+sum(m.values()); p['morph']={'Shrink_Hoodie':-m['HoodieOff']} if o else {}; out.append(less(join([p]),t,wn=.45))
h=join(ps['Hoodie']); h['mat']='Hoodie'; out.append(less(h,11600,wn=.55,extra=np.concatenate(list(h['morph'].values()),1)*10))
h=join(ps['Hair']); h['morph']={'HoodieOff':h['morph']['HoodieOff']}; out.append(less(h,16500,wn=.10,err=.05,extra=h['morph']['HoodieOff']*4))
# ------------------------------------------------ face: the mesh is called Body, as worlds with MMD dances look for that name
face=[dict(q) for q in ps['Face']]
VIS=dict(sil={},PP=dict(U=.18),FF=dict(I=.18,E=.10),TH=dict(E=.22,A=.10),DD=dict(E=.30,A=.10),kk=dict(E=.22,A=.22),CH=dict(U=.34,I=.32),SS=dict(I=.52),nn=dict(I=.22,A=.08),RR=dict(E=.18,O=.28),aa=dict(A=.92),E=dict(E=.85),ih=dict(I=.80),oh=dict(O=.88),ou=dict(U=.90))
MMD={'まばたき':dict(Eye_Blink=1),'笑い':dict(Eye_Happy_L=1,Eye_Happy_R=1),'ウィンク':dict(Eye_Happy_L=1),'ウィンク右':dict(Eye_Happy_R=1),'ウィンク２':dict(Eye_Blink_L=1),'ｳｨﾝｸ２右':dict(Eye_Blink_R=1),'はぅ':dict(Eye_Happy_L=1,Eye_Happy_R=1),'なごみ':dict(Eye_Squint_L=1,Eye_Squint_R=1),'じと目':dict(Eye_Jito_L=1,Eye_Jito_R=1),'びっくり':dict(Eye_Wide_L=1,Eye_Wide_R=1),'瞳小':dict(Iris_Small=1),
 'あ':dict(Mouth_A=1),'い':dict(Mouth_I=1),'う':dict(Mouth_U=1),'え':dict(Mouth_E=1),'お':dict(Mouth_O=1),'ん':dict(Mouth_U=.15),'ワ':dict(Mouth_Laugh=1),'ω':dict(Mouth_Cat=1),'▲':dict(Mouth_Oh=1),'∧':dict(Mouth_Frown=1),'にやり':dict(Mouth_Grin=1),'にっこり':dict(Mouth_Smile=1),
 '真面目':dict(Brow_Flat_L=1,Brow_Flat_R=1),'困る':dict(Brow_Sad_L=1,Brow_Sad_R=1),'にこり':dict(Brow_Up_L=.6,Brow_Up_R=.6),'怒り':dict(Brow_Angry_L=1,Brow_Angry_R=1),'上':dict(Brow_Up_L=1,Brow_Up_R=1),'下':dict(Brow_Down_L=1,Brow_Down_R=1)}
for q in face:
    m=q['morph']; o={f'vrc.v_{k.lower()}':sum((m['Mouth_'+a]*w for a,w in mix.items()),np.zeros_like(q['V'])) for k,mix in VIS.items()}; o.update({k:v for k,v in m.items()}); o.update({k:sum(m[a]*w for a,w in mix.items()) for k,mix in MMD.items()}); q['morph']=o; q['obj']='Body'
    if q['mat']=='Face_Parts' and np.linalg.norm(m['Look_L'],axis=1).max()>1e-5:      # irises hang on the eye bones, the white steps back a little so that nothing dips into it
        k=np.linalg.norm(m['Look_L'],axis=1)>1e-5; q['V']=q['V'].copy(); q['V'][~k,2]-=.0005
        for S,s in(('L',1),('R',-1)): i=k&(q['V'][:,0]*s>0); q['D'][i]=0; q['D'][i,at[f'Eye_{S}']]=1.
    out.append(q)
tot=0; parts=[]
for p in out: J,W=four(p['D']); parts.append(dict(obj=p['obj'],mat=p['mat'],V=p['V'],N=unit(p['N']),uv=p['uv'],T=p['T'],J=J,W=W,morph=p['morph'],col=p.get('col'))); tot+=len(p['T'])
con=[(NAME[f'{h}_{S}'],NAME[f'{s}_{S}'],w,a) for S in 'LR' for h,s,w,a in(('shoulderHalf','upperArm',.5,'xyz'),('elbowHalf','lowerArm',.5,'xyz'),('lowerArmTwist','hand',.55,'y'),('hipHalf','thigh',.5,'xyz'),('kneeHalf','calf',.5,'xyz'))]
col=[]
for c in D['col']: n=c['node']; b=bones[at[NAME[n]]]; f=lambda x:None if x is None else b['O'].T@(np.asarray(x)-b['pos']); col.append(dict(grp=c['grp'],bone=b['name'],a=f(c['a']),b=f(c['b']),r=float(c['r'])))
print('triangles',tot,{k:sum(len(p['T']) for p in parts if p['obj']==k) for k in dict.fromkeys(p['obj'] for p in parts)},'face shapes',len(parts[-1]['morph']))
pickle.dump(dict(bones=bones,parts=parts,hum=HUM,con=con,col=col,chains=chains,eye=D['eye'],look=LOOK,toon=D['toon'],share=share,name=NAME,tex='../../export/textures/',mats=dict(Skin_Face='face',Skin_Body='body',Hoodie='hoodie',Shorts='inner',Underwear='inner',Hair='hair',Face_Parts='faceparts',Face_Lines='faceparts')),open('../vrchat/build/vrc.pkl','wb'))
