"""export, step 3: one plain description of the character (metres, Y up, facing +Z) from which GLB, FBX and VRM are written -> build/model.pkl. Run from model"""
import sys,json,pickle,re,struct,numpy as np
sys.path[:0]=['.','../export']
from body import BONES; from helpers import HALF,split,SLEEVE,cap; from export2 import hoodweights,skeleton; from glb2 import tangents
B='../export/build/'; P=pickle.load(open(B+'parts.pkl','rb')); M=P['M']; L=json.load(open(B+'layout.json')); names=L['names']; unit=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12); ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def new(n):
    """names that every program can mirror: the side stands at the end"""
    m=re.match(r'^(hair[A-Za-z]+\d*?|string)([LR])?_(\d+|end)$',n) or re.match(r'^(hair[A-Za-z]+\d+)([LR])?_(\d+|end)$',n)
    if m: return f"{m[1]}_{m[3]}"+(f"_{m[2]}" if m[2] else '')
    return n[:-1]+'_'+n[-1] if n[-1] in 'LR' else n
def quat(R):
    """(n,3,3) -> xyzw"""
    from scipy.spatial.transform import Rotation as Ro
    return Ro.from_matrix(R).as_quat()
def mats(q):
    from scipy.spatial.transform import Rotation as Ro
    return Ro.from_quat(q).as_matrix()
def frames(id):
    """one sampled clip, unpacked"""
    a=np.fromfile(B+f'anim/{id}.bin','<f4').reshape(-1,L['width']).astype(float); n=len(names); k=4*n; o=dict(q=a[:,:k].reshape(-1,n,4),hips=a[:,k:k+3],breast=a[:,k+3:k+15].reshape(-1,2,6)); k+=15; o['chain']={}
    for c,m in L['chains']: o['chain'][c]=a[:,k:k+12*m].reshape(-1,m,12); k+=12*m
    o['hem']=a[:,k:k+4]; return o
def chainmat(x):
    """viewer data of a chain (…,12) -> rotation, position"""
    return np.swapaxes(x[...,:9].reshape(x.shape[:-1]+(3,3)),-1,-2),x[...,9:]
# ---------------------------------------------------------------- skeleton
rest={n:np.array(v) for n,v in L['rest'].items()}; worn,bare=frames('_worn'),frames('_bare'); hairs=[c for c,_ in L['chains'] if c.startswith('hair')]; cnt=dict(L['chains'])
par={n:L['parents'][n] for n in names if n!='HanSeohyun_1'}; par['hips']='root'; par['root']=None; pos={n:rest[n] for n in par if n!='root'}; pos['root']=np.zeros(3); order=['root']+[b for b in BONES+HALF+SLEEVE]
Wrest={}
for c,m in L['chains']:
    hairy=c.startswith('hair'); R,p=chainmat(worn['chain'][c][0]); prev='head' if hairy else 'upperChest'
    for i in range(m):
        n=f'{c}_{i+1}'; pos[n]=p[i] if hairy else rest[n]; Wrest[n]=R[i] if hairy else np.eye(3); par[n]=prev; order.append(n); prev=n
    n=f'{c}_end'; pos[n]=p[-1]+R[-1]@(rest[n]-rest[f'{c}_{m}']) if hairy else rest[n]; par[n]=prev; order.append(n)
kids={}
for n in order: kids.setdefault(par[n],[]).append(n)
AIM=dict(hips='spine',spine='chest',chest='upperChest',upperChest='neck',neck='head',shoulder='upperArm',upperArm='lowerArm',lowerArm='hand',hand='middle1',thigh='calf',calf='foot',foot='toes')
def aim(n):
    """the way a bone points and how long it is drawn"""
    b,s=(n[:-1],n[-1]) if n[-1] in 'LR' and not n.startswith(('hair','string')) else (n,'')
    if n=='root': return np.array([0,0,.12])
    if n=='head': return np.array([0,.20,0])
    if b=='toes': return np.array([0,0,.055])
    if b=='breast': return np.array([0,0,.09])
    if b in AIM: t=AIM[b]; return pos[t+s if t+s in pos else t]-pos[n]
    if b.startswith(('thumb','index','middle','ring','pinky')):
        k=int(b[-1]); 
        if k<3: return pos[f'{b[:-1]}{k+1}{s}']-pos[n]
        d=pos[n]-pos[f'{b[:-1]}2{s}']; return d*.85
    same=dict(upperArmTwist='upperArm',lowerArmTwist='lowerArm',thighTwist='thigh',calfTwist='calf',shoulderHalf='upperArm',elbowHalf='lowerArm',hipHalf='thigh',kneeHalf='calf',sleeveHalf='upperArm',sleeve='upperArm',sleeveElbow='lowerArm',sleeveLower='lowerArm',sleeveCuff='hand')
    if b in same: d=aim(same[b]+s); return d*(.35 if 'Half' in b or b in('sleeveElbow',) else .5 if 'Twist' in b else .6)
    c=re.sub(r'_(\d+|end)$','',n)
    if n.endswith('_end'): d=pos[n]-pos[par[n]]; return unit(d)*.012
    k=kids[n][0]; return pos[k]-pos[n]
def orient(d):
    """own axes of a bone: Y runs along it, Z looks forward (up for bones that point forward)"""
    y=unit(d); r=np.array([0,0,1.]) if abs(y[2])<.8 else np.array([0,1.,0]); z=unit(r-(r@y)*y); return np.stack([np.cross(y,z),y,z],1)
O={}; tail={}
for n in order: d=aim(n); O[n]=np.eye(3) if n=='root' else orient(d); tail[n]=pos[n]+d
for S in 'LR':   # helpers share the axes of their joint
    for h,b in dict(shoulderHalf='upperArm',elbowHalf='lowerArm',hipHalf='thigh',kneeHalf='calf',upperArmTwist='upperArm',lowerArmTwist='lowerArm',thighTwist='thigh',calfTwist='calf',sleeveHalf='upperArm',sleeve='upperArm',sleeveElbow='lowerArm',sleeveLower='lowerArm',sleeveCuff='hand').items(): O[h+S]=O[b+S]
O['root']=np.eye(3)
bones=[dict(name=new(n),old=n,parent=new(par[n]) if par[n] else None,pos=pos[n],O=O[n],tail=tail[n],end=n.endswith('_end'),helper='Half' in n or 'Twist' in n or n.startswith('sleeve')) for n in order]; at={n:i for i,n in enumerate(order)}; assert len({b['name'] for b in bones})==len(bones)
print('bones',len(bones),[b['name'] for b in bones if b['old'].startswith(('hairSide1L','string'))][:4])
# ---------------------------------------------------------------- shapes
def viewer_attr(mesh,key):
    """a per point value that only the viewer file holds"""
    raw=open('../out/seohyun_v2.glb','rb').read(); n=struct.unpack('<I',raw[12:16])[0]; j=json.loads(raw[20:20+n]); b=raw[28+n:]; a=j['accessors'][next(m for m in j['meshes'] if m['name']==mesh)['primitives'][0]['attributes'][key]]; v=j['bufferViews'][a['bufferView']]; return np.frombuffer(b,'u1',a['count']*4,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,4)/255.
def weights(W,js,k=8):
    """at most k bones per point -> (index into the bone list, share)"""
    W=np.asarray(cap(W,k),float); i=np.argsort(-W,1,kind='stable')[:,:k]; w=np.take_along_axis(W,i,1); w=np.where(w<2e-3,0,w); w/=w.sum(1,keepdims=True); J=np.array([at[j] for j in js])[i]; J=np.where(w>0,J,0)
    if J.shape[1]<k: J=np.pad(J,((0,0),(0,k-J.shape[1]))); w=np.pad(w,((0,0),(0,k-w.shape[1])))
    return J,w
head=lambda n:(np.tile([at['head'],0,0,0,0,0,0,0],(n,1)),np.tile([1.,0,0,0,0,0,0,0],(n,1)))
def push(V,N,z):   # the skin gives way by 5 mm under cloth
    return -N*.005*z[:,None]
def tuck(V,N):
    """belly, waistbands and shoulders step back under the hoodie (the viewer does the same while it is worn)"""
    x,y,z=V.T; k=ss(.840,.885,y)*(1-ss(1.000,1.070,y))*(abs(x)<=.22); D=np.zeros_like(V); D[:,0]-=x*.20*k; D[:,2]-=(z+.012)*.20*k
    d=abs(x)-np.maximum(y-1.20,0)*.90; return D-N*(.012*ss(.008,.036,d)*ss(1.150,1.225,y)*(1-ss(1.33,1.37,y))*ss(-.03,.01,z)*(abs(x)<=.20))[:,None]
def picture(m): return np.c_[m['uv'][:,0],1-m['uv'][:,1]]   # v runs down, as glTF wants it
def tang(V,N,uv,T): t=tangents(V,N,uv,T); t[:,3]*=-1; return t   # green points up in the pictures
parts=[]
def part(obj,mat,V,N,uv,T,JW,morph=None,**k): parts.append(dict(obj=obj,mat=mat,V=V,N=unit(N),uv=uv,T=np.asarray(T),J=JW[0],W=JW[1],morph=morph or {},tan=tang(V,unit(N),uv,T),**k))
m=M['body']; V,N=m['V']*.01,unit(m['N']); H=viewer_attr('body','_HIDE'); pz,pw=push(V,N,H[:,2]),push(V,N,H[:,3]); tk=tuck(V,N); JW=weights(split(m['W']),BONES+HALF); uv=picture(m); T=m['T']; c=V[T].mean(1); base=V+pz+pw+tk; mo=dict(HoodieOff=-(pz+tk),ShortsOff=-pw)
neck=(abs(c[:,0])<np.where(c[:,1]>1.235,.18,.13))&(c[:,2]>0)&(c[:,1]>1.03)&(c[:,1]<1.36); h=(H[T][:,:,0].min(1)>.5)&~neck; s=(H[T][:,:,1].min(1)>.5)&~h
tan=tang(base,N,uv,T)
for obj,q in(('Body',~h&~s),('Body_UnderHoodie',h),('Body_UnderShorts',s)):
    u,i=np.unique(T[q],return_inverse=True); parts.append(dict(obj=obj,mat='Skin_Body',V=base[u],N=N[u],uv=uv[u],T=i.reshape(-1,3),J=JW[0][u],W=JW[1][u],tan=tan[u],morph={k:v[u] for k,v in mo.items()}))
print('body split',[(p['obj'],len(p['V']),len(p['T'])) for p in parts])
_b=M['body']['V']*.01; _y=np.arange(.70,1.40,.02); _z=np.array([(lambda q:(q.min()+q.max())/2 if len(q) else 0.)(_b[(abs(_b[:,1]-h_)<.012)&(abs(_b[:,0])<.10),2]) for h_ in _y])
def sink(V,k,lift=0,drop=0):
    """cotton underwear waits under the skin while something is worn over it; the shapes HoodieOff / ShortsOff bring it out"""
    D=np.zeros_like(V); D[:,0]=-k*V[:,0]; D[:,2]=-k*(V[:,2]-np.interp(V[:,1],_y,_z)); D[:,1]=lift*(1-ss(.76,.84,V[:,1]))-drop*ss(1.24,1.30,V[:,1]); return D
for k,obj in(('shorts','Shorts'),('panty','Panty'),('bra','Bra')):
    m=M[k]; V,N=m['V']*.01,unit(m['N']); D=tuck(V,N) if k!='bra' else sink(V,.22,0,.016); mo_=dict(HoodieOff=-D); X=V+D
    if k=='panty': D2=sink(V,.16,.014); mo_['ShortsOff']=-D2; X=X+D2
    part(obj,'Shorts' if k=='shorts' else 'Underwear',X,N,picture(m),m['T'],weights(split(m['W']),BONES+HALF),mo_)
m=M['hoodie']; J,par_,pos_,cords=skeleton(M); HW,_=hoodweights(M,cords); sb=[f'string{S}_{i+1}' for S in 'LR' for i in range(7)]; V,N=m['V']*.01,unit(m['N']); x,y,z=V.T; hh=np.clip((y-.880)/.230,0,1); up=(1-hh*hh*(3-2*hh)); f=4*hh*(1-hh); w=[]
for sg in(1,-1): d=(x-.0888*sg)*sg; w.append(1-ss(.04,np.where(d>=0,.15,.24),abs(d)))
w=np.stack(w,1)*ss(-.080,.050,z)[:,None]; both=w*(w.max(1)/np.maximum(w.sum(1),1e-9))[:,None]; UNIT=.125   # where both sides pull, the larger one counts
part('Hoodie','Hoodie',V,N,picture(m),m['T'],weights(HW,BONES+HALF+SLEEVE+sb),{k:(np.stack([0*x,up,0*x],1)+np.stack([N[:,0],0*x,N[:,2]],1)*(.22*f)[:,None])*(both[:,i]*UNIT)[:,None] for i,k in enumerate(('HemUp_L','HemUp_R'))})
# hair: bound where it hangs over the hoodie, one shape for the bare shoulders
m=M['hair']; hb=[f'{c}_{i+1}' for c in hairs for i in range(cnt[c])]; W=np.asarray(m['W'],float); W=W/W.sum(1,keepdims=True); V,N=m['V']*.01,unit(m['N'])
def hang(st):
    A=np.zeros((1+len(hb),3,4)); A[0,:,:3]=np.eye(3); k=1
    for c in hairs:
        R,p=chainmat(st['chain'][c][0])
        for i in range(cnt[c]): A[k,:,:3]=R[i]; A[k,:,3]=p[i]-R[i]@rest[f'{c}_{i+1}']; k+=1
    Q=np.einsum('nb,bij->nij',W,A); return np.einsum('nij,nj->ni',Q[...,:3],V)+Q[...,3],unit(np.einsum('nij,nj->ni',Q[...,:3],N))
Vw,Nw=hang(worn); Vb,_=hang(bare); h=P['hair']; sr=h['src']; print('hair: worn against bound',np.linalg.norm(Vw-V,axis=1).max().round(3),'bare against worn',np.linalg.norm(Vb-Vw,axis=1).max().round(3)); JW=weights(W,['head']+hb,4); JW=(np.pad(JW[0],((0,0),(0,4))),np.pad(JW[1],((0,0),(0,4)))); part('Hair','Hair',Vw[sr],Nw[sr],h['uv'],h['T'],(JW[0][sr],JW[1][sr]),dict(HoodieOff=(Vb-Vw)[sr]))
# face: skin, drawn lines, eyes and mouth are one object with common shapes
RE={'e_':'Eye_','m_':'Mouth_','b_':'Brow_'}
def shape(k):
    if k.startswith('look_'): return {'look_L':'Look_L','look_R':'Look_R','look_U':'Look_Up','look_D':'Look_Down','look_S':'Iris_Small'}[k]
    a,b=RE[k[:2]],k[2:]; b=b[0].upper()+b[1:]; return a+b
ALL=[]
for k in('face','lines','eyes','mouth'): ALL+=[q for q in M[k]['morph'] if q not in ALL]
PRE=dict(Expr_Smile=dict(m_smile=1,b_up=.22),Expr_Happy=dict(m_laugh=.95,e_happy=1,b_up=.5),Expr_Grin=dict(m_grin=1,e_squint=.55,b_angry=.25),Expr_Angry=dict(m_frown=.9,e_angry=1,b_angry=1),Expr_Sad=dict(m_frown=.6,e_sad=1,b_sad=1),Expr_Surprise=dict(m_oh=.85,look_S=.8,e_wide=1,b_up=1),Expr_Shy=dict(m_wavy=1,e_sad=.5,b_sad=.75),Expr_Pout=dict(m_pout=1,e_jito=.75,b_angry=.45),Expr_Cat=dict(m_cat=1,b_up=.35,e_wide=.15),Expr_Wink=dict(m_smile=1,e_happy_L=1,b_up_R=.4,e_wide_R=.12),Expr_Bored=dict(e_jito=.9,b_flat=.8),Eye_Blink=dict(e_blink=1))
def morphs(m):
    n=len(m['V']); R={k:np.asarray(v,float)*.01 for k,v in m['morph'].items()}; Z=np.zeros((n,3)); o={}
    for k,mix in PRE.items():
        s=np.zeros((n,3))
        for a,w in mix.items():
            for q in([a] if a in ALL else [a+'_L',a+'_R']): assert q in ALL,q; s=s+R.get(q,Z)*w
        o[k]=s
    for k in ALL: o[shape(k)]=R.get(k,Z)
    return o
m=M['face']; V,N=m['V']*.01,unit(m['N']); part('Face','Skin_Face',V,N,picture(m),m['T'],weights(split(m['W']),BONES+HALF,4),morphs(m))
pad=lambda p:(np.pad(p[0],((0,0),(0,8-p[0].shape[1]))),np.pad(p[1],((0,0),(0,8-p[1].shape[1]))))
parts[-1]['J'],parts[-1]['W']=pad((parts[-1]['J'],parts[-1]['W']))
m=M['lines']; V,N=m['V']*.01,unit(m['N']); part('Face','Face_Lines',V+N*np.where(m['part']>2.5,0,.00045)[:,None],N,P['small']['lines'],m['T'],head(len(V)),morphs(m))
m=M['eyes']; V,N=m['V']*.01,unit(m['N']); part('Face','Face_Parts',V-N*np.where(m['part']<.5,.0007,0)[:,None],N,P['small']['eyes'],m['T'],head(len(V)),morphs(m))
m=M['mouth']; V,N=m['V']*.01,unit(m['N']); part('Face','Face_Parts',V,N,P['small']['mouth'],m['T'],head(len(V)),morphs(m))
for p in parts: assert np.isfinite(p['V']).all() and np.isfinite(p['tan']).all() and abs(p['W'].sum(1)-1).max()<1e-6 and p['uv'].min()>-1e-3 and p['uv'].max()<1+1e-3,(p['obj'],p['uv'].min(),p['uv'].max())
print({(p['obj'],p['mat']):(len(p['V']),len(p['T']),len(p['morph'])) for p in parts},'triangles',sum(len(p['T']) for p in parts))
# ---------------------------------------------------------------- motions
info={m['id']:m for m in json.load(open('../../viewer/assets/rig.json'))['motions']}; anims=[]; main=[n for n in order if n in names]; err=0; gap={}
def slerp_to(q,d,w):
    """q followed by the share w of the turn d"""
    from scipy.spatial.transform import Rotation as Ro
    return (Ro.from_quat(q)*Ro.from_rotvec(Ro.from_quat(d).as_rotvec()[None]*w[:,None])).as_quat()
for id,inf in info.items():
    j=json.load(open(B+f'anim/{id}.json')); a=frames(id); F=len(a['q']); D=j['D']; t=np.arange(F)/30.
    if j['still']: a={k:(np.repeat(v,31,0) if not isinstance(v,dict) else {c:np.repeat(x,31,0) for c,x in v.items()}) for k,v in a.items()}; F=31; t=np.arange(31)/30.; D=1.
    Rl={n:mats(a['q'][:,names.index(n)]) for n in main}; Rw={'root':np.tile(np.eye(3),(F,1,1))}; Pw={'root':np.zeros((F,3))}; loc={'hips':a['hips'],'breastL':a['breast'][:,0,:3],'breastR':a['breast'][:,1,:3]}
    for n in main: p=par[n]; Rw[n]=Rw[p]@Rl[n]; Pw[n]=Pw[p]+np.einsum('nij,nj->ni',Rw[p],loc.get(n,np.tile(pos[n]-pos[p],(F,1))))
    for c,m in L['chains']:
        R,p=chainmat(a['chain'][c]); prev=par[f'{c}_1']
        Q=[Rw[prev]]+[R[:,i]@Wrest[f'{c}_{i+1}'].T for i in range(m)]; X=[Pw[prev]]+[p[:,i] for i in range(m)]; ln=[np.einsum('nji,nj->ni',Q[i],X[i+1]-X[i]) for i in range(m)]; far=max(np.linalg.norm(ln[i]-(pos[f'{c}_{i+1}']-pos[prev if i==0 else f'{c}_{i}']),axis=1).max() for i in range(m))
        for i in range(m):
            n=f'{c}_{i+1}'; Rw[n]=Q[i+1]; Rl[n]=np.swapaxes(Rw[prev],1,2)@Rw[n]; d0=pos[n]-pos[prev]
            if far>.0015 and np.linalg.norm(ln[i]-d0,axis=1).max()>.0004: loc[n]=ln[i]; Pw[n]=X[i+1]
            else: Pw[n]=Pw[prev]+Rw[prev]@d0
            prev=n
        err=max(err,np.linalg.norm(Pw[prev]-p[:,-1],axis=1).max())
    rot={}
    for n in order:
        if n not in Rl: continue
        q=quat(O[par[n]].T@Rl[n]@O[n]); s=np.sign(np.r_[1,np.cumprod(np.where((q[1:]*q[:-1]).sum(1)<0,-1,1))]); q=q*s[:,None]
        if inf['loop'] and not j['still']:
            d=quat((mats(q[-1:]).swapaxes(1,2)@mats(q[:1])))[0]; g=2*np.degrees(np.arccos(min(1,abs(d[3])))); gap[id]=max(gap.get(id,0),g)
            if g>.02: k=int(min(F-1,max(8,.45*(F-1)))); w=np.zeros(F); w[-k-1:]=ss(0,1,np.linspace(0,1,k+1)); q=slerp_to(q,d,w); q*=np.sign(np.r_[1,np.cumprod(np.where((q[1:]*q[:-1]).sum(1)<0,-1,1))])[:,None]
        rot[new(n)]=q
    lo={}; sc={}
    for n in loc:
        v=loc[n]@O[par[n]]
        if inf['loop']: v=v+(v[0]-v[-1])*ss(.55,1,np.linspace(0,1,F))[:,None]
        lo[new(n)]=v
    for i,n in enumerate(('breastL','breastR')): v=np.abs(a['breast'][:,i,3:]@np.abs(O[n])); v=v+(v[0]-v[-1])*ss(.55,1,np.linspace(0,1,F))[:,None] if inf['loop'] else v; sc[new(n)]=v
    anims.append(dict(id=id,label=inf['label'],group=inf['group'],loop=bool(inf['loop']),D=(F-1)/30.,t=t,rot=rot,loc=lo,scale=sc,hem=a['hem'][:,:2]/UNIT))
print('clips',len(anims),'frames',sum(len(a['t']) for a in anims),'largest distance of a hair or cord joint from the viewer',round(float(err)*1000,2),'mm; loop gaps in degrees',{k:round(float(v),1) for k,v in gap.items()}); print('hem',{a['id']:a['hem'].max(0).round(2).tolist() for a in anims if a['hem'].max()>.05})
pickle.dump(dict(bones=bones,parts=parts,anims=anims,unit=UNIT),open(B+'model.pkl','wb'))
