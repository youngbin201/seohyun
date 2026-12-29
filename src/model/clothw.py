"""skin weights of hoodie, hood, bands, cords and underwear; collects every part with positions and weights for posing and motion tests"""
from rig2 import *; from hoodC import loops; from scipy.spatial import cKDTree
R2=pickle.load(open('rig2.pkl','rb')); BV,BW=G['X'],R2['W']; I_=lambda *n:[BONES.index(b) for b in n]; ix=BONES.index
ARM=[i for i,b in enumerate(BONES) if any(b.startswith(q) for q in ('upperArm','lowerArm','hand','thumb','index','middle','ring','pinky'))]; FING=[i for i,b in enumerate(BONES) if any(b.startswith(q) for q in ('thumb','index','middle','ring','pinky'))]; LEG=[i for i,b in enumerate(BONES) if any(b.startswith(q) for q in ('thigh','calf','foot','toes'))]
bw=BW.copy()
for S in 'LR':
    f=[i for i in FING if BONES[i][-1]==S]; bw[:,ix('hand'+S)]+=bw[:,f].sum(1); bw[:,f]=0
wa=bw[:,ARM].sum(1); handw=bw[:,I_('handL','handR')].sum(1)
def near(P,sel,k=24,r=1.6):
    i0=np.where(sel)[0]; dd,i=cKDTree(BV[i0]).query(P,k=k); w=np.exp(-((dd-dd[:,:1])/r)**2)/(1+0*dd); w/=w.sum(1,keepdims=True); return np.einsum('nk,nkb->nb',w,bw[i0[i]]),dd[:,0]
def norm(W): W=np.maximum(W,0); W[W<2e-3]=0; return W/W.sum(1,keepdims=True)
UA={S:(J['hand'+S]-J['upperArm'+S])/np.linalg.norm(J['hand'+S]-J['upperArm'+S]) for S in 'LR'}
BEND=9.   # cm above and below the elbow over which the sleeve turns from the upper arm to the forearm
def hoodie(o):
    H=o['H']; n1=o['n1']; X=o['X2'][:n1]; Q1=H['Q1']; T1=H['T1']; slv=np.zeros(n1,bool); tor=np.zeros(n1,bool)
    s=T1[:,0]==4; slv[np.unique(Q1[s])]=True; tor[np.unique(Q1[~s])]=True; side=np.where(X[:,0]>=0,1,-1); W=np.zeros((n1,len(BONES)))
    # sleeves follow the arm inside them, torso the trunk; at the armhole both meet
    for sg in (1,-1):
        S='L' if sg>0 else 'R'; q=slv&(side==sg); armv=(BV[:,0]*sg>7)&(bw[:,[i for i in ARM+I_('shoulder'+S) if BONES[i][-1]==S]].sum(1)>.55)&(handw<.9); Wa,_=near(X[q],armv,40,2.4); W[q]=Wa
        t=((X[q]-J['upperArm'+S])@UA[S]); 
        # the wide underside hangs from the arm: position along the arm decides, not the distance
        L1=(J['lowerArm'+S]-J['upperArm'+S])@UA[S]
    t=tor&~slv; W[t],_=near(X[t],(wa<.75),40,2.6); both=tor&slv
    F=np.r_[Q1[:,[0,1,2]],Q1[:,[0,2,3]]]; W=diffuse(W,F,7,.5); 
    # a loose sleeve bends over a long stretch round the elbow, not in one place
    for sg in (1,-1):
        S='L' if sg>0 else 'R'; q=np.where(slv&(side==sg))[0]; t=(X[q]-J['upperArm'+S])@UA[S]; e=(J['lowerArm'+S]-J['upperArm'+S])@UA[S]; r=st(e-BEND,e+BEND,t); up,lo=I_('upperArm'+S,'upperArmTwist'+S),I_('lowerArm'+S,'lowerArmTwist'+S,'hand'+S); u,l=W[np.ix_(q,up)],W[np.ix_(q,lo)]; su,sl=u.sum(1),l.sum(1); s=su+sl
        u=np.where((su>1e-3)[:,None],u/np.maximum(su,1e-9)[:,None],[0.,1.]); l=np.where((sl>1e-3)[:,None],l/np.maximum(sl,1e-9)[:,None],[1.,0.,0.]); W[np.ix_(q,up)]=u*(s*(1-r))[:,None]; W[np.ix_(q,lo)]=l*(s*r)[:,None]
    # cuffs keep their shape: they sit on the forearm, the hand moves inside
    for S in 'LR':
        h=ix('hand'+S); a=ix('lowerArmTwist'+S); W[:,a]+=W[:,h]*.72; W[:,h]*=.28
    # hem band: mostly pelvis, a little of the thighs so that it rides over a lifted leg
    y=X[:,1]; k=st(98,86,y)*(~slv); th=W[:,LEG].sum(1); W[:,LEG]*=(1-.62*k)[:,None]; W[:,ix('hips')]+=.62*k*th; W=diffuse(W,F,2,.5); return norm(W)
def hood(o,Wn,Xn,Nn=None):
    h=o['hood']; X=h['V']; sel=(BV[:,1]>112)&(BV[:,1]<136)&(wa<.6); W,dd=near(X,sel,60,3.4); n=W[:,ix('neck')].copy(); W[:,ix('neck')]=np.minimum(n,.18); W[:,ix('upperChest')]+=n-W[:,ix('neck')]; hd=W[:,ix('head')].copy(); W[:,ix('head')]=0; W[:,ix('upperChest')]+=hd
    F=np.r_[h['Q'][:,[0,1,2]],h['Q'][:,[0,2,3]]]; W=diffuse(W,F,14,.5); free=st(2.,7.,dd)
    # the pouch hangs from the shoulders as one piece
    m=W[:,ARM].sum(1); W[:,ARM]*=(1-.6*free)[:,None]; W[:,ix('upperChest')]+=m*.6*free
    # neck line: exactly as the shell below it
    j=np.arange(len(X))%h['n']; d_,i=cKDTree(Xn).query(X); k=st(2.6,.3,d_)*(j<4); W=W*(1-k[:,None])+Wn[i]*k[:,None]; W=norm(W); b=np.isnan(W).any(1); W[b]=0; W[b,ix('upperChest')]=1; return W
def underwear(g):
    """weights came along from the source bones; twist helpers are added here"""
    return norm(own(g['W'],g['V']))
def trimw(t): return norm(own(t['W'],t['V']))
if __name__=='__main__':
    o=pickle.load(open('hoodie3.pkl','rb')); W1=hoodie(o); X=o['X2'][:o['n1']]; WH=hood(o,W1,X); print('hoodie weights',W1.shape,'max influences',(W1>.004).sum(1).max(),'hood',(WH>.004).sum(1).max())
    out=dict(shell=W1,hood=WH)
    for n in ('shorts','panty','bra'): g=pickle.load(open(n+'.pkl','rb')); out[n]=dict(W=underwear(g),trims=[trimw(t) for t in g['trims']],straps=[trimw(t) for t in g.get('straps',[])]); print(n,(out[n]['W']>.004).sum(1).max())
    pickle.dump(out,open('clothw.pkl','wb'))
    # bare collection for motion work
    Q1=o['H']['Q1']; T=tris(X,Q1); M=dict(body=dict(V=BV,T=tris(BV,G['Q']),W=BW),hoodie=dict(V=X,T=T,W=W1,isl=np.zeros(len(X)))); g=pickle.load(open('shorts.pkl','rb')); M['shorts']=dict(V=g['V'],T=g['F'],W=out['shorts']['W']); h=o['hood']; M['hood']=dict(V=h['V'],T=tris(h['V'],h['Q']),W=WH); pickle.dump(M,open('../data/meshes.pkl','wb'))
