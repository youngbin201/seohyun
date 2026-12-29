"""one continuous skin: mannequin body + sculpted head on the shared once-refined cage"""
from headB import *; from bodyC import base
import pickle
def edge_list(Q):
    m=np.where(Q[:,3]<0,3,4); A=[];B=[]
    for k in range(4): s=Q[:,k]>=0; nx=np.where(k+1<m,k+1,0); b=Q[np.arange(len(Q)),nx]; A.append(Q[s,k]); B.append(b[s])
    return np.unique(np.sort(np.stack([np.concatenate(A),np.concatenate(B)],1),1),axis=0)
def headmap(B,H):
    """index in the body's level 1 for every level 1 vertex of the head"""
    n=len(B['P']); eb=edge_list(B['Q']); eh=edge_list(H.Q); g=np.sort(H.u[eh],1); key=lambda e:e[:,0]*n+e[:,1]; i=np.searchsorted(key(eb),key(g)); assert (eb[i]==g).all(); f=np.where(H.kept)[0]; return np.r_[H.u,n+i,n+len(eb)+f]
NECKW=PC([124,130.4,131.8,133.2,134.6,136.2,137.6,139,170],[1,1,.985,.93,.895,.90,.955,1,1])
def polyd(P,L):
    """distance to a polyline and the parameter along it"""
    L=np.asarray(L,float); best=np.full(len(P),1e9); t=np.zeros(len(P)); n=len(L)-1
    for i in range(n): a,b=L[i],L[i+1]; ab=b-a; k=np.clip(((P-a)@ab)/(ab@ab),0,1); q=np.linalg.norm(P-a-k[:,None]*ab,axis=1); m=q<best; best=np.where(m,q,best); t=np.where(m,(i+k)/n,t)
    return best,t
def collar(Y,F,m):
    """collar bones as one calm sculpted form: smooth ground first, then ridge, hollow above it, notch in the middle"""
    x,y,z=Y.T; a=abs(x); w=st(11.5,8.5,a)*st(125.6,127.6,y)*st(135.0,133.0,y)*st(-1.2,.6,z-(a-5)*-.0); top=st(2.6,4.2,a)*st(11.5,9.,a)*st(128.6,130.,y)*st(134.6,133.2,y)
    Y=fair(Y,F,1.55*w+1.25*top*(1-w)); Y=.5*(Y+Y[m]*[-1,1,1]); N=normals(Y,F); x,y,z=Y.T; a=abs(x)
    fz=lambda px,py:np.array([Y[np.argmin(np.where(z>-1.5,np.hypot(a-u,y-v),99)),2] for u,v in zip(px,py)])
    cx=np.array([1.15,2.2,3.4,4.8,6.4,8.0,9.6]); cy=np.array([129.15,129.75,130.0,130.1,130.15,130.15,129.95]); L=np.c_[cx,cy,fz(cx,cy)]; Q=np.c_[a,y,z]; g=lambda q,s:np.exp(-(q/s)**2); q,t=polyd(Q,L); D=.21*g(q,.66)*st(0,.24,t)*st(1.,.55,t)*np.where(y>np.interp(a,cx,cy),1.,1.)
    U=L+[.1,1.25,-.75]; q,t=polyd(Q,U); D-=.20*g(q,1.05)*st(0,.2,t)*st(1.,.5,t); q=np.sqrt((x/1.05)**2+((y-129.75)/1.15)**2+((z-fz([0.],[129.7])[0])/1.6)**2); D-=.17*np.exp(-q*q)
    Y=Y+N*D[:,None]; return .5*(Y+Y[m]*[-1,1,1])
def join(d,H,Xh,mp):
    """body and head become one: the neck blends from one shape to the other, is faired and gets the width of the drawing"""
    X=d['X'].copy(); Q=d['Q']; m=d['m']; n=len(X); w=np.zeros(n); y=Xh[:,1]; w[mp]=st(132.5,135.8,y+.10*Xh[:,2]); w[mp[H.neck1]]=0; hd=np.zeros(n,bool); hd[mp]=True; T=X.copy(); T[mp]=Xh; Y=X+(T-X)*w[:,None]; F=tris(Y,Q)
    x,y,z=Y.T; r=np.hypot(x,z+1.); chin=st(.2,1.3,(z-1.9)*1.0-(136.3-y)*.35)*st(134.3,135.2,y); ell=1.35*st(129.6,131.4,y)*st(138.6,136.4,y)*st(7.2,5.4,r)*(1-chin); Y=fair(Y,F,ell); Y=.5*(Y+Y[m]*[-1,1,1])
    x,y,z=Y.T; k=np.where(r<7.2,NECKW(np.clip(y,124,170)),1.); k=1+(k-1)*st(6.4,4.2,abs(x)); Y[:,0]=x*k; Y=collar(Y,F,m); x,y,z=Y.T; Y=fair(Y,F,.85*st(3.1,2.2,abs(x))*st(131.8,133,y)*st(136.9,136.1,y)*st(.4,1.2,z)*st(4.5,3.7,z)); Y=.5*(Y+Y[m]*[-1,1,1]); return Y,F,w,hd
def report(Y,F,S):
    import rast; n=normals(Y,F); k=[dict(V=Y,F=F,N=n,color=(.96,.84,.77))]; rast.sheet([rast.render(k,a,e,center=(0,134,0),span=26,size=(620,620),mode='clay',persp=.003) for a,e in ((0,0),(40,0),(90,0),(140,0),(180,0),(20,-30),(0,-45),(65,20))],4,S+'n1.png')
if __name__=='__main__':
    from tools import S
    B=base(); d=pickle.load(open('b3.pkl','rb')); h=pickle.load(open('h2.pkl','rb')); H=h['H']; mp=headmap(B,H); Y,F,w,hd=join(d,H,h['X'],mp); pickle.dump(dict(X=Y,Q=d['Q'],F=F,mp=mp,hd=hd,m=d['m'],w=w),open('skin2.pkl','wb')); report(Y,F,S)
    for yy in (130,131,132,133,134,135,136): a=Y[(abs(Y[:,1]-yy)<.45)&(np.hypot(Y[:,0],Y[:,2]+1)<6)]; print(yy,abs(a[:,0]).max().round(2),a[:,2].min().round(2),a[:,2].max().round(2))
