"""Final motion set: which public clips are used, how they are adapted, and the checks they have to pass."""
import sys,pickle,json,numpy as np
from multiprocessing import Pool
W=dict(narrow=.85,straight=0.,toe=.6,knee=.35)
# id, label, group, source clip, loop, options, extras for the viewer
SET=[
 ('idle','기본 대기','idle','vrma-idle',True,dict(rest=.75,arm_in=20,narrow=.26,straight=.3,up=1.),{}),
 ('stand','편하게 서기','idle','idle-a',True,dict(rest=.75,arm_in=20,yaw=0,up=.95),{}),
 ('phone','통화하기','idle','idle-talkingphone',True,dict(arm_in=12,up=.9,follow=1.),dict(prop='phone')),
 ('talk','이야기하기','talk','idle-talking',True,dict(arm_in=7,up=.9,follow=.7),{}),
 ('sit','의자에 앉기','sit','sitting-idle',True,dict(narrow=.25,knee=.9,straight=0,up=.75,lap=True),dict(prop='stool')),
 ('sittalk','앉아서 대화','sit','sitting-talking',True,dict(narrow=.25,knee=.9,straight=0,up=.75,lap=True),dict(prop='stool')),
 ('walk','걷기','move','walk-female',True,dict(W,calm=.8,arm_in=6),{}),
 ('walkhappy','신나게 걷기','move','walk-happy',True,dict(W,arm_in=4),{}),
 ('run','달리기','move','run-female',True,dict(W,narrow=.8,calm=.6,level=.45,up=.35),{}),
 ('hello','손 인사','act','greeting',False,dict(arm_in=13,yaw=6),{}),
 ('clap','박수','act','clapping',True,dict(arm_in=3),{}),
 ('cheer','환호','act','cheer-two-arms',True,dict(level=.3),{}),
 ('thumb','엄지 척','act','yes',False,dict(rest=.75,arm_in=13,up=.85),{}),
 ('puzzled','갸우뚱','act','confused',False,dict(rest=.75,arm_in=13,level=.3),{}),
 ('reject','손사래','act','reject',False,dict(arm_in=11),{}),
 ('salute','경례','act','salute',False,dict(rest=.75,arm_in=13),{}),
 ('fist','파이팅','act','victory-fist-pump',False,dict(arm_in=10,up=.6),{}),
 ('jump','점프','act','jump-2',False,dict(narrow=.4,straight=0),{}),
 ('sing','노래하기','dance','singing',True,dict(arm_in=9),dict(prop='mic')),
 ('groove','리듬 타기','dance','dance-simple',True,dict(arm_in=5,up=.6),{}),
 ('charleston','찰스턴','dance','dance-charleston',True,dict(narrow=.7,straight=0,level=.4),{}),
 ('pump','팔 흔들기','dance','dance-arm-pump',True,dict(narrow=.45,level=.4,up=.6),{}),
 ('concept','컨셉아트 포즈','check','drawing',True,{},{}),
 ('apose','A 포즈','check',None,True,{},{}),
 ('tpose','T 포즈','check','rest-pose',True,dict(narrow=.5,straight=0),dict(still=True)),
]
FPS=30.
OPEN=dict(hello=('R',dict(thumb=.85,index=.8,middle=.62,ring=.48,pinky=.30)))   # a friendlier wave: fingers stretched out more than in the clip
# hands that just hang: some clips have no finger data at all (stiff flat hands) or clenched fists; these get a hand at rest. finger: spread and three bends; thumb: under the palm, along the palm, bend (degrees)
REST=dict(soft=(dict(index=(0,10,20,12),middle=(0,16,26,16),ring=(0,22,31,19),pinky=(0,27,34,20)),(16,8,10)),curled=(dict(index=(2,14,24,14),middle=(0,22,30,18),ring=(-2,29,36,22),pinky=(-5,34,40,24)),(26,10,14)))
RELAX=dict(idle=('LR','soft'),stand=('LR','curled'),thumb=('R','curled'),puzzled=('L','curled'))
def resthand(S,kind):
    """rotation of every finger bone of one hand, seen from the bone it hangs on"""
    from retarget import J0,quat; from full import turn
    un=lambda v:np.asarray(v,float)/np.linalg.norm(v); F,T=REST[kind]; M=np.diag([-1.,1,1]) if S=='R' else np.eye(3); J=lambda n:np.asarray(J0[n+'L'],float); f0=un(J('middle1')-J('hand')); s0=J('index1')-J('pinky1'); s0=un(s0-s0@f0*f0); b0=un(np.cross(s0,f0)); o={}
    for n,(sp,*c) in F.items():
        v=un(J(n+'2')-J(n+'1')); a=un(np.cross(b0,v)); a=a if (turn(a,30)@v)@b0<0 else -a
        for q in (0,1,2): m=turn(a,c[q]); o[f'{n}{q+1}{S}']=turn(b0,sp)@m if q==0 else m
    a=un(np.cross(un(J('thumb2')-J('thumb1')),f0)); o['thumb1'+S]=turn(f0,T[0])@turn(b0,T[1]); o['thumb2'+S]=turn(a,T[2]); o['thumb3'+S]=turn(a,T[2]*1.3); return {k:quat((M@m@M)[None])[0] for k,m in o.items()}
HOLD=dict(clap='LR',phone='R',sing='R',salute='R',puzzled='R')   # these hands have to stay on what they touch
def wrists(R,sides='LR',side=34.,back=66.,palm=72.):
    """no clip may cock a wrist further than a real wrist goes: the bend to the thumb or little finger side and the bend to the back or the palm are eased into range, the fingers go along"""
    from retarget import J0; un=lambda v:np.asarray(v,float)/np.linalg.norm(v)
    lim=lambda x,m: np.where(abs(x)<=.7*m,x,np.sign(x)*(.7*m+.3*m*np.tanh((abs(x)-.7*m)/(.3*m))))
    def rot(w): t=np.linalg.norm(w,axis=1)[:,None,None]; k=w/np.maximum(t[:,:,0],1e-9); K=np.zeros((len(w),3,3)); K[:,0,1],K[:,0,2],K[:,1,0],K[:,1,2],K[:,2,0],K[:,2,1]=-k[:,2],k[:,1],k[:,2],-k[:,0],-k[:,1],k[:,0]; return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*(K@K)
    for S in sides:
        J=lambda n:np.asarray(J0[n+S],float); h=un(J('middle1')-J('hand')); s=J('index1')-J('pinky1'); s=un(s-s@h*h); b=np.cross(s,h)*(1 if S=='L' else -1); A=R['lowerArm'+S]; H=R['hand'+S]; d=np.einsum('nji,njk,k->ni',A,H,h)
        x=np.cross(h,d); n=np.linalg.norm(x,axis=1); w=x/np.maximum(n,1e-9)[:,None]*np.arctan2(n,d@h)[:,None]; u=np.degrees(w@s)*(1 if S=='L' else -1); v=np.degrees(w@b); u2=np.where(u>0,lim(u,back),lim(u,palm)); v2=lim(v,side); w2=np.radians(u2*(1 if S=='L' else -1))[:,None]*s+np.radians(v2)[:,None]*b
        D=A@rot(w2)@np.swapaxes(rot(w),1,2)@np.swapaxes(A,1,2)
        for k in ['hand'+S]+[f'{f}{q}{S}' for f in ('thumb','index','middle','ring','pinky') for q in (1,2,3)]: R[k]=D@R[k]
def rolls(R,loop,most=118.,side=34.,back=66.,palm=72.):
    """a hand can only roll about half a turn on its forearm. Where a clip lets it run on past that (its elbow points elsewhere than ours), the shortest natural way between the good moments is taken; clips that stay in range are not touched"""
    from retarget import J0,twist,gsm; un=lambda v:np.asarray(v,float)/np.linalg.norm(v); wrap=lambda x:(x+180.)%360.-180.; g=np.arange(-105.,106.,5.); out={}
    def rot(w): t=np.linalg.norm(w,axis=1)[:,None,None]; k=w/np.maximum(t[:,:,0],1e-9); K=np.zeros((len(w),3,3)); K[:,0,1],K[:,0,2],K[:,1,0],K[:,1,2],K[:,2,0],K[:,2,1]=-k[:,2],k[:,1],k[:,2],-k[:,0],-k[:,1],k[:,0]; return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*(K@K)
    lim=lambda x,m: np.where(abs(x)<=.7*m,x,np.sign(x)*(.7*m+.3*m*np.tanh((abs(x)-.7*m)/(.3*m))))
    for S in 'LR':
        J=lambda n:np.asarray(J0[n+S],float); ax=un(J('hand')-J('lowerArm')); q=np.swapaxes(R['lowerArm'+S],1,2)@R['hand'+S]; t=np.degrees(twist(q,ax)); n=len(t)
        if np.abs(wrap(t)).max()<=most: continue
        tt=np.tile(t,3) if loop else t; c=np.zeros(len(g)); B=[]; step=45*(g[:,None]-g[None])**2
        for x in tt: m=c[None]+step; j=m.argmin(1); B.append(j); c=m[np.arange(len(g)),j]+wrap(g-x)**2
        k=int(c.argmin()); path=[]
        for j in B[::-1]: path.append(k); k=int(j[k])
        path=g[np.array(path[::-1])]; path=path[n:2*n] if loop else path; path=gsm(path[:,None],1.2,loop)[:,0]; d=wrap(path-t); bad=(np.abs(wrap(t))>105)|(np.abs(d)>40); w=bad.astype(float)
        for _ in range(3): w=np.maximum(w,np.maximum(np.roll(w,1),np.roll(w,-1))) if loop else np.maximum(w,np.maximum(np.r_[w[:1],w[:-1]],np.r_[w[1:],w[-1:]]))
        w=np.clip(gsm(w[:,None],1.6,loop)[:,0]*1.15,0,1); new=wrap(t)+w*d; new=np.degrees(np.unwrap(np.radians(new)))
        Tw=lambda a:rot(np.radians(a)[:,None]*ax[None]); sw=q@Tw(-t); h=ax; b_=np.einsum('nij,j->ni',sw,h); x=np.cross(h,b_); l=np.linalg.norm(x,axis=1); ww=x/np.maximum(l,1e-9)[:,None]*np.arctan2(l,b_@h)[:,None]
        s0=J('index1')-J('pinky1'); s0=un(s0-s0@h*h); b0=np.cross(s0,h)*(1 if S=='L' else -1); T2=Tw(new); s1,b1=np.einsum('nij,j->ni',T2,s0),np.einsum('nij,j->ni',T2,b0); sg=1 if S=='L' else -1
        u=np.degrees((ww*s1).sum(1))*sg; v=np.degrees((ww*b1).sum(1)); u2=np.where(u>0,lim(u,back),lim(u,palm)); v2=lim(v,side); u2,v2=u+(u2-u)*w,v+(v2-v)*w; w2=np.radians(u2*sg)[:,None]*s1+np.radians(v2)[:,None]*b1; w2=ww*(1-w[:,None])+w2*w[:,None]
        H=R['lowerArm'+S]@rot(w2)@T2; D=H@np.swapaxes(R['hand'+S],1,2); out[S]=(round(float(np.abs(wrap(t)).max())),round(float(np.abs(new).max())),int(bad.sum()))
        for k in ['hand'+S]+[f'{f}{q_}{S}' for f in ('thumb','index','middle','ring','pinky') for q_ in (1,2,3)]: R[k]=D@R[k]
    return out
def smoothq(q,s,loop):
    from retarget import gsm
    if len(q)<5: return q
    q=q.copy()
    for i in range(1,len(q)):
        if (q[i]*q[i-1]).sum()<0: q[i]*=-1
    if loop and (q[0]*q[-1]).sum()<0: return q
    y=gsm(q,s,loop); return y/np.linalg.norm(y,axis=1,keepdims=True)
def one(a):
    from retarget import Source,retarget,spread_twist,locals_,J0,fk,SOLE,BONES,gsm
    import helpers as h
    id,label,group,src,loop,kw,ex=a
    if src is None:
        n=2; R={b:np.tile(np.eye(3),(n,1,1)) for b in BONES}; P=fk(R,np.tile(J0['hips'],(n,1))); q=locals_(R); return dict(id=id,label=label,group=group,loop=loop,t=np.arange(n)/FPS,rot=q,hips=P['hips'],extra=ex),{}
    if src=='drawing':
        from full import drawing_pose
        R,P=drawing_pose(); R={b:np.repeat(R[b],2,0) for b in BONES}; P={k:np.repeat(v,2,0) for k,v in P.items()}; return dict(id=id,label=label,group=group,loop=loop,t=np.arange(2)/FPS,rot=locals_(R),hips=P['hips'],extra=ex),{}
    s=Source(src,'vrma' if src.startswith('vrma') else 'm2m'); R,P,info=retarget(s,loop=loop,**kw)
    if ex.get('still'):
        for k in R: R[k]=np.repeat(R[k][:1],2,0)
        P={k:np.repeat(v[:1],2,0) for k,v in P.items()}
    ex=dict(ex); tk=info['arms'].pop('tuck') if 'arms' in info else None
    if ex.get('prop') in ('phone','mic') or id in ('salute','puzzled'): import props; e,reach=props.hold(R,P,ex.get('prop',id),loop); ex.update(e); info['arms']['reach']=round(reach,2)
    wrists(R,[x for x in 'LR' if x not in HOLD.get(id,'')]); ro=rolls(R,loop); spread_twist(R); q=locals_(R); hips=P['hips'].copy(); n=len(hips)
    if id in OPEN:
        S,k=OPEN[id]
        for f,w in k.items():
            for j in (1,2,3): a=q[f'{f}{j}{S}']; a=a*np.where(a[:,3:]<0,-1,1); a=a*w+np.array([0,0,0,1.])*(1-w); q[f'{f}{j}{S}']=a/np.linalg.norm(a,axis=1,keepdims=True)
    if id in RELAX:
        for S in RELAX[id][0]:
            for k,v in resthand(S,RELAX[id][1]).items(): q[k]=np.tile(v,(n,1))
    if group!='move':   # keep her standing on the middle of the stage
        c=hips[:-1 if loop else None].mean(0); hips[:,[0,2]]-=c[[0,2]]; sh=c[[0,2]]
    else: sh=np.zeros(2)
    if loop and n>4:    # close the loop exactly
        dg=lambda a,b:2*np.degrees(np.arccos(np.clip(abs((a*b).sum()),0,1))); gap,b=max((dg(v[0],v[-1]),k) for k,v in q.items()); st=max(dg(q[b][-1],q[b][-2]),dg(q[b][0],q[b][1]))
        if gap>1.5 and gap>.45*st: q={k:np.r_[v,v[:1]] for k,v in q.items()}; hips=np.r_[hips,hips[:1]]; n+=1; R={k:np.concatenate([v,v[:1]]) for k,v in R.items() if v.ndim==3}; P={k:np.concatenate([v,v[:1]]) for k,v in P.items()}
        m=min(8,n//4); w=np.linspace(0,1,m+1)[1:]
        for k,v in q.items():
            d=np.where((v[-m:]*v[:1]).sum(1,keepdims=True)<0,-1,1); x=v[-m:]*d*(1-w[:,None])+v[:1]*w[:,None]; v[-m:]=x/np.linalg.norm(x,axis=1,keepdims=True)
        hips[-m:]+=(hips[0]-hips[-1])*w[:,None]
    else: gap=0
    for k in q: q[k]=smoothq(q[k],.7 if any(x in k for x in ('Arm','hand','shoulder','elbow')) else .45,loop)
    for v in q.values():
        for i in range(1,n):
            if (v[i]*v[i-1]).sum()<0: v[i]*=-1
    # ---- checks
    jerk=0; worst=''
    for k,v in q.items():
        if n<5: break
        w=2*np.degrees(np.arccos(np.clip(abs((v[1:]*v[:-1]).sum(1)),0,1))); a_=abs(np.diff(w)).max()
        if a_>jerk: jerk,worst=a_,k
    low=[];slide=[]
    for S in 'LR':
        sg=1 if S=='L' else -1; pt=np.stack([P['foot'+S]+np.einsum('nij,j->ni',R['foot'+S],SOLE[k]*[sg,1,1]-J0['foot'+S]) for k in ('heel','ball')],1); tip=P['toes'+S]+np.einsum('nij,j->ni',R['toes'+S],SOLE['tip']*[sg,1,1]-J0['toes'+S]); low.append(min(pt[...,1].min(),tip[:,1].min()))
        for k in (0,1): v=np.linalg.norm(np.diff(pt[:,k][:,[0,2]],axis=0),axis=1); on=(pt[1:,k,1]<1.0)&(pt[:-1,k,1]<1.0); vel=np.diff(pt[:,k],axis=0)[on]; slide.append((v[on],vel))
    rep=dict(tuck={k:np.degrees(np.percentile(v,[5,50,95])).round(0).tolist() for k,v in tk.items()} if tk else None,frames=n,arms=info['arms'],gap=round(float(gap),1),jerk=(round(float(jerk),1),worst),low=[round(float(x),2) for x in low])
    wrap=0
    if loop and n>4:
        for v in q.values(): w=[2*np.degrees(np.arccos(np.clip(abs((v[a]*v[b]).sum()),0,1))) for a,b in ((-2,-1),(0,1))]; wrap=max(wrap,abs(w[0]-w[1]))
    rep['wrap']=round(float(wrap),1)
    if group=='move':   # the floor runs under her exactly as fast as the foot that carries the weight
        num=np.zeros(n-1); den=np.zeros(n-1)
        for S in 'LR':
            sg=1 if S=='L' else -1
            for k in ('heel','ball'): pt=P['foot'+S]+np.einsum('nij,j->ni',R['foot'+S],SOLE[k]*[sg,1,1]-J0['foot'+S]); h=(pt[1:,1]+pt[:-1,1])/2; w=np.clip(1-h/1.2,0,1)**2; num+=w*np.diff(pt[:,2]); den+=w
        i=np.arange(n-1); ok=den>.15; v=np.interp(i,i[ok],num[ok]/den[ok],period=n-1); v=np.full(n-1,-300./FPS) if ok.mean()<.25 else gsm(np.r_[v,v[:1]],1.5,True)[:-1]; res=max(np.abs(v)); z=np.r_[0,np.cumsum(v)]; ex['floor']=[round(float(x)*.01,4) for x in z]; rep['speed']=round(float(-z[-1]*.01/((n-1)/FPS)),2); rep['contact frames']=f'{ok.sum()}/{n-1}'
    else: rep['slide cm/frame']=round(float(max([x[0].max() if len(x[0]) else 0 for x in slide])),2)
    if ex.get('prop')=='stool': ex['seat']=round(float((P['thighL'][:,1].mean()+P['thighR'][:,1].mean())/2*.01)-.074,4)   # the joint sits 9 cm above the underside, the cushion gives way by one and a half
    if tk and max(v.max() for v in tk.values())>.02: ex['tuck']={k:np.degrees(np.interp(np.linspace(0,len(v)-1,25),np.arange(len(v)),v)).round().astype(int).tolist() for k,v in tk.items()}   # how far a hanging arm may swing in without the hoodie
    return dict(id=id,label=label,group=group,loop=loop,t=np.arange(n)/FPS,rot=q,hips=hips,extra=ex,shift=sh),rep
if __name__=='__main__':
    only=sys.argv[1:]   # with names: only these clips are made again, the others stay
    with Pool(4) as p: out=p.map(one,[a for a in SET if not only or a[0] in only],chunksize=1)
    for a,r in out: print(a['id'],r)
    new={a['id']:a for a,_ in out}
    if only: old=pickle.load(open('../data/anims.pkl','rb')); new=[new.get(a['id'],a) for a in old]
    else: new=list(new.values())
    pickle.dump(new,open('../data/anims.pkl','wb'))
