"""Helper bones that turn half as far as their joint. They carry the middle of every shoulder, elbow, hip and knee blend, which keeps the volume linear skinning would lose."""
import numpy as np
from body import BONES,SKEL
JOINTS=dict(shoulderHalf=('shoulder','upperArm','shoulder'),elbowHalf=('upperArmTwist','lowerArm','upperArm'),hipHalf=('hips','thigh','hips'),kneeHalf=('thighTwist','calf','thigh'))   # name: (rotation from, rotation to, parent node)
PAR={b:SKEL[b][0] for b in BONES}
def full(n,S): return n if n=='hips' else n+S
HALF=[h+S for S in 'LR' for h in JOINTS]
HPAR={h+S:full(p,S) for S in 'LR' for h,(_,_,p) in JOINTS.items()}; HPOS={h+S:c+S for S in 'LR' for h,(_,c,_) in JOINTS.items()}
def under(b):
    out=[]
    for x in BONES:
        y=x
        while y is not None and y!=b: y=PAR[y]
        if y==b: out.append(x)
    return out
def split(W):
    """n x (62+extra) -> n x (62+8+extra)"""
    W=np.asarray(W,float); nb=len(BONES); n=len(W); X=np.zeros((n,W.shape[1]+len(HALF))); X[:,:nb]=W[:,:nb]; X[:,nb+len(HALF):]=W[:,nb:]
    for h in HALF:
        a=[BONES.index(b) for b in under(HPOS[h])]; e=h[-1]; tw=[BONES.index(b) for b in (['upperArmTwist'+e] if h.startswith('shoulder') else ['thighTwist'+e] if h.startswith('hip') else [])]; A=sorted(set(a+tw)); A+= [nb+HALF.index(k+e) for k in (['elbowHalf'] if h.startswith('shoulder') else ['kneeHalf'] if h.startswith('hip') else [])]
        s=X.sum(1); r=X[:,A].sum(1)/np.maximum(s,1e-9); on=(r>1e-4)&(r<1-1e-4); Am=np.zeros(X.shape[1],bool); Am[A]=True; lo=on&(r<.5); hi=on&(r>=.5); j=nb+HALF.index(h)
        X[np.ix_(lo,~Am)]*=((1-2*r[lo])/(1-r[lo]))[:,None]; X[np.ix_(lo,Am)]=0; X[np.ix_(hi,Am)]*=((2*r[hi]-1)/r[hi])[:,None]; X[np.ix_(hi,~Am)]=0; X[lo,j]=(2*r*s)[lo]; X[hi,j]=((2-2*r)*s)[hi]
    return X
def slerp_half(Q):
    """half of a rotation matrix (n,3,3)"""
    from retarget import quat,rotq
    q=quat(Q); q=np.where(q[...,3:]<0,-q,q); q[...,3]+=1; return rotq(q)
def rotations(R):
    for h in HALF:
        a,b,_=JOINTS[h[:-1]]; a,b=full(a,h[-1]),full(b,h[-1]); R[h]=R[a]@slerp_half(np.swapaxes(R[a],1,2)@R[b])

def cap(W,k):
    """at most k bones per point without a jump between neighbours: the next largest weight is taken off all of them"""
    W=np.asarray(W,float)
    if W.shape[1]<=k: return W
    s=-np.sort(-W,1)[:,k:k+1]; X=np.maximum(W-s,0); return X/np.maximum(X.sum(1,keepdims=True),1e-9)*W.sum(1,keepdims=True)

# ---- hoodie only: a loose sleeve follows the direction of upper arm and forearm like a tube; it never takes over their twist
TUBE=dict(sleeveHalf=('shoulder','upperArm',('shoulderHalf',)),sleeve=('shoulder','upperArm',('upperArm','upperArmTwist')),sleeveElbow=('sleeve','lowerArm',('elbowHalf',)),sleeveLower=('sleeve','lowerArm',('lowerArm','lowerArmTwist')),sleeveCuff=('sleeveLower','hand',('hand',)))   # name: (parent node, joint it turns about, bones it replaces)
SLEEVE=[b+S for S in 'LR' for b in TUBE]; SPAR={b+S:TUBE[b][0]+S for S in 'LR' for b in TUBE}; SPOS={b+S:TUBE[b][1]+S for S in 'LR' for b in TUBE}
CUFF=.72   # share of the bend of the wrist that the end of the sleeve goes along with
def part(Q,k):
    """the same turn, k times as far"""
    from retarget import quat,rotq
    q=quat(Q[None])[0]; q=q if q[3]>=0 else -q; a=np.arccos(np.clip(q[3],-1,1)); return np.eye(3) if a<1e-6 else rotq(np.r_[q[:3]/np.sin(a)*np.sin(a*k),np.cos(a*k)][None])[0]
def sleeve_split(X):
    """n x (62+8+extra) -> n x (62+8+8+extra)"""
    k=len(BONES)+len(HALF); names=list(BONES)+HALF; X=np.asarray(X,float); Y=np.hstack([X[:,:k],np.zeros((len(X),len(SLEEVE))),X[:,k:]])
    for i,b in enumerate(SLEEVE):
        for o in TUBE[b[:-1]][2]: j=names.index(o+b[-1]); Y[:,k+i]+=X[:,j]; Y[:,j]=0
    return Y
def sleeves(R,P):
    """adds the sleeve bones to a pose: shortest turn from the rest direction, upper arm seen from the chest, forearm seen from the upper sleeve"""
    from retarget import J0,between
    for S in 'LR':
        n=lambda v:v/np.linalg.norm(v); u,f=n(J0['lowerArm'+S]-J0['upperArm'+S]),n(J0['hand'+S]-J0['lowerArm'+S]); C=R['upperChest'][0]; A=C@between(u,C.T@n(P['lowerArm'+S][0]-P['upperArm'+S][0])); B=A@between(f,A.T@n(P['hand'+S][0]-P['lowerArm'+S][0])); half=lambda a,b:a@slerp_half((a.T@b)[None])[0]; h0=n(J0['middle1'+S]-J0['hand'+S]); d=between(h0,B.T@R['hand'+S][0]@h0); C2=B@part(d,CUFF)
        for b,M in zip(TUBE,(half(R['shoulder'+S][0],A),A,half(A,B),B,C2)): R[b+S]=M[None]; P[b+S]=P[TUBE[b][1]+S]
