"""expressions of the new face: lid and lip borders go to drawn curves, the skin follows; lashes, lines, eyes and the inside of the mouth ride along"""
from eyes import *; import pickle,scipy.sparse as sp
from mesh2 import cc
from scipy.spatial import cKDTree
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import gaussian_filter1d as gf
SG=np.array([-1,1,1.])
def limit_op(n,Q,up=2):
    M=None; q=Q; m=n
    for _ in range(up): A,q=cc(m,q); m=A.shape[0]; M=A if M is None else A@M
    return M.tocsr()[:n]
def load_head():
    H=pickle.load(open('h3.pkl','rb'))['H']; G=pickle.load(open('skin3.pkl','rb')); XS,Q,ix=G['X'],G['Q'],G['mp']; return H,XS[ix].copy(),ix,limit_op(len(XS),Q),XS,Q
arcf=lambda P:(lambda t:t/t[-1])(np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))])
def curve(c,t): c=np.array(c,float); s=arcf(c); p=(CS if len(c)>3 else PC)(s,c)(np.linspace(0,1,400)); l=arcf(p); return np.stack([np.interp(t,l,p[:,k]) for k in range(2)],1)
def both(c,t):
    """half curve (from the middle to the +x corner) -> whole border from the +x corner to the -x corner"""
    c=np.array(c,float); full=np.r_[c[::-1],c[1:]*[-1,1]]; return curve(full,t)
# ---- lips: (upper, lower) half curves in cm; T = how much of the base's own shapes goes in (cheeks, chin); push = lips forward
MO=dict(
 A=dict(u=[(0,139.30),(.50,139.28),(.95,139.10),(1.17,138.84),(1.22,138.62)],l=[(0,137.56),(.45,137.59),(.86,137.84),(1.13,138.24),(1.22,138.62)],T=dict(A=1.)),
 I=dict(u=[(0,138.98),(.6,138.97),(1.2,139.02),(1.55,139.05),(1.74,138.99)],l=[(0,138.38),(.6,138.41),(1.15,138.55),(1.55,138.80),(1.74,138.99)],T=dict(I=.9)),
 U=dict(u=[(0,139.02),(.22,138.99),(.41,138.87),(.50,138.71),(.52,138.60)],l=[(0,138.18),(.22,138.21),(.41,138.33),(.50,138.49),(.52,138.60)],T=dict(U=.95),push=.10),
 E=dict(u=[(0,139.13),(.55,139.12),(1.02,139.04),(1.33,138.90),(1.44,138.76)],l=[(0,137.98),(.5,138.01),(1.0,138.24),(1.32,138.55),(1.44,138.76)],T=dict(E=.95)),
 O=dict(u=[(0,139.18),(.34,139.13),(.62,138.93),(.76,138.66),(.79,138.45)],l=[(0,137.72),(.34,137.77),(.62,137.97),(.76,138.24),(.79,138.45)],T=dict(O=.85),push=.10),
 smile=dict(u=[(0,138.64),(.5,138.62),(1.0,138.71),(1.45,138.92),(1.80,139.20)],T=dict(Fun=.55)),
 laugh=dict(u=[(0,139.06),(.55,139.05),(1.1,139.11),(1.5,139.24),(1.76,139.38)],l=[(0,137.52),(.5,137.58),(1.0,137.90),(1.45,138.52),(1.68,139.05),(1.76,139.38)],T=dict(Joy=.72)),
 grin=dict(u=[(0,138.98),(.6,138.97),(1.2,139.05),(1.55,139.17),(1.80,139.31)],l=[(0,138.24),(.6,138.29),(1.15,138.55),(1.55,138.93),(1.80,139.31)],T=dict(Fun=.55,I=.35)),
 frown=dict(u=[(0,138.86),(.5,138.84),(.95,138.70),(1.36,138.44)],T=dict(Sorrow=.18)),
 pout=dict(u=[(0,138.82),(.2,138.86),(.45,138.80),(.74,138.64)],T=dict(U=.45),push=.12),
 cat=dict(u=[(0,138.96),(.30,138.70),(.72,138.52),(1.12,138.70),(1.42,139.06)],T=dict(Fun=.25)),
 shout=dict(u=[(0,139.46),(.5,139.45),(.98,139.30),(1.28,138.92),(1.36,138.42)],l=[(0,137.14),(.5,137.18),(.98,137.44),(1.28,137.92),(1.36,138.42)],T=dict(Surprised=.95)),
 oh=dict(u=[(0,138.98),(.19,138.95),(.34,138.82),(.42,138.62),(.43,138.52)],l=[(0,138.08),(.19,138.11),(.34,138.23),(.42,138.42),(.43,138.52)],T=dict(O=.35),push=.05),
 wavy=dict(u=[(0,138.74),(.34,138.86),(.66,138.90),(1.02,138.72),(1.30,138.68),(1.56,138.82)],T={}))
CL=dict(blink=[(2.12,144.22),(2.55,143.86),(3.15,143.58),(3.90,143.44),(4.60,143.45),(5.30,143.60),(5.90,143.83),(6.30,144.04)],
        happy=[(2.18,143.86),(2.66,144.42),(3.28,144.83),(4.00,145.01),(4.72,144.96),(5.36,144.68),(5.90,144.22),(6.28,143.70)])
bell=lambda u,c=.5,w=.5:np.clip(1-((u-c)/w)**2,0,1)
UX=lambda x:np.clip((x-2.12)/4.18,0,1)
EY=dict(   # up, lo: change of height along the eye (0 inner .. 1 outer corner); band / wedge: how the lash rides along
 wide=dict(up=lambda u:.50*np.sin(np.pi*u)**.75,lo=lambda u:-.13*np.sin(np.pi*u)),
 jito=dict(up=lambda u:-.50*np.sin(np.pi*u)**.55-.03,lo=lambda u:.07*np.sin(np.pi*u)-.03),
 angry=dict(up=lambda u:-.55*np.exp(-((u-.18)/.34)**2)*st(0,.10,u)-.04*u,lo=lambda u:.14*np.sin(np.pi*u)-.04*u),
 sad=dict(up=lambda u:.05*st(.45,.1,u)-.42*np.exp(-((u-.88)/.34)**2),lo=lambda u:.05*st(.45,.1,u)*0-.42*np.exp(-((u-1.)/.13)**2)+.02),
 squint=dict(up=lambda u:-.22*np.sin(np.pi*u),lo=lambda u:.50*np.sin(np.pi*u)**.8,cheek=.10))
class FaceRig2:
    def __init__(s):
        s.H,s.X,s.ix,s.L,s.XS,s.Q=load_head(); H=s.H; s.F=H.F1; s.Lh=s.L[s.ix][:,s.ix]; s.V=(s.L@s.XS)[s.ix]; s.T=np.stack([H.M1@t for t in H.T]); s.tn=[n.split('Fcl_')[-1] for n in H.tn]; s.fc=Face(H,s.V); s.n=len(s.X)
        s.up,s.lo=s.fc.up,s.fc.lo; l=H.mouth1; p=s.X[l]; i=np.argmax(p[:,0]); l=np.roll(l,-i); p=s.X[l]; j=np.argmin(p[:,0]); a,b=l[:j+1],np.r_[l[j:],l[0]][::-1]; s.mu,s.ml=(a,b) if s.X[a[1:-1],1].mean()>s.X[b[1:-1],1].mean() else (b,a)   # both from the +x corner to the -x corner
        X=s.X; x,y,z=X.T; s.dl=np.min(np.stack([np.linalg.norm(X-X[v],axis=1) for v in np.r_[s.up,s.lo]]),axis=0); near=(s.dl<3.4)&(x>.6)&(y>141.2)&(y<149.6)&(z>.5); s.K=np.unique(np.r_[np.where(~near)[0],s.up,s.lo]); s.pull=Pull(X,s.F,s.K); s.px=np.full(s.n,-1); s.px[s.K]=np.arange(len(s.K))
        s.dm=np.min(np.stack([np.linalg.norm(X-X[v],axis=1) for v in np.r_[s.mu,s.ml]]),axis=0); near=(s.dm<2.6)&(y<141.)&(y>135.8)&(z>3.); s.KM=np.unique(np.r_[np.where(~near)[0],s.mu,s.ml]); s.pullM=Pull(X,s.F,s.KM); s.pm=np.full(s.n,-1); s.pm[s.KM]=np.arange(len(s.KM))
        near=(s.dm<1.35)&(y<140.9)&(y>135.8)&(z>3.); s.KN=np.unique(np.r_[np.where(~near)[0],s.mu,s.ml]); s.pullN=Pull(X,s.F,s.KN); s.pn=np.full(s.n,-1); s.pn[s.KN]=np.arange(len(s.KN))
    def lids(s,k):
        X=s.X; V=np.zeros((len(s.K),3)); e=EY.get(k)
        for l,q in ((s.up,'up'),(s.lo,'lo')):
            p=X[l]; r=p.copy()
            if e: r[:,1]+=e[q](UX(p[:,0]))
            else:
                t=arcf(p[:,:2]) if 0 else UX(p[:,0]); c=np.array(CL[k]); g=curve(c,np.linspace(0,1,200)); u=UX(p[:,0]); u=(u-u[0])/(u[-1]-u[0]); xt=c[0,0]+(c[-1,0]-c[0,0])*u; r[:,0]=xt; r[:,1]=np.interp(xt,g[:,0],g[:,1])+(.006 if q=='up' else -.006)
            r[:,2]+=s.fc.lid(r[:,0],r[:,1])-s.fc.lid(p[:,0],p[:,1]); r[:,2]+=0 if e else .05*np.sin(np.pi*UX(p[:,0])); V[s.px[l]]=r-p
        D=s.pull(V); x,y=X[:,0],X[:,1]; lp=np.isin(np.arange(s.n),np.r_[s.up,s.lo])
        if not e: r=np.hypot((x-4.2)/2.5,(y-145.3)/1.6); D[:,2]+=.12*st(1.1,.2,r)*np.where(lp,0,st(0,.5,s.dl))   # the closed lid rounds over the eyeball
        ck=(e or {}).get('cheek',.16 if k=='happy' else 0.); g=np.exp(-((x-4.6)/1.6)**2-((y-141.9)/.85)**2)*np.where(lp,0,1)*st(0,.6,s.dl); D[:,2]+=ck*g; D[:,1]+=ck*1.2*g; return D
    def mirror(s,D): return D[s.H.m1]*SG
    def base(s,T):
        x,y=s.H.X1[:,0],s.H.X1[:,1]; k=1+.27*np.exp(-(np.maximum(abs(x)-1.23,0)/1.0)**2)*np.exp(-((y-138.6)/1.6)**2); D=np.zeros((s.n,3))
        for n,w in T.items(): D+=s.T[s.tn.index('MTH_'+n)]*np.c_[k,k*0+1,k*0+1]*w
        D=D*st(142.4,141.,s.X[:,1])[:,None]; return .5*(D+s.mirror(D))
    def lips(s,k):
        m=MO[k]; X=s.X; D=s.base(m['T']); V=np.zeros((len(s.KM),3)); zq=lambda x:8.74-.37*(np.abs(x)/1.56)**2; op='l' in m
        for l,c,sg in ((s.mu,m['u'],1),(s.ml,m.get('l',m['u']),-1)):
            p=X[l]; t=arcf(p[:,:2]); g=both(c,t); q=p+D[l]; r=np.c_[g,q[:,2]+zq(g[:,0])-zq(q[:,0])]; h=len(l)//2; dc=r[h,2]-zq(0); r[:,2]=zq(g[:,0])+dc*np.clip((g[:,1]-g[0,1])/(g[h,1]-g[0,1]+1e-6*sg),-.2,1.2)*(abs(g[h,1]-g[0,1])>.03)+m.get('push',0)   # opened lips lie on one smooth slope from the corners to the middle
            
            if not op: r[:,1]+=sg*.02*(1-abs(2*t-1)**4); r[:,2]=zq(g[:,0])+m.get('push',0)
            V[s.pm[l]]=r-q
        if not op: D=D+s.pullM(V); return .5*(D+s.mirror(D))
        W=D[s.KN].copy(); b=np.r_[s.mu,s.ml]; W[s.pn[b]]=(D[b]+V[s.pm[b]]); D=s.pullN(W); return s.sheet(.5*(D+s.mirror(D)))   # the skin between the border and the cheeks stretches evenly
    def sheet(s,D):
        """opened mouth: the skin next to the border lies on one smooth sheet spanned by the skin around it, so no pit is left at the corners"""
        Y=s.X+D; B=Y[np.r_[s.mu,s.ml[1:-1][::-1]]][:,:2]; e=np.roll(B,-1,0)-B; q=Y[:,None,:2]-B[None]; t=np.clip((q*e).sum(-1)/np.maximum((e*e).sum(-1),1e-9),0,1); d=np.linalg.norm(q-t[...,None]*e,axis=-1).min(1)
        N=normals(Y,s.F); k=(d<1.5)&(d>.45)&(Y[:,2]>3)&(Y[:,1]<140.9)&(N[:,2]>.15); f=RBFInterpolator(Y[k][:,:2],Y[k][:,2],kernel='thin_plate_spline',smoothing=.02); n=(d<.55)&(Y[:,2]>3); D=D.copy(); D[n,2]+=st(.55,.2,d[n])*(f(Y[n][:,:2])-Y[n,2]); return .5*(D+s.mirror(D))
    def limit(s,D): return s.Lh@D   # what the rendered points do
R_=None
def rig():
    global R_
    if R_ is None: R_=FaceRig2()
    return R_
if __name__=='__main__':
    import rast,paint; from rast import sheet; s=rig(); X=s.X; print('lid fit',round(s.fc.lidres,3),'mouth corners',X[s.mu[[0,-1]]].round(2).tolist(),'outside influence of the limit',abs(s.Lh.sum(1)-1).max()); ims=[]; C=paint.skin(s.V)/255
    for k in list(EY)+list(CL): L=s.lids(k); D=s.limit(L+s.mirror(L)); V=s.V+D; ims.append(rast.render([dict(V=V,F=s.F,N=normals(V,s.F),color=C)],0,0,center=(0,144.6,0),span=14,size=(520,360),mode='clay',bg=(.45,.18,.20))); cv2.putText(ims[-1],k,(8,30),0,.9,(0,0,0),2)
    for k in MO: D=s.limit(s.lips(k)); V=s.V+D; ims.append(rast.render([dict(V=V,F=s.F,N=normals(V,s.F),color=C)],0,0,center=(0,138.6,0),span=8,size=(520,360),mode='clay',bg=(.45,.18,.20))); cv2.putText(ims[-1],k,(8,30),0,.9,(0,0,0),2)
    sheet(ims,6,S+'m1.png')
