"""head, second pass: works on the once refined cage, all target lines traced from the concept in body centimetres"""
from headA import HeadCage,loops_of,split_eye,arcs,eye_z,polyl,at
from bodyC import *; from sculpt import *
from scipy.interpolate import PchipInterpolator as PC, CubicSpline as CS
EYE_UP=[(2.12,144.52),(2.28,144.86),(2.60,145.17),(3.10,145.41),(3.60,145.53),(4.10,145.57),(4.60,145.55),(5.10,145.47),(5.60,145.32),(6.00,145.12),(6.30,144.74)]
EYE_LO=[(2.12,144.52),(2.30,144.20),(2.52,143.87),(2.82,143.56),(3.18,143.30),(3.58,143.11),(4.03,143.03),(4.50,143.09),(5.00,143.25),(5.40,143.46),(5.75,143.72),(6.06,144.10),(6.30,144.74)]
MOUTH=[(0,138.81),(.45,138.78),(.92,138.715),(1.30,138.79),(1.56,138.92)]
HALF=[(135.35,.45),(135.65,1.05),(136.1,2.05),(136.62,3.02),(137.25,4.05),(138.05,5.02),(138.7,5.6),(139.25,5.97),(140.25,6.47),(141.4,6.85),(142.4,7.03),(143.5,7.25),(145,7.62),(146.5,8.08),(148,8.52),(150,8.92)]
UPPER=[(151.6,9.48),(150.4,9.58),(149.2,9.55),(148.0,9.38),(147.0,9.12),(146.0,8.85),(145.2,8.69),(144.4,8.62),(143.5,8.67),(142.6,8.82),(141.8,9.01),(141.2,9.15),(140.7,9.25),(140.3,9.27),(139.9,9.25),(139.6,9.25),(139.35,9.24),(139.12,9.15),(138.95,8.98),(138.83,8.75)]
LOWER=[(138.79,8.73),(138.70,8.80),(138.53,8.83),(138.30,8.78),(138.02,8.62),(137.70,8.39),(137.35,8.15),(137.0,8.00),(136.6,7.87),(136.2,7.72),(135.86,7.49),(135.56,7.11),(135.37,6.58),(135.30,6.02),(135.37,5.35),(135.6,4.65),(135.92,3.95),(136.12,3.42),(136.05,2.98),(135.55,2.66),(134.6,2.42)]
def lower_warp(X):
    """whole lower face sits further back: smooth depth change, strongest on the middle, none at the outline"""
    x,y,z=X.T; g=PC([0,1,2,3,4,5,6,7],[1,.98,.86,.68,.48,.27,.08,0])(np.clip(abs(x),0,7)); d=PC([134.8,135.4,136,137,138.3,139.2,140.2,141.2,142.2],[-.30,-.46,-.40,-.37,-.36,-.36,-.24,-.07,0])(np.clip(y,134.8,142.2)); w=st(2.2,5.2,z)
    m=-.22*np.exp(-((abs(x)-2.35)/.95)**2-((y-138.7)/1.25)**2) # the mouth stands out of the cheeks as a soft mound
    return X+np.c_[0*x,0*x,(g*d+m)*w]
def chain(H,X0,top):
    """middle line from the forehead to the upper lip, and from the lower lip to the throat, as vertex lists (level 1)"""
    F=H.F1; m=np.where(abs(X0[:,0])<1e-6)[0]; ms=set(m.tolist()); e=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1),axis=0); adj={v:[] for v in m}
    for a,b in e:
        if a in ms and b in ms: adj[a].append(b); adj[b].append(a)
    s=[v for v in m if X0[v,2]>0 and X0[v,1]>150]; s=max(s,key=lambda v:X0[v,1]); out=[]
    def walk(s,d):
        o=[s]; cur=s; prev=-1
        while True:
            nx=[v for v in adj[cur] if v!=prev and v not in o]
            if not nx: return o
            if prev==-1: nx=sorted(nx,key=lambda v:d*X0[v,1]-.0*X0[v,2])
            prev,cur=cur,nx[0]; o.append(cur)
    # start from the lips: two boundary points on the middle line
    lp=[v for v in H.mouth1 if v in ms]; up,lo=sorted(lp,key=lambda v:-X0[v,1]); a=walk(up,-1); b=walk(lo,1); a=a[::-1]; return np.array(a),np.array(b)
def frac(P): t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; return t
def along(P,marksP,T,marksT,n=1):
    """P: chain points (y,z), T: target polyline; marks: indices that belong together; arc length between marks is kept in proportion"""
    tP=frac(P); s=CS(frac(np.array(T,float)),np.array(T,float)); tT=frac(np.array(T,float)); u=np.interp(tP,tP[marksP],tT[marksT]); return s(u)
def nose(x,y):
    """small nose: straight, slightly hollow bridge from the eyes, tip at 141.8, underside running back to the lip"""
    y=np.clip(y,140.1,146.2); p=PC([140.1,140.5,140.9,141.25,141.55,141.82,142.1,142.6,143.5,144.4,145.4,146.2],[0,.12,.40,.74,1.04,1.24,1.18,.87,.44,.17,.04,0.])(y); w=PC([140.1,140.9,141.8,142.6,144,146.2],[.62,.68,.69,.63,.66,.8])(y); t=abs(x)/w; return p*np.exp(-1.1*t**2.1)
def ears(H,X):
    """ears: smaller and closer to the head, scaled about their root"""
    x,y,z=X.T; s=np.sign(x); pv=np.array([7.75,143.35,.35]); q=np.c_[abs(x),y,z]; r=(q-pv)*[.72,.77,.80]+pv+np.array([-.05,.05,-.1]); a=q+(r-q)*H.ear[:,None]; a[:,0]*=np.where(s==0,1,s); a[abs(x)<1e-9,0]=0; return a
def prep(H):
    n1=H.M1.shape[0]; H.n1=n1; H.X1=H.M1@H.P; H.F1=tris(H.X1,H.Q1); H.L1=umbrella(n1,H.Q1); d,H.m1=cKDTree(H.X1).query(H.X1*[-1,1,1]); assert d.max()<1e-6
    for l in loops_of(H.F1,n1):
        c=H.X1[l].mean(0)
        if c[1]<134: H.neck1=l
        elif abs(c[0])<.5: H.mouth1=l
        elif c[0]>0: H.eyeL1=l
        else: H.eyeR1=l
    # ear region: how far every vertex stands off the smooth head surface that would be there without the ear
    x,y,z=H.X1.T; ax_=abs(x); inn=(ax_>5.2)&(np.hypot((y-143.75)/4.3,(z+.9)/3.9)<1); shell=fill(H.X1,H.L1,inn); H.shell=shell; d=np.linalg.norm(H.X1-shell,axis=1); w=st(.05,.55,d)*inn
    for i in range(3): w=np.maximum(H.L1@w,w*(d>.5)) if i<2 else H.L1@w
    H.ear=np.clip(w,0,1); H.eard=d; return H
def shape_head(H):
    X=H.X1.copy(); F=H.F1; m=H.m1; sym=lambda A:.5*(A+A[m]*[-1,1,1])
    # outline
    y=X[:,1]; ys=np.arange(135.4,150.1,.4); hw=[]
    P=X; noear=(H.eard<.12)
    for yy in ys:
        s=P[:,1]-yy; o=0
        for a,c in ((0,1),(1,2),(2,0)):
            p,q=F[:,a],F[:,c]; k=(s[p]*s[q]<=0)&(s[p]!=s[q])&noear[p]&noear[q]&(P[p,2]>-1.5)&(P[p,2]>2.9*(yy<136.4)); t=s[p[k]]/(s[p[k]]-s[q[k]]); xx=P[p[k],0]+(P[q[k],0]-P[p[k],0])*t; o=max(o,xx.max()) if len(xx) else o
        hw.append(o)
    hw=np.array(hw); H.hw0=np.c_[ys,hw]; r=PC(*np.array(HALF).T)(ys)/hw; r=np.clip(np.convolve(np.pad(r,2,'edge'),np.ones(5)/5,'valid'),.86,1.12); front=st(-3.6,2.0,X[:,2])*st(133.6,135.2,y+.12*np.maximum(X[:,2],0)); X[:,0]*=1+(np.interp(y,np.r_[134.6,ys,154],np.r_[1,r,1])-1)*front
    X[:,1]-=.9*st(147,159.5,y); X=ears(H,X)
    r=np.sqrt((X[:,0]/1.5)**2+((X[:,1]-141.4)/1.75)**2); X=sym(dome(X,F,(r<1)&(X[:,2]>7.5))); X=lower_warp(X)
    # target lines
    K=[];V=[]; fx=np.zeros(len(X),bool)
    for l,sg in ((H.eyeL1,1),(H.eyeR1,-1)):
        a,b=split_eye(H.X1,l)
        for q,c in ((a,EYE_UP),(b,EYE_LO)): p=at(c,arcs(H.X1[q])); z=eye_z(H.X1,l,p); K.append(q); V.append(np.c_[p[:,0]*sg,p[:,1],z]-X[q])
    a,b=chain(H,H.X1,0); a=a[(X[a,1]<151.5)&(X[a,2]>5)]; pa,pb=X[a][:,1:],X[b][:,1:]
    near=lambda P,y,z:int(np.argmin((P[:,0]-y)**2+(P[:,1]-z)**2)); hi=lambda P,lo,up,f:(lambda k:k[f(P[k,1])])(np.where((P[:,0]>lo)&(P[:,0]<up))[0])
    F0=0; Nn=hi(pa,143,147,np.argmin); U=hi(pa,138.6,139.4,np.argmax); T=np.array(UPPER,float); s0=np.argmin(abs(T[:,0]-pa[0,0])); T=np.r_[[pa[0]],T[T[:,0]<pa[0,0]-.35]]; tN=int(np.argmin(np.where(T[:,0]>143,T[:,1],99))); tU=int(np.argmax(np.where((T[:,0]<140)&(T[:,0]>139),T[:,1],-9)))
    ga=along(pa,[F0,Nn,U,len(pa)-1],T,[0,tN,tU,len(T)-1]); L_=hi(pb,137.6,138.45,np.argmax); Mm=hi(pb,136.8,137.7,np.argmin) if ((pb[:,0]>136.8)&(pb[:,0]<137.7)).any() else L_+2; B_=int(np.argmin(np.where(pb[:,1]>6.5,pb[:,0],999))); Th=int(np.argmax(np.where((pb[:,1]<4.8),pb[:,0],-999))); T2=np.array(LOWER,float); e=np.argmin(abs(pb[:,0]-134.6)+99*(pb[:,1]>4)); pb=pb[:e+1]; b=b[:e+1]; T2[-1]=pb[-1]
    gb=along(pb,[0,L_,B_,Th,len(pb)-1],T2,[0,2,13,17,len(T2)-1]); H.mid=(a,b); H.lm=dict(Nn=pa[Nn],U=pa[U],L=pb[L_],B=pb[B_],Th=pb[Th])
    for q,g,p in ((a,ga,pa),(b,gb,pb)): K.append(q[:]); V.append(np.c_[0*g[:,0],g-p])
    # mouth
    l=H.mouth1; p=X[l]; xs=abs(p[:,0])/abs(p[:,0]).max(); mo=polyl(MOUTH); tx=xs*1.56; ty=np.interp(tx,mo[:,0],mo[:,1]); i0,i1=sorted((np.argmin(p[:,0]),np.argmax(p[:,0]))); hi_=np.zeros(len(l),bool); hi_[i0:i1+1]=True; hi_=hi_ if p[hi_,1].mean()>p[~hi_,1].mean() else ~hi_; gap=np.where(hi_,.02,-.02)*(1-xs**4)
    # face surface depth at the corners, from the surface around the lips
    ring=np.where((np.hypot(X[:,0]/2.6,(X[:,1]-138.7)/1.5)<1)&(np.hypot(X[:,0]/1.7,(X[:,1]-138.7)/.62)>1)&(X[:,2]>6.5))[0]; f=lambda x,y:np.stack([np.ones_like(x),x*x,y-138.8,(y-138.8)**2,x**4],1); c=np.linalg.lstsq(f(X[ring,0],X[ring,1]),X[ring,2],rcond=None)[0]; zc=(f(np.array([1.6]),np.array([138.92]))@c)[0]; H.zc=zc
    zc=8.40; zt=8.74+(zc-.03-8.74)*(tx/1.56)**2; K.append(l); V.append(np.c_[np.sign(p[:,0])*tx,ty+gap,zt]-p)
    al=np.concatenate(K); fix=np.where((X[:,2]<1.2)|(X[:,1]>152.5)|(X[:,1]<133.6))[0]; fix=np.setdiff1d(fix,al); K.append(fix); V.append(np.zeros((len(fix),3)))
    K=np.concatenate(K); V=np.concatenate(V); K,ix=np.unique(K,return_index=True); V=V[ix]; H.pull=Pull(X,F,K); H.K=K; X=sym(X+H.pull(V)); X[abs(H.X1[:,0])<1e-6,0]=0
    # fairing: no small dents between the features
    for it in range(2):
        x,y,z=X.T; reg=st(.5,2.2,z)*(1-np.clip(H.ear*3,0,1))*st(151.5,150,y)*st(134.6,135.6,y+.25*np.maximum(z-5,0)); e_=np.hypot(x/1.42,(y-138.74)/.62); dl=np.min(np.stack([np.linalg.norm(X-X[v],axis=1) for v in np.r_[H.eyeL1,H.eyeR1]]),axis=0); dm=np.min(np.stack([np.linalg.norm(X-X[v],axis=1) for v in H.mouth1]),axis=0); eye=st(.05,.9,dl); chin=st(137.6,136.0,y)*st(3.4,1.6,abs(x))
        ell=reg*eye*(.62-.14*chin)*(.34+.66*st(.9,1.8,e_))*st(.0,.30,dm); X=sym(fair(X,F,ell,np.r_[H.eyeL1,H.eyeR1,H.mouth1,H.neck1]))
    from t24 import half
    V=H.M2@X; ok=(H.M2@H.eard)<.12; ys=np.arange(136.1,150.1,.5); r=PC(*np.array(HALF).T)(ys)/np.array([half(V,q,H.F,ok) for q in ys]); r=np.clip(np.convolve(np.pad(r,2,'edge'),np.ones(5)/5,'valid'),.93,1.07); y=X[:,1]; X[:,0]*=1+(np.interp(y,np.r_[134.8,ys,153],np.r_[1,r,1])-1)*st(-3.6,2.0,X[:,2])*st(2.2,4.2,abs(X[:,0]))*(1-H.ear); H.lastr=r
    H.base_no_nose=X.copy(); X[:,2]+=nose(X[:,0],X[:,1])*st(6.5,7.5,X[:,2]); return X
def views(H,X2,out,extra=(),c=(0,146.6,1),span=28,cols=4,vs=((0,0),(35,0),(90,0),(30,-25),(20,0),(55,0),(0,-30),(0,30))):
    from rast import sheet
    k=[dict(V=X2,F=H.F,N=normals(X2,H.F),color=(.97,.86,.79)),*extra]; sheet([render(k,a,e,center=c,span=span,size=(560,560),persp=.004) for a,e in vs],cols,S+out)
if __name__=='__main__':
    B=base(); H=prep(HeadCage(B)); X=shape_head(H); print('level1',H.n1,len(H.F1),'landmarks',{k:v.round(2).tolist() for k,v in H.lm.items()},'zc',round(H.zc,2)); print('half width',H.hw0[::4].round(2).tolist()); X2=H.M2@X; H.pull=None; pickle.dump(dict(H=H,X=X,X2=X2),open('h2.pkl','wb')); views(H,X2,'h1.png')
