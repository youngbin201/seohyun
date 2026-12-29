"""Carries publicly released motion clips over to the character's own skeleton.
world-space rotation deltas + frame alignment of the limbs, twist split over helper bones, leg IK on real sole contacts, hand push-out against the dressed body"""
import sys,pickle,json,numpy as np
from body import BONES
D=pickle.load(open('../data/skin.pkl','rb')); J0={k:np.asarray(v,float) for k,v in D['joints'].items() if v is not None}; PAR=D['parent']
for S,sg in (('L',1),('R',-1)): J0['breast'+S]=J0['breast'+S]
unit=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
def frame(d,h):
    x=unit(np.asarray(d,float)); h=np.broadcast_to(h,x.shape); z=unit(h-(h*x).sum(-1,keepdims=True)*x); return np.stack([x,np.cross(z,x),z],-1)
def between(a,b):
    """shortest rotation taking a to b (…,3)"""
    a,b=np.broadcast_arrays(unit(a),unit(b)); v=np.cross(a,b); c=(a*b).sum(-1); K=np.zeros(v.shape[:-1]+(3,3)); K[...,0,1]=-v[...,2]; K[...,0,2]=v[...,1]; K[...,1,0]=v[...,2]; K[...,1,2]=-v[...,0]; K[...,2,0]=-v[...,1]; K[...,2,1]=v[...,0]; return np.eye(3)+K+K@K/np.maximum(1+c,1e-6)[...,None,None]
def axrot(ax,t):
    ax=unit(np.asarray(ax,float)); t=np.asarray(t,float); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+np.sin(t)[...,None,None]*K+(1-np.cos(t))[...,None,None]*(K@K)
def quat(R):
    m=R; t=np.stack([1+m[...,0,0]-m[...,1,1]-m[...,2,2],1-m[...,0,0]+m[...,1,1]-m[...,2,2],1-m[...,0,0]-m[...,1,1]+m[...,2,2],1+m[...,0,0]+m[...,1,1]+m[...,2,2]],-1); k=t.argmax(-1); q=np.zeros(R.shape[:-2]+(4,))
    c=[np.stack([t[...,0],m[...,0,1]+m[...,1,0],m[...,0,2]+m[...,2,0],m[...,2,1]-m[...,1,2]],-1),np.stack([m[...,0,1]+m[...,1,0],t[...,1],m[...,1,2]+m[...,2,1],m[...,0,2]-m[...,2,0]],-1),np.stack([m[...,0,2]+m[...,2,0],m[...,1,2]+m[...,2,1],t[...,2],m[...,1,0]-m[...,0,1]],-1),np.stack([m[...,2,1]-m[...,1,2],m[...,0,2]-m[...,2,0],m[...,1,0]-m[...,0,1],t[...,3]],-1)]
    for i in range(4): q[k==i]=c[i][k==i]
    return unit(q)
def rotq(q):
    x,y,z,w=np.moveaxis(unit(q),-1,0); return np.stack([np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],-1),np.stack([2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],-1),np.stack([2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1)],-2)
def twist(R,ax):
    """signed angle of the part of R that turns about ax, unwrapped over time"""
    q=quat(R); a=2*np.arctan2(q[...,:3]@unit(ax),q[...,3]); return np.unwrap((a+np.pi)%(2*np.pi)-np.pi)
def sstep(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def gsm(x,s,loop=False):
    """gaussian smoothing along time"""
    if s<=0: return x
    from scipy.ndimage import gaussian_filter1d; 
    if loop: y=gaussian_filter1d(x[:-1],s,axis=0,mode='wrap'); return np.concatenate([y,y[:1]])
    return gaussian_filter1d(x,s,axis=0,mode='nearest')
def rotabout(u,a):
    """rotation by angles a (n) about unit axes u (n,3)"""
    x,y,z=u.T; o=0*x; K=np.stack([np.stack([o,-z,y],-1),np.stack([z,o,-x],-1),np.stack([-y,x,o],-1)],-2); return np.eye(3)+np.sin(a)[:,None,None]*K+(1-np.cos(a))[:,None,None]*(K@K)
# ---- the elbow is a hinge with a carrying angle: the forearm bends towards the front of the upper arm (p) and always stands a little to the outside (o)
def restarm(S):
    """directions of the rest pose: upper arm, front of the elbow, its outer side, forearm; carrying angle and bend"""
    sg=1 if S=='L' else -1; u=unit(J0['lowerArm'+S]-J0['upperArm'+S]); f=unit(J0['hand'+S]-J0['lowerArm'+S]); p=np.array([0,0,1.]); p=unit(p-(p@u)*u); o=sg*np.cross(p,u); return u,p,o,f,np.arcsin(np.clip(f@o,-1,1)),np.arctan2(f@p,f@u)
def bendof(U,F,S):
    """bend of the hinge and the turn from the plane of the arm to the front of the elbow"""
    v0=restarm(S)[4]; th=np.arccos(np.clip((U*F).sum(-1),-1,1)); v=v0*(1-.6*sstep(.7,2.2,th)); v=np.minimum(v,.98*th); ph=np.arccos(np.clip(np.cos(th)/np.cos(v),-1,1)); return th,ph,np.arctan2(np.sin(v),np.maximum(np.sin(ph)*np.cos(v),1e-6))
def front_of(U,F,H,S,sig=0.,loop=False):
    """direction the elbow opens to: from the plane of the arm while it is bent, from the roll of the source (hinge axis H) while it is straight"""
    sg=1 if S=='L' else -1; th,ph,al=bendof(U,F,S); fp=F-(F*U).sum(-1,keepdims=True)*U; n=np.linalg.norm(fp,axis=-1,keepdims=True); fp=fp/np.maximum(n,1e-9); q=sg*np.cross(fp,U); p1=np.cos(al)[:,None]*fp-np.sin(al)[:,None]*q
    r=np.cross(H,U); r=unit(r-(r*U).sum(-1,keepdims=True)*U); w=sstep(np.radians(12),np.radians(34),th); an=np.arctan2((np.cross(r,p1)*U).sum(1),(r*p1).sum(1)); z=w*np.exp(1j*an)+(1-w)*.35
    if sig: z=gsm(z.real,sig,loop)+1j*gsm(z.imag,sig,loop)
    return np.einsum('nij,nj->ni',rotabout(U,np.angle(z)),r)
def elbowat(Sh,W,p,S):
    """elbow of an arm from Sh to W whose crease looks towards p"""
    l1=np.linalg.norm(J0['lowerArm'+S]-J0['upperArm'+S]); l2=np.linalg.norm(J0['hand'+S]-J0['lowerArm'+S]); d=W-Sh; L=np.linalg.norm(d,axis=1); Lc=np.clip(L,abs(l1-l2)+.5,(l1+l2)*.9995); a=d/L[:,None]; W=Sh+a*Lc[:,None]; x=(l1*l1-l2*l2+Lc*Lc)/(2*Lc); h=np.sqrt(np.maximum(l1*l1-x*x,0)); pr=lambda v:unit(v-(v*a).sum(1,keepdims=True)*a); e=pr(-p); E=Sh+a*x[:,None]+e*h[:,None]; U=unit(E-Sh); F=unit(W-E)
    sg=1 if S=='L' else -1; th,ph,al=bendof(U,F,S); fp=unit(F-(F*U).sum(-1,keepdims=True)*U); q=sg*np.cross(fp,U); p1=np.cos(al)[:,None]*fp-np.sin(al)[:,None]*q; g0,g1=pr(p1),pr(p); t=np.arctan2((np.cross(g0,g1)*a).sum(1),(g0*g1).sum(1)); e=np.einsum('nij,nj->ni',rotabout(a,t),e); return Sh+a*x[:,None]+e*h[:,None],W
BETA=(-6.,30.)      # hanging arm: the point of the elbow looks back, at most this far to the inside / to the outside (degrees)
def natural(p,Sh,E,W,C,S,k=1.):
    """a hanging arm carries its elbow at the back, not at the side: eases the direction into the range of a relaxed shoulder"""
    sg=1 if S=='L' else -1; a=unit(W-Sh); pr=lambda v:unit(v-(v*a).sum(1,keepdims=True)*a); bk=pr(-C[:,:,2]); ou=np.cross(bk,a); ou*=np.sign((ou*C[:,:,0]*sg).sum(1,keepdims=True)+1e-9); b=pr(-p); be=np.degrees(np.arctan2((b*ou).sum(1),(b*bk).sum(1))); th=np.degrees(np.arccos(np.clip((unit(E-Sh)*unit(W-E)).sum(1),-1,1)))
    hang=sstep(.62,.90,-(a*C[:,:,1]).sum(1))*(1-sstep(60,95,th))*k; lo,hi=BETA; t=np.where(be>hi,hi+12*np.tanh((be-hi)/60),np.where(be<lo,lo-8*np.tanh((lo-be)/60),be)); d=np.radians(t-be)*hang; c=np.sign((np.cross(bk,ou)*a).sum(1)); return np.einsum('nij,nj->ni',rotabout(a,d*c),p),be,hang
def armrot(U,F,p,S):
    """rotations of upper arm and forearm for given directions and the front of the elbow"""
    sg=1 if S=='L' else -1; u0,p0,o0,f0,v0,ph0=restarm(S); p=unit(p-(p*U).sum(-1,keepdims=True)*U); o=sg*np.cross(p,U); Ru=np.stack([U,p,o],-1)@np.stack([u0,p0,o0],-1).T; ph=np.arctan2((F*p).sum(1),(F*U).sum(1)); h=np.cross(u0,p0); Rl=Ru@np.stack([axrot(h,x) for x in ph-ph0]); return Ru,between(np.einsum('nij,j->ni',Rl,f0),F)@Rl
def names(kind):
    F=dict(thumb='thumb',index='index',middle='middle',ring='ring',pinky='pinky'); m={}
    if kind=='m2m':
        m.update(hips='pelvis',spine='spine_01',chest='spine_02',upperChest='spine_03',neck='neck_01',head='head')
        for S,s in (('L','_l'),('R','_r')):
            m.update({'shoulder'+S:'clavicle'+s,'upperArm'+S:'upperarm'+s,'lowerArm'+S:'lowerarm'+s,'hand'+S:'hand'+s,'thigh'+S:'thigh'+s,'calf'+S:'calf'+s,'foot'+S:'foot'+s,'toes'+S:'ball'+s})
            for f in F:
                for k in (1,2,3): m[f'{f}{k}{S}']=f'{f}_0{k}{s}'
                m[f'{f}4{S}']=f'{f}_04_leaf{s}'
    return m
class Source:
    def __init__(s,name,kind='m2m',clip=None):
        a=np.load(f'../data/motions/{name}.npz'); n=[str(x) for x in a['names']]; c=clip or str(a['clips'][0]); W=a['a_'+c].astype(float); rest=a['rest'].astype(float).copy()
        if 'bind' in a and kind=='m2m':
            for i,b in zip(a['bind_nodes'],a['bind']): rest[int(i)]=b
        m=names('m2m') if kind=='m2m' else {}
        if kind=='vrma':
            H={k:int(v) for k,v in a['human']}; al=lambda b:b
            m=dict(hips='hips',spine='spine',chest='chest',upperChest='upperChest',neck='neck',head='head')
            for S,s_ in (('L','left'),('R','right')): m.update({'shoulder'+S:s_+'Shoulder','upperArm'+S:s_+'UpperArm','lowerArm'+S:s_+'LowerArm','hand'+S:s_+'Hand','thigh'+S:s_+'UpperLeg','calf'+S:s_+'LowerLeg','foot'+S:s_+'Foot','toes'+S:s_+'Toes'})
            I={k:H[v] for k,v in m.items() if v in H}
        else: I={k:n.index(v) for k,v in m.items() if v in n}
        s.I=I; s.n=W.shape[1]; no=lambda R:R/np.linalg.norm(R,axis=-2,keepdims=True)
        s.P={k:W[i][:,:3,3]*100 for k,i in I.items()}; s.R0={k:no(rest[i][:3,:3]) for k,i in I.items()}; s.P0={k:rest[i][:3,3]*100 for k,i in I.items()}; s.dR={k:no(W[i][:,:3,:3])@s.R0[k].T for k,i in I.items()}
    def turned(s,Y):
        o=object.__new__(Source); o.__dict__.update(s.__dict__); o.P={k:v@Y.T for k,v in s.P.items()}; o.dR={k:Y@v for k,v in s.dR.items()}; return o
    def calmed(s,k):
        """scale the turning of the upper body (yaw) by k, arms follow the chest"""
        o=object.__new__(Source); o.__dict__.update(s.__dict__); o.P=dict(s.P); o.dR=dict(s.dR); par={'spine':'hips','chest':'spine','upperChest':'chest','neck':'upperChest','head':'neck'}; new={'hips':s.dR['hips']}
        for b,p in par.items():
            q=np.swapaxes(s.dR[p],1,2)@s.dR[b]; t=twist(q,np.array([0,1.,0])); new[b]=new[p]@q@axrot([0,1,0],(k-1)*t) if b!='head' else s.dR[b]
        C=new['upperChest']@np.swapaxes(s.dR['upperChest'],1,2)
        for b in o.dR:
            if b in new: o.dR[b]=new[b]
            elif not any(q in b for q in ('thigh','calf','foot','toes')): o.dR[b]=C@s.dR[b]
        return o
    def upright(s,k,follow=0.):
        """takes the slouch of the recorded person out: the mean forward lean of pelvis, trunk, neck and head goes back towards the standing line of the figure (k: 0 as recorded .. 1 her own line), the movement on top stays.
        Collar bones go with the chest; arms keep hanging the way they do, or go along with the chest where they are folded in front of it (follow 1)"""
        o=object.__new__(Source); o.__dict__.update(s.__dict__); o.dR=dict(s.dR); kk=k if isinstance(k,dict) else dict.fromkeys(('hips','spine','chest','upperChest','neck','head'),k); x=s.dR['hips'][:,:,0].mean(0)*[1,0,1]; x=x/np.linalg.norm(x); f=np.cross(x,[0,1.,0]); C=np.eye(3)
        for b,q in kk.items():
            if b not in s.dR: continue
            u=s.dR[b][:,:,1]; m=np.arctan2(u@f,u[:,1]).mean(); A=axrot(x,np.array([-q*m]))[0]; o.dR[b]=A@s.dR[b]; C=(A,axrot(x,np.array([-q*m*follow]))[0]) if b=='upperChest' else C
        for S in 'LR':
            for b in s.dR:
                if b=='shoulder'+S: o.dR[b]=C[0]@s.dR[b]
                elif follow and b[-1]==S and b.startswith(('upperArm','lowerArm','hand')+F_+('thumb',)): o.dR[b]=C[1]@s.dR[b]
        return o
F_=('index','middle','ring','pinky')
def sole():
    """contact points of the bare foot in the rest pose, relative to the ankle"""
    V=pickle.load(open('../data/meshes.pkl','rb'))['body']['V']; f=V[(V[:,1]<2.2)&(V[:,0]>0)]; h=f[f[:,2]<f[:,2].min()+2.2]; b=J0['toesL']; t=f[f[:,2]>f[:,2].max()-1.5]; g=f[:,1].min()
    return dict(heel=np.array([h[:,0].mean(),g,h[:,2].min()+1.6]),ball=np.array([b[0],g,b[2]]),tip=np.array([t[:,0].mean(),g,t[:,2].max()-1.]))
SOLE=sole()
def fk(R,hips):
    P={'hips':hips}
    for b in BONES[1:]:
        p=PAR[b]; P[b]=P[p]+np.einsum('nij,j->ni',R[p],J0[b]-J0[p])
    return P
def refk(R,P,roots):
    """refresh positions below the given bones"""
    done=set(roots)
    for b in BONES:
        if PAR[b] in done: P[b]=P[PAR[b]]+np.einsum('nij,j->ni',R[PAR[b]],J0[b]-J0[PAR[b]]); done.add(b)
def twobone(R,P,a,b,c,T,extra=(),kdir=None):
    """move joint c to T by turning a and b, keeping the bending plane; returns nothing, edits R/P"""
    A=P[a]; l1=np.linalg.norm(J0[b]-J0[a]); l2=np.linalg.norm(J0[c]-J0[b]); d=T-A; L=np.linalg.norm(d,axis=1); Lc=np.clip(L,abs(l1-l2)+.5,(l1+l2)*.9985); u=d/L[:,None]
    k=P[b]-A if kdir is None else kdir; k=k-(k*u).sum(1,keepdims=True)*u; kn=np.linalg.norm(k,axis=1,keepdims=True); k=k/np.maximum(kn,1e-6); x=(l1*l1-l2*l2+Lc*Lc)/(2*Lc); h=np.sqrt(np.maximum(l1*l1-x*x,0)); B=A+u*x[:,None]+k*h[:,None]; C=A+u*Lc[:,None]
    q=between(P[b]-A,B-A); q2=between(np.einsum('nij,nj->ni',q,P[c]-P[b]),C-B)@q
    for r in [a]+[e for e in extra if e.startswith(a[:-1])]: R[r]=q@R[r]
    R[b]=q2@R[b]; 
    for r in [e for e in extra if e.startswith(b[:-1])]: R[r]=q2@R[r]
    P[b]=B; P[c]=C
def retarget(src,narrow=.26,arm_in=0.,yaw=0.,toe=.5,loop=True,lift=0.,knee=.88,straight=.6,calm=None,fix=True,wear='dressed',level=0.,pair=True,valgus=1.,rest=0.,up=0.,lap=False,follow=0.):
    s=src; n=s.n; R={}; dR=dict(s.dR); I3=np.broadcast_to(np.eye(3),(n,3,3)).copy(); info={}
    if yaw: Y=axrot([0,1,0],np.radians(yaw)); s=s.turned(Y); dR=dict(s.dR)
    if calm: s=s.calmed(calm); dR=dict(s.dR)
    was=retarget(s,narrow,0.,0.,toe,loop,lift,knee,straight,None,False,wear,level,pair,valgus,rest)[1] if lap else None   # where the hands lie before she sits up
    touch={}
    if lap:   # hands that rest on the thighs in the recording: how far along and on which side of the thigh
        for S in 'LR': c=s.P['hand'+S]+(s.P['middle1'+S]-s.P['hand'+S])*.9; a=s.P['thigh'+S]; ab=s.P['calf'+S]-a; t=((c-a)*ab).sum(1)/(ab*ab).sum(1); o=c-a-t[:,None]*ab; touch[S]=(t[:,None]+.18,o,(1-sstep(10,16,np.linalg.norm(o,axis=1)))[:,None])
    if up: s=s.upright(up,follow); dR=dict(s.dR)
    for b in ('hips','spine','chest','upperChest','neck','head'): R[b]=dR[b] if b in dR else R[PAR[b]]
    if level:   # keep the face readable: take part of the downward pitch out of neck and head
        for b,q in (('neck',.4),('head',1.)):
            f=R[b][:,:,2]; p=np.arcsin(np.clip(-f[:,1],-1,1)); t=np.where(p>0,p,0)*level*q; ax=unit(np.cross(f,[0,1.,0])); x,y,z=ax.T; o=0*x; K=np.stack([np.stack([o,-z,y],-1),np.stack([z,o,-x],-1),np.stack([-y,x,o],-1)],-2); R[b]=(np.eye(3)+np.sin(t)[:,None,None]*K+(1-np.cos(t))[:,None,None]*(K@K))@R[b]
    for S,sg in (('L',1),('R',-1)):
        sh,ua,la,ha='shoulder'+S,'upperArm'+S,'lowerArm'+S,'hand'+S; R[sh]=dR[sh].copy()
        us=unit(s.P0[la]-s.P0[ua]); fs=unit(s.P0[ha]-s.P0[la]); ut=unit(J0[la]-J0[ua]); ft=unit(J0[ha]-J0[la]); Z=np.array([0,0,1.]); hs=np.array([-.013,-.955*sg,-.297*sg]) if 'middle1L' in s.P0 else np.cross(us,Z); ht=np.cross(ut,Z)
        U=np.einsum('nij,j->ni',dR[ua],us); Fd=np.einsum('nij,j->ni',dR[la],fs); H=np.einsum('nij,j->ni',dR[ua],unit(hs)); c=np.cross(U,Fd); sn=np.linalg.norm(c,axis=1); w=sstep(.25,.6,sn)[:,None]; dev=np.degrees(np.arccos(np.clip((unit(c)*H).sum(1),-1,1))); info['hinge'+S]=(dev[sn>.4].mean() if (sn>.4).any() else 0,dev[sn>.4].max() if (sn>.4).any() else 0)
        up=np.einsum('nji,nj->ni',R['upperChest'],U); el=np.degrees(np.arcsin(np.clip(up[:,1],-1,1))); cu=np.einsum('nji,njk,k->ni',R['upperChest'],R[sh],unit(J0[ua]-J0[sh])); now=np.degrees(np.arcsin(np.clip(cu[:,1],-1,1)))-np.degrees(np.arcsin(unit(J0[ua]-J0[sh])[1])); want=30*sstep(-25,75,el); add=np.clip(want-now,0,30); R[sh]=R['upperChest']@axrot([0,0,1],np.radians(add)*sg)@np.swapaxes(R['upperChest'],1,2)@R[sh]
        R[ua],R[la]=armrot(U,Fd,front_of(U,Fd,H,S,2.2,loop),S)     # the forearm only hinges; its roll goes to the helper bone and the hand
        if 'middle1'+S in s.P0:
            ds=s.P0['middle1'+S]-s.P0[ha]; ks=s.P0['index1'+S]-s.P0['pinky1'+S]; dt=J0['middle1'+S]-J0[ha]; kt=J0['index1'+S]-J0['pinky1'+S]; Ah=frame(ds,ks)@frame(dt,kt).T
        else: ds=fs; Ah=frame(fs,np.array([0,0,1.]))@frame(J0['middle1'+S]-J0[ha],J0['index1'+S]-J0['pinky1'+S]).T
        R[ha]=dR[ha]@Ah
        if 'middle1'+S in s.P0:
            nos=np.cross(ds,ks); nt=np.cross(dt,kt)
            for f in F_:
                for k in (1,2,3):
                    b=f'{f}{k}{S}'; a=s.P0[f'{f}{k+1}{S}']-s.P0[b]; q=D['tails'][b] if k==3 else J0[f'{f}{k+1}{S}']; R[b]=dR[b]@(frame(a,nos)@frame(q-J0[b],nt).T)
            for k in (1,2,3): b=f'thumb{k}{S}'; R[b]=R[ha]@(Ah.T@(np.swapaxes(dR[ha],1,2)@dR[b])@Ah)
        else:
            for f in F_+('thumb',):
                for k in (1,2,3): R[f'{f}{k}{S}']=R[ha]@I3
        X=np.array([1.,0,0]); th,ca,fo,to='thigh'+S,'calf'+S,'foot'+S,'toes'+S
        for b,c in ((th,ca),(ca,fo)): R[b]=dR[b]@(frame(s.P0[c]-s.P0[b],X)@frame(J0[c]-J0[b],X).T)
        R[fo]=dR[fo].copy(); R[to]=dR[to].copy() if to in dR else R[fo].copy(); R['breast'+S]=R['upperChest']
        for h in ('upperArmTwist','lowerArmTwist','thighTwist','calfTwist'): R[h+S]=R[h[:-5]+S]
    # legs: scale the motion of the hips and of the sole contacts to her own leg length
    Ls=np.linalg.norm(s.P0['calfL']-s.P0['thighL'])+np.linalg.norm(s.P0['footL']-s.P0['calfL']); Lt=np.linalg.norm(J0['calfL']-J0['thighL'])+np.linalg.norm(J0['footL']-J0['calfL']); k=Lt/Ls
    hip0=.5*(s.P0['thighL']+s.P0['thighR']); hipt=.5*(J0['thighL']+J0['thighR']); mid=.5*(s.P['thighL']+s.P['thighR']); off=np.einsum('nij,j->ni',R['hips'],J0['hips']-hipt); M=mid*k; M[:,1]=(mid[:,1]-s.P0['footL'][1])*k+J0['footL'][1]; 
    lat=np.einsum('nij,j->ni',R['hips'],np.array([1.,0,0])); lat[:,1]=0; lat=unit(lat); goal={}; ext=[]; lows=[]
    for S in 'LR':
        fo,to='foot'+S,'toes'+S; a0=s.P0[fo]; tz=s.P0[to] if to in s.P0 else a0+[0,-a0[1],15.]
        for v in ([a0[0],0,a0[2]-5.],[tz[0],0,tz[2]]): lows.append((np.einsum('nij,j->ni',dR[fo],np.array(v)-a0)+s.P[fo])[:,1])
    floor=np.percentile(np.min(lows,0),4)
    for S,sg in (('L',1),('R',-1)):
        fo,to='foot'+S,'toes'+S; a0=s.P0[fo]; tz=s.P0[to] if to in s.P0 else a0+[0,-a0[1],15.]; hs_=np.array([a0[0],0,a0[2]-5.]); bs=np.array([tz[0],0,tz[2]]); pt={q:np.einsum('nij,j->ni',dR[fo],v-a0)+s.P[fo] for q,v in (('heel',hs_),('ball',bs))}
        if toe<1:   # turn the feet a little less outwards than the (wide, masculine) source
            f=np.einsum('nij,j->ni',dR[fo],np.array([0,0,1.])); hf=np.cross(lat,np.array([0,1.,0])); y=np.arctan2((f*lat).sum(1),(f*hf).sum(1)); y=np.clip(y,-1.2,1.2)*(1-sstep(.8,1.5,abs(y)))*sstep(.3,.75,np.hypot((f*lat).sum(1),(f*hf).sum(1)))*(1-toe); y=gsm(y,1.,loop); Yr=axrot([0,1,0],-y); R[fo]=Yr@R[fo]; R[to]=Yr@R[to]
        sm={q:np.array([SOLE[q][0]*sg,SOLE[q][1],SOLE[q][2]])-J0[fo] for q in SOLE}; w=sstep(-2.2,2.2,pt['heel'][:,1]-pt['ball'][:,1])[:,None]; piv=pt['heel']*(1-w)+pt['ball']*w; vt=np.einsum('nij,j->ni',R[fo],sm['heel'])*(1-w)+np.einsum('nij,j->ni',R[fo],sm['ball'])*w
        # lateral placement relative to the pelvis
        fwd=np.cross(lat,np.array([0,1.,0])); rel=piv-mid; l=(rel*lat).sum(1); z0=(hs_[2]*(1-w)+bs[2]*w)[:,0]-hip0[2]; z1=(SOLE['heel'][2]*(1-w)+SOLE['ball'][2]*w)[:,0]-hipt[2]; g=(M+fwd*(z1+((rel*fwd).sum(1)-z0)*k)[:,None]+lat*(sg*(J0['footL'][0]+.4)+(l-sg*s.P0['footL'][0])*narrow*k)[:,None]); g[:,1]=0; low=np.minimum(pt['heel'][:,1],pt['ball'][:,1])-floor; low=np.where(low<.35,np.maximum(low,0),low)
        A=g-vt; hh=np.minimum((np.einsum('nij,j->ni',R[fo],sm['heel']))[:,1],(np.einsum('nij,j->ni',R[fo],sm['ball']))[:,1]); A[:,1]=low*k-hh; goal[S]=A; ds_=np.linalg.norm(s.P[fo]-s.P['thigh'+S],axis=1)/Ls; ext.append((ds_,A,S))
    # hip height: keep the knee bend of the source for the leg that carries the weight
    y=M[:,1].copy(); q=[np.einsum('nij,j->ni',R['hips'],J0['thigh'+S]-hipt) for S in 'LR']; lo=y-12; hi=y+12; mx=np.maximum(ext[0][0],ext[1][0]); mx=np.where(mx>.8,1-(1-mx)*(1-straight*sstep(.8,.93,mx)),mx); mx=np.where(mx>.985,.985+.012*(1-np.exp(-(mx-.985)/.012)),mx)
    for _ in range(30):
        m=(lo+hi)/2; e=[]
        for (d_,A,S),o in zip(ext,q): p=M+o; p[:,1]+=m-M[:,1]; e.append(np.linalg.norm(A-p,axis=1)/Lt)
        e=np.maximum(*e); big=e>mx; hi=np.where(big,m,hi); lo=np.where(big,lo,m)
    M[:,1]=gsm((lo+hi)/2,1.0,loop)+lift; P=fk(R,M+off)
    for S in 'LR': kd=pole(R,P,S,lat,knee,valgus,goal[S]); twobone(R,P,'thigh'+S,'calf'+S,'foot'+S,goal[S],('thighTwist'+S,'calfTwist'+S),kd); kneecap(R,P,S)
    refk(R,P,['footL','footR']); info['k']=k; legtwist(R,P)
    for S,sg in (('L',1),('R',-1)):   # toes never dip below the floor
        to='toes'+S; v=np.einsum('nij,j->ni',R[to],SOLE['tip']*[sg,1,1]-J0[to]); l=np.linalg.norm(v,axis=1); y=P[to][:,1]+v[:,1]; f=unit(v); need=np.arcsin(np.clip((np.maximum(0,.02-y)+v[:,1])/l,-1,1))-np.arcsin(np.clip(v[:,1]/l,-1,1)); ax=unit(np.cross(f,[0,1.,0])); R[to]=rotabout(ax,np.where(y<0,need,0))@R[to]
    if fix: at={S:(was['hand'+S]-was['hips']+P['hips'])*(1-w)+w*(P['thigh'+S]+t*(P['calf'+S]-P['thigh'+S])+o-np.einsum('nij,j->ni',R['hand'+S],(J0['middle1'+S]-J0['hand'+S])*.9)) for S,(t,o,w) in touch.items()}; lies=bool(touch) and min(w.min() for _,_,w in touch.values())>.5; info['arms']=armfix(R,P,loop,wear,arm_in,s,pair and not lies,rest,at,lies)
    return R,P,info
VALG=lambda S:(lambda a,b,c:(lambda u:float(((b-a)-((b-a)@u)*u)[0]*(-1 if S=='L' else 1)))((c-a)/np.linalg.norm(c-a)))(J0['thigh'+S],J0['calf'+S],J0['foot'+S])   # how far the knee sits inside the line hip - ankle (cm)
def pole(R,P,S,lat,knee,valgus,T):
    """direction the knee points in: the front of the thigh (the bend itself once it is clear), turned from outwards to forwards
    and kept a little inside the line from hip to ankle as it is at rest. Turns the thigh accordingly and returns the direction."""
    a,b,c='thigh'+S,'calf'+S,'foot'+S; sg=1 if S=='L' else -1; A=P[a]; d=T-A; L=np.linalg.norm(d,axis=1); u=d/L[:,None]; pr=lambda v:v-(v*u).sum(1,keepdims=True)*u
    l1=np.linalg.norm(J0[b]-J0[a]); l2=np.linalg.norm(J0[c]-J0[b]); Lc=np.clip(L,abs(l1-l2)+.5,(l1+l2)*.9985); x=(l1*l1-l2*l2+Lc*Lc)/(2*Lc); hh=np.sqrt(np.maximum(l1*l1-x*x,1e-6))
    u0=unit(P[c]-A); k=P[b]-A; k=k-(k*u0).sum(1,keepdims=True)*u0; kn=np.linalg.norm(k,axis=1); f=unit(pr(R[a][:,:,2])); k1=unit(pr(k)); w=(sstep(3,9,kn)*sstep(0,.4,(k1*f).sum(1)))[:,None]; r0=unit(f*(1-w)+k1*w)
    # a leg that is nearly straight points its knee between the front of the pelvis and the toes; a bent one keeps the bend of the clip
    hf=np.cross(lat,np.array([0,1.,0])); ff=R[c][:,:,2]*[1,0,1]; ff=ff*(sstep(.3,.75,np.linalg.norm(ff,axis=1))*sstep(0,.5,(unit(ff)*hf).sum(1)))[:,None]; g=unit(pr(ff*.55+hf*.45)); q=unit(g*(1-w)+k1*w)
    o=(q*lat).sum(1)*sg; q=unit(pr(q-lat*(sg*np.maximum(o,0)*knee)[:,None])); vg=(VALG(S)+.35)*valgus*(1-sstep(13,27,hh)); o=(q*lat).sum(1)*sg; t=np.clip(-vg/hh,-.6,0); q=unit(pr(q+lat*(sg*np.minimum(t-o,0))[:,None])) if valgus else q
    ang=np.arctan2((np.cross(r0,q)*u).sum(1),(r0*q).sum(1)); Q=rotabout(u,ang)
    for r in (a,b,'thighTwist'+S,'calfTwist'+S): R[r]=Q@R[r]
    P[b]=A+np.einsum('nij,nj->ni',Q,P[b]-A); P[c]=A+np.einsum('nij,nj->ni',Q,P[c]-A); return q
def legtwist(R,P):
    for S in 'LR':
        for a in ('thigh','calf'): P[a+'Twist'+S]=P[a+S]+np.einsum('nij,j->ni',R[a+S],J0[a+'Twist'+S]-J0[a+S])
def kneecap(R,P,S,share=.2):
    """a nearly straight knee looks where the foot points: roll thigh and shin part of the way"""
    a,b,c='thigh'+S,'calf'+S,'foot'+S; ax=unit(P[c]-P[b]); at=unit(P[b]-P[a]); pr=lambda v:unit(v-(v*ax).sum(1,keepdims=True)*ax); f,g=pr(R[b][:,:,2]),pr(R[c][:,:,2]); d=np.arctan2((np.cross(f,g)*ax).sum(1),(f*g).sum(1)); bend=np.degrees(np.arccos(np.clip((ax*at).sum(1),-1,1))); d=np.clip(d,-.9,.9)*share*(1-sstep(18,45,bend))
    for r,x in ((a,at),('thighTwist'+S,at),(b,ax),('calfTwist'+S,ax)): R[r]=rotabout(x,d)@R[r]
def armpose(R,S,Sh,E,W,H,loop=False,p=None):
    """rotations of upper arm and forearm from joint positions; H = previous elbow axis, or p = front of the elbow"""
    ua,la="upperArm"+S,"lowerArm"+S; U=unit(E-Sh); Fd=unit(W-E); p=front_of(U,Fd,H,S,2.2,loop) if p is None else p; R[ua],R[la]=armrot(U,Fd,p,S); R['upperArmTwist'+S]=R[ua].copy(); R['lowerArmTwist'+S]=R[la].copy()
_SOL={}
def loose(U,F,C,k=.62):
    """a hanging arm is nearly straight: takes part of a small bend out"""
    th=np.degrees(np.arccos(np.clip((U*F).sum(1),-1,1))); h=sstep(.72,.92,-(U*C[:,:,1]).sum(1))*(1-sstep(58,92,th))*k; return unit(F+(U-F)*h[:,None])
def drop(Sh,E,W,C,k):
    """a resting arm hangs under its shoulder: the whole arm swings back until the hand is beside the thigh, not in front of it"""
    d=unit(W-Sh); f=np.arctan2((d*C[:,:,2]).sum(1),-(d*C[:,:,1]).sum(1)); U=unit(E-Sh); th=np.degrees(np.arccos(np.clip((U*unit(W-E)).sum(1),-1,1))); h=sstep(.72,.92,-(U*C[:,:,1]).sum(1))*(1-sstep(58,92,th))*k; a=np.maximum(f-np.radians(3.),0)*h; Q=rotabout(C[:,:,0],a); g=lambda X:Sh+np.einsum('nij,nj->ni',Q,X-Sh); return g(E),g(W)
def tuck(st,R,P,place,probe,loop,top=24):
    """without the hoodie the arms hang closer to the body: angle (radians, per frame) by which each arm may swing in at the shoulder about the depth axis of the chest"""
    from solid import Solid
    if 'bare' not in _SOL: _SOL['bare']=Solid(J0,'bare')
    from scipy.ndimage import minimum_filter1d as mf; out={}
    for S,sg in (('L',1),('R',-1)):
        q=st[S]; E,W,p,be,hang=place(q,1.6,True); ax=R['upperChest'][:,:,2]; n=len(W); best=np.zeros(n); ok=np.ones(n,bool)
        for t in np.arange(1.,top+.1,1.):
            Q=rotabout(ax,np.full(n,-sg*np.radians(t))); f=lambda X:q['Sh']+np.einsum('nij,nj->ni',Q,X-q['Sh']); e=probe(dict(q,off=np.einsum('nij,nkj->nki',Q,q['off'])),f(E),f(W),S,_SOL['bare'],np.r_[2.9,2.9,2.8,2.6,2.4,2.3])[0].max(1); ok&=e<.12; best=np.where(ok,t,best)
        w=sstep(.15,.75,hang)*(1-sstep(35,70,np.degrees(bendof(unit(E-q['Sh']),unit(W-E),S)[0]))); b=np.minimum(best,18.)*w; b=mf(b,5,mode='wrap' if loop else 'nearest') if n>5 else b; out[S]=np.radians(np.maximum(gsm(b,3.,loop),0) if n>5 else b)
    return out
def armfix(R,P,loop,wear,arm_in,src=None,pair=True,rest=0.,at=None,lies=False):
    """moves elbows and wrists out of the body, the thighs and the head, and keeps the two hands in the relation they have in the source"""
    from solid import Solid
    if wear not in _SOL: _SOL[wear]=Solid(J0,wear)
    B=_SOL[wear]; n=len(P['hips']); jn=np.arange(n); st={}; l1=np.linalg.norm(J0['lowerArmL']-J0['upperArmL']); l2=np.linalg.norm(J0['handL']-J0['lowerArmL']); k=1.
    tu=np.array([.6,.8,1.]); ru=np.array([1.2,2.4,2.9])*k; tf=np.array([.3,.6,.9]); rf=np.array([3.0,2.7,2.5])*k; HC=np.array([0,149.,-1.5]); HR=np.array([11.5,12.,13.])
    def reach(q):   # the hand goes to its given point with her own arm; the elbow stays on the side it is on
        if q['T'] is None: return
        v=q['T']-q['Sh']; d=np.linalg.norm(v,axis=1); u=v/d[:,None]; d=np.clip(d,8.,.995*(l1+l2)); h=(l1*l1-l2*l2+d*d)/(2*d); e=q['E0']+q['De']-q['Sh']; e=unit(e-u*(e*u).sum(1)[:,None]); q['De'][:]=q['Sh']+u*h[:,None]+e*np.sqrt(np.maximum(l1*l1-h*h,0))[:,None]-q['E0']; q['Dw'][:]=q['Sh']+u*d[:,None]-q['W0']
    for S,sg in (('L',1),('R',-1)):
        ua,la,ha='upperArm'+S,'lowerArm'+S,'hand'+S; Sh=P[ua].copy(); E0=P[la].copy(); W0=P[ha].copy(); H=np.einsum('nij,j->ni',R[ua],np.cross(unit(J0[la]-J0[ua]),[0,0,1.])); hp=np.array([J0[f'{f}{q}{S}']-J0[ha] for f,q in (('index',1),('middle',1),('pinky',1),('thumb',2),('thumb',3))]); off=np.einsum('nij,kj->nki',R[ha],hp); tips=np.stack([P[f'{f}3{S}']+np.einsum('nij,j->ni',R[f'{f}3{S}'],D['tails'][f'{f}3{S}']-J0[f'{f}3{S}'])-W0 for f in F_],1); mid=np.stack([P[f'{f}2{S}']-W0 for f in F_],1); off=np.concatenate([off,tips,mid],1); De=np.zeros((n,3)); Dw=np.zeros((n,3))
        if arm_in:   # tuck hanging arms in a little; the push-out below keeps them off the body
            d=unit(E0-Sh); down=sstep(.6,.95,-d[:,1]); ax=np.einsum('nij,j->ni',R['upperChest'],np.array([0,0,1.])); a=-sg*np.radians(arm_in)*down; K=lambda v:v*np.cos(a)[:,None]+np.cross(ax,v)*np.sin(a)[:,None]+ax*((ax*v).sum(1)*(1-np.cos(a)))[:,None]; De=K(E0-Sh)-(E0-Sh); Dw=K(W0-Sh)-(W0-Sh)
        if at: De=(at[S]-W0)*.45
        palm=np.einsum('nij,j->ni',R[ha],(J0['middle1'+S]-J0[ha])*.9); st[S]=dict(S=S,C=R['upperChest'],lat=R['upperChest'][:,:,0]*sg,fro=R['upperChest'][:,:,2],Sh=Sh,E0=E0,W0=W0,H=H,off=off,De=De,Dw=Dw,palm=palm,T=at[S] if at else None); reach(st[S])
    hr=np.r_[np.full(3,1.3),1.1,1.1,np.full(4,.7),np.full(4,.9)]
    def place(q,sig=0.,full=False):
        E=q['Sh']+unit(q['E0']+q['De']-q['Sh'])*l1; W=E+unit(q['W0']+q['Dw']-E)*l2; S=q['S']; W=W if lies else E+loose(unit(E-q['Sh']),unit(W-E),q['C'])*l2; E,W=drop(q['Sh'],E,W,q['C'],rest) if rest else (E,W); p=front_of(unit(E-q['Sh']),unit(W-E),q['H'],S,sig,loop); p,be,hang=natural(p,q['Sh'],E,W,q['C'],S)
        if sig: p=unit(gsm(p,sig,loop))
        E,W=elbowat(q['Sh'],W,p,S); return (E,W,p,be,hang) if full else (E,W)
    def probe(q,E,W,S,B=B,ra=np.r_[ru,rf]):
        X=np.concatenate([q['Sh'][:,None]+(E-q['Sh'])[:,None]*tu[None,:,None],E[:,None]+(W-E)[:,None]*tf[None,:,None],W[:,None]+q['off']],1); r=np.r_[ra,hr]; d,g=B(X,R,P)
        for t in ('thighL','thighR'):   # thighs as tapered capsules
            a,b=P[t],P[t.replace('thigh','calf')]; ab=b-a; s=np.clip(((X-a[:,None])*ab[:,None]).sum(-1)/(ab*ab).sum(1)[:,None],0,1); v=X-a[:,None]-s[...,None]*ab[:,None]; l=np.linalg.norm(v,axis=-1); e=l-(8.4-2.6*s); m=e<d; d=np.where(m,e,d); g=np.where(m[...,None],v/np.maximum(l,1e-6)[...,None],g)
        u=np.einsum('nji,nkj->nki',R['head'],X-P['head'][:,None])+J0['head']-HC; l=np.linalg.norm(u/HR,axis=-1); e=(l-1)*np.linalg.norm(u,axis=-1)/np.maximum(l,1e-6); v=u/HR**2; v=np.einsum('nij,nkj->nki',R['head'],unit(v)); e[:,:6]=1e3; m=e<d; d=np.where(m,e,d); g=np.where(m[...,None],v,g); return np.maximum(r+.3-d,0),g
    if pair and src is not None and 'middle1L' in src.P:
        ks=np.linalg.norm(J0['middle1L']-J0['handL'])/np.linalg.norm(src.P0['middle1L']-src.P0['handL']); c={S:src.P['hand'+S]+(src.P['middle1'+S]-src.P['hand'+S])*.9 for S in 'LR'}; rel=(c['L']-c['R']); dist=np.linalg.norm(rel,axis=1); pw=(1-sstep(16,34,dist)); rel=rel*ks
    else: pw=np.zeros(n); rel=np.zeros((n,3))
    for outer in range(6):
        for S in 'LR':
            q=st[S]; De,Dw=q['De'],q['Dw']
            for it in range(10):
                E,W=place(q); p,g=probe(q,E,W,S); i=p[:,:3].argmax(1); m=p[jn,i]; v=unit(g[jn,i]+q['lat']*np.clip(m*.6-.3,0,2.)[:,None])*(m*.55)[:,None]; De+=v; Dw+=v*.7; i=3+p[:,3:6].argmax(1); t=tf[i-3]; m=p[jn,i]; v=(m*.6)[:,None]*unit(g[jn,i]+(q['lat']*.5+q['fro'])*np.clip(m*.5-.4,0,1.5)[:,None]); De+=v*(1-t)[:,None]; Dw+=v*np.maximum(t,.5)[:,None]; i=6+p[:,6:].argmax(1); Dw+=g[jn,i]*(p[jn,i]*.6)[:,None]
                if lies: reach(q)   # hands that lie on the thighs stay there, only the elbows give way
            sg_=2.0 if outer<3 else .9 if outer<5 else .45; q['De'][:]=gsm(De,sg_,loop); q['Dw'][:]=gsm(Dw,sg_,loop)
            if lies: reach(q)
        if pw.max()>0 and outer<4:
            L,Q=st['L'],st['R']; wl=place(L)[1]+L['palm']; wr=place(Q)[1]+Q['palm']; e=((wl-wr)-rel)*pw[:,None]*.5; L['Dw']-=e; Q['Dw']+=e
    rep={}
    for S in 'LR':
        q=st[S]; E,W,pf,be,hg=place(q,1.6,True); p,_=probe(q,E,W,S); rep['elbow'+S]=(round(float(np.median(be[hg>.5])),0),round(float(np.percentile(be[hg>.5],95)),0)) if (hg>.5).any() else None; rep[S]=(round(float(np.linalg.norm(E-q['E0'],axis=1).max()),1),round(float(np.linalg.norm(W-q['W0'],axis=1).max()),1),round(float(p.max()),1)); armpose(R,S,q['Sh'],E,W,q['H'],loop,pf); P['lowerArm'+S]=E; P['hand'+S]=W; refk(R,P,['hand'+S])
    rep['tuck']=tuck(st,R,P,place,probe,loop)
    if pw.max()>.5: i=dist.argmin(); rep['palms']=(round(float(np.linalg.norm(P['handL'][i]+st['L']['palm'][i]-P['handR'][i]-st['R']['palm'][i])),1),round(float(np.linalg.norm(rel[i])),1))
    return rep
def spread_twist(R):
    """share the roll of upper arm, forearm, thigh and shin between the main and the helper bones"""
    for S in 'LR':
        for a,h,c,r,m,f in (('shoulder','upperArm','lowerArm','upperArm',.35,1.),('hips','thigh','calf','thigh',.45,1.)):
            p=(a if a=='hips' else a+S); ax=J0[c+S]-J0[h+S]; full=R[h+S].copy(); q=np.swapaxes(R[p],1,2)@full; t=twist(q,ax); sw=q@axrot(ax,-t); R[h+S]=R[p]@sw@axrot(ax,m*t); R[h+'Twist'+S]=full
        for h,c,f in (('lowerArm','hand',.62),('calf','foot',.45)):
            ax=J0[c+S]-J0[h+S]; t=twist(np.swapaxes(R[h+S],1,2)@R[c+S],ax); R[h+'Twist'+S]=R[h+S]@axrot(ax,f*t); R['_tw'+h+S]=t
def locals_(R):
    import helpers as h; h.rotations(R); out={b:quat(np.swapaxes(R[PAR[b]],1,2)@R[b] if PAR[b] else R[b]) for b in BONES}; out.update({b:quat(np.swapaxes(R[h.HPAR[b]],1,2)@R[b]) for b in h.HALF}); return out
