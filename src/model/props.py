"""Hand props: puts phone or microphone where it belongs relative to the head and solves the right arm and the fingers for it.
Returns the matrix of the prop in the space of the hand bone (metres), which the viewer uses to attach it."""
import numpy as np
from retarget import J0,unit,between,axrot,armpose,refk,gsm
S='R'; HA=J0['hand'+S]; N=unit(np.array([.87,-.45,-.05])); F=unit(J0['middle3'+S]-HA); F=unit(F-(F@N)*N); L=np.cross(F,N); L=L if L[2]>0 else -L   # palm normal, finger direction, towards the index side
CURL=unit(np.cross(F,N))   # turning about this axis closes the fingers
def basis(y,z):
    """columns x,y,z; y kept, z as close as possible to the wish"""
    y=unit(np.asarray(y,float)); z=np.asarray(z,float); z=unit(z-(z*y).sum(-1,keepdims=True)*y); return np.stack([np.cross(y,z),y,z],-1)
def solve(R,P,Rh,W,loop,pole=None,w=None):
    """bring the wrist to W and the hand to Rh; the elbow stays on its side of the line shoulder - wrist, or moves towards pole by w"""
    ua,la,ha='upperArm'+S,'lowerArm'+S,'hand'+S; A=P[ua]; l1=np.linalg.norm(J0[la]-J0[ua]); l2=np.linalg.norm(J0[ha]-J0[la]); d=W-A; D=np.linalg.norm(d,axis=1); Lc=np.clip(D,abs(l1-l2)+.5,(l1+l2)*.998); u=d/D[:,None]; k=P[la]-A; k=k if pole is None else unit(k)*(1-w[:,None])+pole*w[:,None]; k=k-(k*u).sum(1,keepdims=True)*u; k=unit(gsm(unit(k),2,loop)); k=unit(k-(k*u).sum(1,keepdims=True)*u); x=(l1*l1-l2*l2+Lc*Lc)/(2*Lc); h=np.sqrt(np.maximum(l1*l1-x*x,0)); E=A+u*x[:,None]+k*h[:,None]; W=A+u*Lc[:,None]
    H=np.einsum('nij,j->ni',R[ua],np.cross(unit(J0[la]-J0[ua]),[0,0,1.])); old=R[ha].copy(); armpose(R,S,A,E,W,H,loop); R[ha]=Rh
    for f in ('thumb','index','middle','ring','pinky'):
        for q in (1,2,3): b=f'{f}{q}{S}'; R[b]=Rh@np.swapaxes(old,1,2)@R[b]
    P[la]=E; P[ha]=W; refk(R,P,[ha]); return float((D/(l1+l2)).max())
def out(B,c): M=np.eye(4); M[:3,:3]=B; M[:3,3]=c*.01; return [round(float(x),5) for x in M.T.ravel()]
GRIP=dict(index=(5,6,8),middle=(7,12,42),ring=(6,42,34),pinky=(4,58,34))
def phone(R,P,loop):
    n=len(P['head']); up=unit(np.array([-.10,.66,-.745])); Bh=basis(.77*F+.64*L,N); ch=J0['middle1'+S]-HA+N*2.05+Bh[:,1]*1.3
    B0=basis(up,[1.,0,0]); c0=np.array([-12.2,144.2,-.6])-up*5.9-B0[:,2]*.5; Rh=R['head']@(B0@Bh.T); c=P['head']+np.einsum('nij,j->ni',R['head'],c0-J0['head']); r=solve(R,P,Rh,c-np.einsum('nij,j->ni',Rh,ch),loop)
    for f,a in GRIP.items():
        t=0
        for q in (1,2,3): t+=a[q-1]; R[f'{f}{q}{S}']=Rh@axrot(CURL,np.radians(t))
    for q,(a,b) in ((1,(7,0)),(2,(9,2)),(3,(4,10))): R[f'thumb{q}{S}']=Rh@axrot(N,np.radians(a))@axrot(CURL,np.radians(b))
    refk(R,P,['hand'+S]); return dict(hold=out(Bh,ch),look=.12),r
def mic(R,P,loop):
    ha='hand'+S; l=unit(L+.05*F); R0=R[ha]; g=np.einsum('nji,nj->ni',R0,(P['middle1'+S]+P['middle3'+S])/2-P[ha]).mean(0)+N*.3; t=unit(np.array([-.34,-.60,.72])); b0=np.array([-1.2,136.1,15.4])
    y=np.einsum('nij,j->ni',R['head'],-t); Rh=between(np.einsum('nij,j->ni',R0,l),y)@R0; c=P['head']+np.einsum('nij,j->ni',R['head'],b0+t*10.05-J0['head']); r=solve(R,P,Rh,c-np.einsum('nij,j->ni',Rh,g),loop); return dict(hold=out(basis(l,N),g),look=.20),r
def salute(R,P,loop):
    """the clip holds the flat hand over the crown of our bigger head: bring the finger tips to the end of the eyebrow"""
    from retarget import D
    ha='hand'+S; Hd=R['head']; to=lambda v:np.einsum('nij,...j->ni',Hd,np.asarray(v,float)); at=lambda x:P['head']+to(np.asarray(x)-J0['head']); m3='middle3'+S; tip=P[m3]+np.einsum('nij,j->ni',R[m3],D['tails'][m3]-J0[m3]); f=unit(tip-P[ha]); l=np.linalg.norm(tip-P[ha],axis=1)
    g=at([-9.9,147.8,11.8]); w=gsm(1-smooth(17,38,np.linalg.norm(tip-g,axis=1)),2.,loop); w=np.clip(w/w.max(),0,1); goal=unit(to([.79,.59,.04])); f1=unit(f*(1-w[:,None])+goal*w[:,None]); Rh=between(f,f1)@R[ha]; W=P[ha]*(1-w[:,None])+(g-goal*l[:,None])*w[:,None]
    r=solve(R,P,Rh,W,loop,pole=np.einsum('nij,j->ni',R['upperChest'],unit(np.array([-1.,-.30,.05]))),w=w); refk(R,P,[ha]); return {},r
def scratch(R,P,loop):
    """hand at the back of the head: the elbow points out to the side instead of straight ahead"""
    ha='hand'+S; d=np.linalg.norm(P[ha]-P['head']-np.einsum('nij,j->ni',R['head'],np.array([0,149.,-1.5])-J0['head']),axis=1); w=gsm(1-smooth(20,34,d),2.,loop); w=np.clip(w/w.max(),0,1); r=solve(R,P,R[ha].copy(),P[ha].copy(),loop,pole=np.einsum('nij,j->ni',R['upperChest'],unit(np.array([-.86,-.05,.45]))),w=w); refk(R,P,[ha]); return {},r
def smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def hold(R,P,kind,loop): return dict(phone=phone,mic=mic,salute=salute,puzzled=scratch)[kind](R,P,loop)
