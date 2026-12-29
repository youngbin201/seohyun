"""head: the base head is refined twice and pulled onto the lines traced from the concept (centimetres, body space)"""
from bodyC import *; from sculpt import *
from scipy.interpolate import PchipInterpolator as PC, CubicSpline as CS
# ---- traced from the concept (both eyes averaged, x = distance from the middle)
EYE_UP=[(2.25,144.40),(2.38,144.70),(2.62,144.96),(3.08,145.17),(3.60,145.27),(4.10,145.31),(4.60,145.29),(5.12,145.22),(5.64,145.09),(6.05,144.92),(6.25,144.70)]
EYE_LO=[(2.25,144.40),(2.30,144.08),(2.58,143.68),(3.08,143.35),(3.60,143.15),(4.10,143.08),(4.62,143.18),(5.12,143.48),(5.60,143.87),(6.00,144.30),(6.25,144.70)]
MOUTH=[(0,138.82),(.50,138.75),(.93,138.70),(1.30,138.78),(1.56,138.92)]
JAWX=[(134,1),(135.4,.99),(136.2,.965),(137,.97),(137.8,.965),(138.6,.945),(139.4,.93),(140.2,.925),(141,.93),(142,.95),(143.4,.972),(145,.99),(146.6,1.),(170,1.)]
MIDZ=[(152,9.60),(150.6,9.66),(149,9.55),(147.6,9.24),(146.4,8.93),(145.4,8.72),(144.4,8.66),(143.5,8.82),(142.8,9.14),(142.2,9.56),(141.75,9.90),(141.45,9.99),(141.15,9.86),(140.85,9.58),(140.5,9.40),(140.0,9.36),(139.5,9.42),(139.15,9.40),(138.95,9.24),(138.82,9.02),(138.66,9.10),(138.4,9.18),(138.1,9.08),(137.6,8.78),(137.1,8.62),(136.6,8.66),(136.1,8.62),(135.7,8.32),(135.42,7.75),(135.30,7.0)]
def polyl(c,n=400):
    c=np.array(c,float); t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; s=CS(t/t[-1],c); return s(np.linspace(0,1,n))
def at(c,t):
    p=polyl(c); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; l/=l[-1]; return np.stack([np.interp(t,l,p[:,k]) for k in range(2)],1)
def loops_of(F,n):
    e=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); ue,c=np.unique(e,axis=0,return_counts=True); bd=ue[c==1]; adj={}
    for a,b in bd: adj.setdefault(a,[]).append(b); adj.setdefault(b,[]).append(a)
    seen=set(); out=[]
    for s in adj:
        if s in seen: continue
        o=[s]; prev=-1; cur=s; seen.add(s)
        while True:
            nx=[v for v in adj[cur] if v!=prev and v not in seen]
            if not nx: break
            prev,cur=cur,nx[0]; seen.add(cur); o.append(cur)
        out.append(np.array(o))
    return out
class HeadCage:
    """the part of the symmetric cage above the middle of the neck"""
    def __init__(s,B,cut=132.2):
        P,Q=B['P'],B['Q']; W=grp(B,'C_Head','C_Neck'); c=np.array([P[q[q>=0]].mean(0) for q in Q]); k=(c[:,1]>cut)&(abs(c[:,0])<12.5)&(np.array([W[q[q>=0]].mean() for q in Q])>.5); q=Q[k]; u=np.unique(q[q>=0]); ix=np.full(len(P),-1); ix[u]=np.arange(len(u)); s.u=u; s.Q=np.where(q>=0,ix[np.maximum(q,0)],-1); s.P=P[u]; s.T=B['T'][:,u]; s.W=B['W'][u]; s.kept=k; s.bn=B['bn']; s.tn=B['tn']
        s.M1,s.Q1=cc(len(u),s.Q); s.M2,s.Q2=cc(s.M1.shape[0],s.Q1); s.M=(s.M2@s.M1).tocsr(); s.X0=s.M@s.P; s.F=tris(s.X0,s.Q2); s.n=len(s.X0); s.L=umbrella(s.n,s.Q2); d,s.m=cKDTree(s.X0).query(s.X0*[-1,1,1]); assert d.max()<1e-6,(d.max()); lp=loops_of(s.F,s.n); s.lp=lp
        for l in lp:
            c=s.X0[l].mean(0)
            if c[1]<134: s.neck=l
            elif abs(c[0])<.5: s.mouth=l
            elif c[0]>0: s.eyeL=l
            else: s.eyeR=l
def split_eye(X,l):
    """order a loop from the inner corner over the top to the outer corner, and along the bottom"""
    p=X[l]; i=np.argmin(np.hypot(abs(p[:,0])-2.68,p[:,1]-144.35)); o=np.argmin(np.hypot(abs(p[:,0])-6.33,p[:,1]-144.52)); l=np.roll(l,-i); o=(o-i)%len(l); a,b=l[:o+1],np.r_[l[o:],l[0]][::-1]
    return (a,b) if X[a,1].mean()>X[b,1].mean() else (b,a)
def arcs(P): t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[:,:2],axis=0),axis=1))]; return t/t[-1]
def eye_z(X0,l,xy):
    """depth of the lid line at a new place: smooth fit through the base's own lid line"""
    p=X0[l]; f=lambda x,y:np.stack([np.ones_like(x),x,x*x,y-144.4,(y-144.4)*(x-4.3),(y-144.4)**2],1); c=np.linalg.lstsq(f(abs(p[:,0]),p[:,1]),p[:,2],rcond=None)[0]; return f(abs(xy[:,0]),xy[:,1])@c
MIDB=[(152,9.60),(150.6,9.66),(149,9.55),(147.6,9.26),(146.4,8.98),(145.4,8.80),(144.4,8.72),(143.5,8.76),(142.6,8.90),(141.8,9.06),(141.0,9.22),(140.4,9.32),(139.8,9.40),(139.3,9.42),(139.0,9.30),(138.82,9.04),(138.62,9.12),(138.35,9.18),(138.05,9.08),(137.6,8.80),(137.1,8.66),(136.6,8.68),(136.1,8.60),(135.7,8.26),(135.42,7.65),(135.30,6.9)]
def nose(x,y):
    """height of the small nose over the face: long flat bridge, round tip, short underside"""
    p=PC([139.9,140.55,140.95,141.3,141.62,142.0,142.6,143.4,144.4,145.6],[0,.10,.42,.86,1.02,.90,.60,.30,.10,0.])(np.clip(y,139.9,145.6)); w=PC([139.9,140.8,141.5,142.5,144,145.6],[.62,.60,.62,.60,.62,.7])(np.clip(y,139.9,145.6)); t=abs(x)/w; return p*np.exp(-.5*(t**1.9)*1.15)
def shape_head(H,show=False):
    X=H.X0.copy(); F=H.F; n=H.n; y=X[:,1]
    # 1 outline: jaw and cheeks as in the concept
    front=st(-3.5,1.5,X[:,2])*st(133.6,135.2,y+.12*np.maximum(X[:,2],0)); X[:,0]*=1+(PC(*np.array(JAWX).T)(y)-1)*front
    # 2 crown a little lower, room for the hair; ears smaller and closer
    X[:,1]-=.9*st(147,159.5,y)
    # 3 the base's pointed nose goes
    r=np.sqrt((X[:,0]/1.5)**2+((X[:,1]-141.4)/1.75)**2); X=dome(X,F,(r<1)&(X[:,2]>7.5)); X=.5*(X+X[H.m]*[-1,1,1])
    # 4 eyelids, lips and the middle line go to their traced places, everything between follows smoothly
    K=[];V=[]
    for l,sg in ((H.eyeL,1),(H.eyeR,-1)):
        a,b=split_eye(H.X0,l)
        for q,c in ((a,EYE_UP),(b,EYE_LO)): p=at(c,arcs(H.X0[q])); z=eye_z(H.X0,l,p); K.append(q); V.append(np.c_[p[:,0]*sg,p[:,1],z]-X[q])
    l=H.mouth; p=H.X0[l]; up=p[:,1]>138.42+0*p[:,1]; xs=abs(p[:,0])/abs(p[:,0]).max(); mo=polyl(MOUTH); tx=xs*1.56; ty=np.interp(tx,mo[:,0],mo[:,1]); half=np.r_[True,np.zeros(len(l)-1,bool)]
    i0=np.argmin(p[:,0]); i1=np.argmax(p[:,0]); hi=np.zeros(len(l),bool); a_,b_=sorted((i0,i1)); hi[a_:b_+1]=True; hi=hi if p[hi,1].mean()>p[~hi,1].mean() else ~hi; gap=np.where(hi,.012,-.012)*(1-xs**4); K.append(l); V.append(np.c_[np.sign(p[:,0])*tx,ty+gap,9.04-.10*tx**2-.035*tx**4+np.where(hi,.03,-.0)]-X[l])
    mid=np.where((abs(X[:,0])<1e-6)&(X[:,2]>6.2)&(X[:,1]>135.25)&(X[:,1]<152))[0]; mid=np.setdiff1d(mid,l); z=PC(*np.array(MIDB)[::-1].T)(np.clip(X[mid,1],135.3,152)); K.append(mid); V.append(np.c_[0*z,0*z,z-X[mid,2]])
    fix=np.where((X[:,2]<1.5)|(X[:,1]>152)|(X[:,1]<134.6))[0]; fix=np.setdiff1d(fix,np.concatenate(K)); K.append(fix); V.append(np.zeros((len(fix),3)))
    K=np.concatenate(K); V=np.concatenate(V); K,ix=np.unique(K,return_index=True); V=V[ix]; X=X+Pull(X,F,K)(V); X=.5*(X+X[H.m]*[-1,1,1])
    # 5 the new nose
    X[:,2]+=nose(X[:,0],X[:,1])*st(6.5,7.5,X[:,2]); return X
if __name__=='__main__':
    B=base(); H=HeadCage(B); print('cage',len(H.P),'level2',H.n,len(H.F),[len(l) for l in H.lp]); X=shape_head(H); pickle.dump(dict(H=H,X=X),open('h1.pkl','wb')); from rast import sheet
    ims=[]
    for V in (H.X0,X): k=[dict(V=V,F=H.F,N=normals(V,H.F),color=(.97,.86,.79))]; ims+=[render(k,a,e,center=(0,146,1),span=30,size=(560,560),persp=.004) for a,e in ((0,0),(35,0),(90,0),(30,-25),(20,0),(55,0),(0,-30),(0,30))]
    sheet(ims[8:],4,S+'h1.png')
