"""skeleton of the new body (A-pose, cm) and skin weights on the character's own bones"""
from rigpos import *; import pickle
G=pickle.load(open('skin3.pkl','rb')); JT=d['JT']; dn=lambda k:down(np.array(JT[k])[None])[0]
JN=dict(hips=(0,91.,.0),spine=(0,95.,.4),chest=(0,101.8,.3),upperChest=(0,111.5,-.9),neck=(0,130.4,-2.3),head=(0,136.4,-1.0))
SIDE=dict(shoulder=(2.2,128.2,-1.0),upperArm=(12.9,125.0,-1.4),lowerArm=tuple(dn('lowerArmL')),hand=tuple(dn('handL')),thigh=(8.4,84.6,-.4),calf=(5.9,49.0,.1),foot=(6.2,9.0,-2.9),toes=(6.9,1.9,7.2),breast=(7.0,117.4,5.0))
for f in ('thumb','index','middle','ring','pinky'):
    for k in (1,2,3,4): SIDE[f'{f}{k}']=tuple(dn(f'{f}{k}L'))
# joints of the arm sit in the middle of the flesh: (outwards across the bone, forwards)
CEN=dict(upperArm=(.40,.10),lowerArm=(1.24,-.36),hand=(1.05,.0),thumb1=(.95,-.35),thumb2=(1.25,-1.05),thumb3=(1.28,-.50),thumb4=(1.26,-.41),index1=(.86,-.28),index2=(.93,-.34),index3=(.93,-.29),index4=(1.07,-.34),middle1=(.68,-.30),middle2=(.82,-.32),middle3=(.95,-.33),middle4=(1.07,-.36),ring1=(.62,-.24),ring2=(.91,-.26),ring3=(.94,-.26),ring4=(1.05,-.28),pinky1=(.76,-.05),pinky2=(1.0,-.22),pinky3=(1.04,-.22),pinky4=(1.08,-.28))
_nx=dict(upperArm='lowerArm',lowerArm='hand',hand='middle1'); _S0={k:np.array(v,float) for k,v in SIDE.items()}
for k,(a_,f_) in CEN.items():
    c_=_nx.get(k) or (k[:-1]+str(int(k[-1])+1) if k[-1]!='4' else None); A_=_S0[k] if c_ else _S0[k[:-1]+'3']; B_=_S0[c_] if c_ else _S0[k]; u_=(B_-A_)/np.linalg.norm(B_-A_); fr=np.array([0,0,1.])-u_*u_[2]; fr/=np.linalg.norm(fr); SIDE[k]=tuple(_S0[k]+np.cross(fr,u_)*a_+fr*f_)
from narrow import warp
for k in SIDE: SIDE[k]=tuple(warp(np.array(SIDE[k],float)[None])[0])
J={k:np.array(v,float) for k,v in JN.items()}; TAIL={}
for S,sg in (('L',1),('R',-1)):
    for k,v in SIDE.items():
        q=np.array(v,float)*[sg,1,1]
        if k[-1]=='4': TAIL[k[:-1]+'3'+S]=q
        else: J[k+S]=q
    for a,b in (('upperArm','lowerArm'),('lowerArm','hand'),('thigh','calf'),('calf','foot')): J[a+'Twist'+S]=.5*(J[a+S]+J[b+S])
PAR={b:SKEL[b][0] for b in BONES}; SEG=dict(upperArm=('upperArm','lowerArm',.18,.82),lowerArm=('lowerArm','hand',.10,.85),thigh=('thigh','calf',.20,.85),calf=('calf','foot',.12,.85))
def own(Wv,P):
    """weights over the source bones (n x 119) -> weights over BONES, the long bones shared with their twist helpers"""
    o=np.zeros((len(P),len(BONES))); g=lambda n:np.asarray(Wv[:,bn.index(n)]).ravel()
    for b in BONES:
        if b in VR: o[:,BONES.index(b)]+=g(VR[b])
    for S in 'LR':
        o[:,BONES.index('breast'+S)]+=g(f'J_Sec_{S}_Bust1')+g(f'J_Sec_{S}_Bust2')
        for a,(p,c,t0,t1) in SEG.items(): A,B=J[p+S],J[c+S]; t=((P-A)@(B-A))/((B-A)@(B-A)); k=np.clip((t-t0)/(t1-t0),0,1); i,j=BONES.index(a+S),BONES.index(a+'Twist'+S); o[:,j]=o[:,i]*k; o[:,i]*=1-k
    s=o.sum(1,keepdims=True); assert s.min()>.4,s.min(); return o/s
def diffuse(W,F,it,lam=.5,n=None,keep=None):
    """evens weights out over a mesh"""
    n=n or len(W); C=cot(np.zeros((n,3))+0,F) if False else None; e=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1),axis=0); A=sp.coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); A=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A; k=np.ones((n,1))*lam if keep is None else lam*(1-np.asarray(keep)[:,None])
    for _ in range(it): W=W+(A@W-W)*k
    return W
if __name__=='__main__':
    P=G['X']; W=own(W,P); 
    print('bones',len(BONES),'max influences',(W>.004).sum(1).max()); pickle.dump(dict(joints=J,parent=PAR,tails=TAIL,W=W),open('rig2.pkl','wb')); pickle.dump(dict(joints=J,parent=PAR,tails=TAIL),open('../data/skin.pkl','wb'))
    for b in ('upperArmL','lowerArmL','handL','thighL','calfL','footL'): print(b,J[b].round(2))
