"""collar bones, throat pit and neck tendons: ONE course for shape, normals and paint (cm, A-pose).
CLA is the drawn line of the collar bone seen from the front: the bone swells right under it, the hollow lies right above it"""
import tools, numpy as np
from mesh2 import *
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator as PCH, UnivariateSpline
from sculpt import st
CLA=np.array([(1.25,128.85),(2.6,129.08),(4.2,129.42),(5.8,129.62),(7.6,129.52),(9.4,129.22),(11.0,128.75)])
SCM=np.array([(.62,129.75),(1.0,130.3),(1.62,131.6),(2.45,133.0),(3.35,134.4)])      # the tendon from the throat pit up the neck
def dense(X,Q,k=2):
    q=Q; V=X
    for _ in range(k): M,q=cc(len(V),q); V=M@V
    F=tris(V,q); return V,normals(V,F)
class Collar:
    def __init__(s,X,Q):
        V,N=dense(X,Q); k=(V[:,0]>-.3)&(V[:,1]>123)&(V[:,1]<137)&(N[:,2]>.02)&(V[:,2]>-6); P,n=V[k],N[k]; T=cKDTree(P[:,:2])
        def lift(c,cnt,lam):
            t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; t/=t[-1]; u=np.linspace(0,1,cnt); xy=np.stack([PCH(t,c[:,i])(u) for i in (0,1)],1); d,j=T.query(xy,k=8); z=np.array([P[a][:,2].max() if 0 else np.average(P[a][:,2],weights=1/np.maximum(b,.04)**2) for a,b in zip(j,d)]); z=UnivariateSpline(u,z,s=lam*cnt)(u); C=np.c_[xy,z]; g=np.gradient(C,axis=0); return C,g/np.linalg.norm(g,axis=1,keepdims=True),u
        s.C,s.g,s.u=lift(CLA,400,.012); s.K,s.kg,s.ku=lift(SCM,200,.004); s.tc=cKDTree(s.C); s.tk=cKDTree(s.K)
    def frame(s,P,N,C,g,u,T):
        """P,N on her left side: position along the course 0..1, height over it along the surface, distance beyond its ends"""
        d,j=T.query(P); e=P-C[j]; t=g[j]; up=np.cross(N,t); up/=np.maximum(np.linalg.norm(up,axis=1,keepdims=True),1e-6); up*=np.where(up[:,1:2]>=0,1,-1); return u[j],(e*up).sum(1),(e*t).sum(1),d
    def side(s,P,N): k=np.where(P[:,0]>=0,1,-1.)[:,None]*[1,0,0]+[0,1,1]; return P*k,N*k
    def height(s,P,N,amp=1.):
        """how far the skin rises over the smooth body (cm)"""
        P,N=s.side(P,N); out=np.zeros(len(P)); k=(P[:,1]>124)&(P[:,1]<136.5)&(P[:,0]<14.5)&(P[:,2]>-7)&(N[:,2]+.9*N[:,1]>-.15); p,n=P[k],N[k]
        if not k.any(): return out
        t,h,al,d=s.frame(p,n,s.C,s.g,s.u,s.tc); e=np.exp(-(np.maximum(abs(al)-.05,0)/.75)**2); f=lambda x,y:np.interp(t,x,y)
        bone=f([0,.06,.16,.35,.6,.82,1],[.40,.46,.40,.36,.32,.26,.08]); wide=f([0,.08,.25,.7,1],[.62,.62,.52,.62,.95]); hol=f([0,.1,.28,.5,.75,1],[.02,.16,.40,.42,.20,0]); sub=f([0,.12,.3,.6,.8,1],[.05,.12,.10,.16,.22,.0])
        a=e*(bone*np.exp(-((h+.50)/wide)**2)-hol*np.exp(-((h-.72)/.72)**2)*(h>-9)-sub*np.exp(-((h+2.1)/.95)**2))
        a-=.30*np.exp(-(p[:,0]/.62)**2-((p[:,1]-129.15)/.75)**2)     # throat pit
        t,h,al,d=s.frame(p,n,s.K,s.kg,s.ku,s.tk); e=np.exp(-(np.maximum(abs(al)-.05,0)/.8)**2); a+=e*np.interp(t,[0,.15,.5,1],[.10,.17,.13,.03])*np.exp(-(h_side(p,s.K,s.kg,n,s.tk)/.42)**2)
        out[k]=a*amp*st(4.6,3.2,np.minimum(d,99)*0+np.minimum(s.tc.query(p)[0],s.tk.query(p)[0])); return out
    def paint(s,P,N):
        """drawing on the same course: line (dark, over the bone), crest (light, on it), hollow and under (soft shade), tendon"""
        P,N=s.side(P,N); z=np.zeros(len(P)); o=dict(line=z.copy(),crest=z.copy(),hollow=z.copy(),under=z.copy(),tendon=z.copy()); k=(P[:,1]>124)&(P[:,1]<136.5)&(P[:,0]<14.5)&(P[:,2]>-7)&(N[:,2]+.9*N[:,1]>-.15); p,n=P[k],N[k]
        if not k.any(): return o
        t,h,al,d=s.frame(p,n,s.C,s.g,s.u,s.tc); e=np.exp(-(np.maximum(abs(al)-.02,0)/.22)**2); f=lambda x,y:np.interp(t,x,y)
        w=f([0,.05,.16,.34,.55,.72],[.05,.10,.15,.145,.09,.04]); o['line'][k]=e*np.exp(-(h/w)**2)*f([0,.05,.2,.4,.58,.74],[.35,.9,1.,.85,.40,0]); e2=np.exp(-(np.maximum(abs(al)-.05,0)/.6)**2)
        o['crest'][k]=e2*np.exp(-((h+.55)/.38)**2)*f([0,.06,.3,.6,.85,1],[.7,1.,.9,.6,.35,0]); o['hollow'][k]=e2*np.exp(-((h-.55)/np.where(h>.55,.85,.40))**2)*f([0,.1,.26,.45,.7,.9],[.25,.75,1.,.75,.3,0]); o['under'][k]=np.exp(-((p[:,0]-2.05)/1.25)**2-((p[:,1]-127.75)/.62)**2)*st(.35,1.0,p[:,0])
        t,h,al,d=s.frame(p,n,s.K,s.kg,s.ku,s.tk); e=np.exp(-(np.maximum(abs(al)-.02,0)/.2)**2); q=h_side(p,s.K,s.kg,n,s.tk); o['tendon'][k]=e*np.exp(-((q+.12)/np.interp(t,[0,.2,.6,1],[.06,.11,.09,.04]))**2)*np.interp(t,[0,.12,.4,.62],[.5,1.,.7,0]); return o
def h_side(p,C,g,n,T):
    """signed distance across a course that runs upwards (outside positive)"""
    d,j=T.query(p); e=p-C[j]; b=np.cross(n,g[j]); b/=np.maximum(np.linalg.norm(b,axis=1,keepdims=True),1e-6); b*=np.where(b[:,:1]>=0,1,-1); return (e*b).sum(1)
