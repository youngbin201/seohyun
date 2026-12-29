"""front outline of the lower face: the jaw follows the line of the drawing (measured on its skin edge every 2 mm, mean of both sides) from the cheek to the pointed chin; works on skin3.pkl after chinfix.py"""
import pickle,numpy as np; from sculpt import st; from facerig2 import limit_op; from mesh2 import cc,tris; from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter1d as gf; from scipy.interpolate import PchipInterpolator as PC; from sculpt import umbrella,fair
DRAWN=[(135.38,0),(135.4,.25),(135.6,.85),(135.8,1.27),(136.0,1.65),(136.2,2.04),(136.4,2.40),(136.6,2.77),(136.8,3.13),(137.0,3.47),(137.2,3.77),(137.4,4.06),(137.6,4.32),(137.8,4.58),(138.0,4.81),(138.2,5.02),(138.4,5.22),(138.6,5.40),(138.8,5.56),(139.0,5.71),(139.2,5.84),(139.4,5.96),(139.6,6.06),(139.8,6.16),(140.0,6.24),(140.2,6.32),(140.4,6.40),(140.6,6.47),(140.8,6.54)]
def outline(V,F,ear=None,ys=None):
    """half width of the front of the head on every height, seen from the front"""
    out=[]; z=V[:,2]
    for y in ys:
        s=V[:,1]-y; o=0; lim=np.interp(y,[136.6,138.5],[3.2,-1.])
        for a,c in ((0,1),(1,2),(2,0)):
            p,q=F[:,a],F[:,c]; k=(s[p]*s[q]<=0)&(s[p]!=s[q])&(z[p]>lim)&(z[q]>lim)&(V[p,0]>0)
            if ear is not None: k&=~ear[p]&~ear[q]
            t=s[p[k]]/(s[p[k]]-s[q[k]]); x=V[p[k],0]+(V[q[k],0]-V[p[k],0])*t; o=max(o,x.max()) if len(x) else o
        out.append(o)
    return np.array(out)
def back(y,z):
    """only the part of the jaw that makes the front outline is touched: 0 behind it, so that the edge below the ear stays as it is"""
    b=np.interp(y,[136.,137.,138.,139.,140.,141.],[3.0,2.4,1.9,1.5,.8,0.]); return st(b,b+1.5,z)
def run(n=18,show=True):
    G=pickle.load(open('skin3.pkl','rb')); assert G.get('chin') and 'jaw' not in G,'needs chinfix once, jawfix not yet'; X,Q=G['X'].copy(),G['Q']; X0=X.copy(); M=cKDTree(X).query(X*[-1,1,1])[1]; L=limit_op(len(X),Q); A,q2=cc(len(X),Q); B,q3=cc(A.shape[0],q2); F=tris(B@(A@X),q3); V=B@(A@X); q=V[F][:,:,1]; F=F[(q.min(1)>133)&(q.max(1)<142)]; u=np.unique(F); BA=(B@A).tocsr()[u]; F=np.searchsorted(u,F); D=np.array(DRAWN); yy=np.r_[np.arange(135.38,135.62,.005),np.arange(135.62,140.81,.02)]; T=np.c_[np.where(yy<135.6,np.sqrt(np.maximum(3.2*(yy-135.38),0)),PC(D[:,0],D[:,1])(yy)),yy]; TT=cKDTree(T); ys=np.r_[np.arange(135.3,135.7,.015),np.arange(135.7,140.81,.04)]
    earv=(BA@G['ear'])>.05 if 'ear' in G else None
    H=pickle.load(open('h2.pkl','rb'))['H']; lip=G['mp'][H.mouth1]; U=umbrella(len(X),Q); T1=tris(X,Q); T1=T1[(X[T1][:,:,1].min(1)>131)]
    def calm(X,C,ell):
        """no small dents along the jaw"""
        x,y,z=abs(X[:,0]),X[:,1],X[:,2]; dd,_=cKDTree(C).query(np.c_[x,y]); w=st(2.0,.7,dd)*back(y,z)*st(141.,139.8,y)*st(133.6,134.6,y)*st(.35,1.2,cKDTree(X[lip]).query(X)[0]); k=np.unique(T1); m=np.full(len(X),-1); m[k]=np.arange(len(k)); Y=X.copy(); w=w*(.25+.75*st(.3,1.7,x)); mid=np.where((x<1e-6)&(m>=0))[0]; Y[k]=fair(X[k],m[T1],ell*w[k],np.unique(np.r_[m[lip],m[mid]])); return Y      # the middle line keeps its profile
    for it in range(n):
        V=BA@X; h=outline(V,F,earv,ys); k=h>0; C=np.c_[h[k],ys[k]]; lowest=V[(V[:,1]>133)&(V[:,2]>4.5)&(abs(V[:,0])<.3)][:,1].min(); C=np.r_[[[0,lowest]],C]; d,i=TT.query(C); v=T[i]-C; v[0]=[0,T[0,1]-lowest]; v=gf(v,1.5,axis=0,mode='nearest'); 
        if show and it in(0,3,6,9,n-1): e=np.interp(D[1:,0],ys[k],h[k])-D[1:,1]; print(it,'width error mm',(e*10).round(1)[::3].tolist(),'worst',abs(e*10).max().round(2),'lowest',lowest.round(3))
        x,y,z=abs(X[:,0]),X[:,1],X[:,2]; near=np.where((y>133.5)&(y<141.6)&(z>-1.))[0]; dd,j=cKDTree(C).query(np.c_[x,y][near]); w=np.exp(-(dd/1.05)**2)*back(y[near],z[near])*st(141.2,140.2,y[near])
        dx=np.zeros_like(X); dx[near,0]=np.sign(X[near,0])*v[j,0]*w*np.clip(x[near]/.35,0,1); dx[near,1]=v[j,1]*w; 
        for _ in range(4): dx=.5*dx+.5*(U@dx)
        X=X+dx
        if it in (2,5,8): X=calm(X,C,(.75,.60,.45)[it//3])
        X=.5*(X+X[M]*[-1,1,1])
    G['X']=X; G['jaw']=True; print('moved',(np.linalg.norm(X-X0,axis=1)>.01).sum(),'points by up to',np.linalg.norm(X-X0,axis=1).max().round(2),'cm'); return G
if __name__=='__main__': pickle.dump(run(),open('skin3.pkl','wb'))
