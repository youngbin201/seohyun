"""stage 3: neck and collar cleaned, bust grown out of the chest, collar bones on one curve from the notch to the top of the shoulder (cm, A-pose)"""
from fig2 import *
from scipy.interpolate import PchipInterpolator as PCH, CubicSpline
sm=lambda pts,lam=.3:smoothcurve(*np.array(pts,float).T,lam)
# ---- bust: the chest wall itself swells; the swelling runs out softly towards collar bone, breastbone and arm pit and turns under only at the bottom
BU=dict(c=(5.8,114.9,-1.5),h=7.5,ph=2.5,pin=36.,pout=62.,up=11.6,dn=6.3,qin=.95,qout=1.65,qup=1.7,qdn=.80,p=2.1,lean=.20)
def bust(X,s,b=BU):
    f=lambda P:P*np.c_[s,s*s,s*s]; P=f(X); C=np.array(b['c']); D=P-C; U=D/np.linalg.norm(D,axis=1)[:,None]; ph=np.degrees(np.arctan2(D[:,0]-b['lean']*np.maximum(D[:,1],0),np.maximum(D[:,2],1e-3)))-b['ph']; v=D[:,1]
    a=np.where(ph>0,ph/b['pout'],-ph/b['pin']); e=np.where(v>0,v/b['up'],-v/b['dn']); r=(a**b['p']+e**b['p'])**(1/b['p']); wa_=a**2/np.maximum(a**2+e**2,1e-9); q=wa_*np.where(ph>0,b['qout'],b['qin'])+(1-wa_)*np.where(v>0,b['qup'],b['qdn']); H=np.where((r<1)&(P[:,2]>-3),(1-np.minimum(r,1)**2)**q,0.)
    d=U.copy(); d[:,1]*=.55; d/=np.linalg.norm(d,axis=1)[:,None]; Y=P+d*(b['h']*H)[:,None]; Y[:,0]=np.where((H>0)&(P[:,0]>.02),np.maximum(Y[:,0],np.minimum(P[:,0],.12)),Y[:,0]); return f(Y),st(.02,.25,H)
# ---- the form, after the outline measured on the two pictures of the user's reference. Four profiles leave the foremost point T: upwards a round dome that runs out as one
# straight slope to the collar bone, inwards into a shallow valley, outwards round the side, downwards full and round with a short clear turn under.
# r = reach of the dome, z = depth at its end, th = angle of the arc there (90 = it turns straight back)
RB=dict(ax=(4.6,-1.5),T=(6.15,114.9,14.4),out=(5.9,5.4,90.),inn=(6.0,10.3,50.),up=(6.7,10.9,30.),dn=(6.35,8.3,92.),fout=64.,fup=12.4,fdn=7.5,lift=4.1,corner=.88)
def grow(X,Q,L,m,wa=None,b=RB):
    from scipy.interpolate import RBFInterpolator as RB_
    X=X.copy(); X[:,2]+=b['lift']*np.exp(-(X[:,0]/4.6)**2)*st(108.6,114.,X[:,1])*st(126.5,117.5,X[:,1])*(X[:,2]>0)
    s=np.where(X[:,0]>=0,1,-1.); f=lambda P:P*np.c_[s,s*s,s*s]; P=f(X); ax,az=b['ax']; T=np.array(b['T']); cx,cy=T[:2]; ph=lambda P:np.degrees(np.arctan2(P[:,0]-ax,P[:,2]-az)); rr=np.hypot(P[:,0]-ax,P[:,2]-az); f0=ph(P); k=(P[:,1]>103)&(P[:,1]<131)&(f0>-75)&(f0<125)&(P[:,0]>=-1e-6)&(rr<13); free=k&((wa<.30) if wa is not None else True); key=np.c_[f0[free]*.14,P[free,1]]; _,u=np.unique(np.round(key,2),axis=0,return_index=True); W=RB_(key[u],rr[free][u],neighbors=30,smoothing=.02); wall=lambda fi,y:(lambda r:np.stack([ax+r*np.sin(np.radians(fi)),y,az+r*np.cos(np.radians(fi))],1))(W(np.c_[fi*.14,y]))
    fc=np.degrees(np.arctan2(cx-ax,W([[0,cy]])[0])); Yv=np.arange(100,131,1.); mid=np.array([-np.degrees(np.arctan2(ax,wall(np.array([-26.]),np.array([y]))[0,2]-az)) for y in Yv]); fin=lambda y:np.interp(y,Yv,mid)
    A=f0-fc; A=np.where(A>0,A/b['fout'],A/np.maximum(fc-fin(P[:,1]),5)); e=(P[:,1]-cy)/np.where(P[:,1]>cy,b['fup'],b['fdn']); q=np.hypot(A,e); u=np.arctan2(e,A); g=np.where((q<1)&k&(P[:,2]>-4))[0]; U=u[g]; c,sn=np.cos(U),np.sin(U); c2,s2=c*c,sn*sn
    pick=lambda j:c2*np.where(c>0,b['out'][j],b['inn'][j])+s2*np.where(sn>0,b['up'][j],b['dn'][j])
    yF=cy+np.where(sn>0,b['fup'],b['fdn'])*sn; fF=fc+np.where(c>0,b['fout']*c,(fc-fin(yF))*c); Ft=wall(fF,yF); E=np.stack([cx+np.where(c>0,b['out'][0],b['inn'][0])*c,cy+np.where(sn>0,b['up'][0],b['dn'][0])*sn,pick(1)],1); th=np.radians(pick(2)); h=(T[2]-E[:,2])/(1-np.cos(th))
    S=np.linspace(0,1,50)[None]*th[:,None]; r=np.sin(S)/np.sin(th)[:,None]; d=np.stack([T[0]+(E[:,0]-T[0])[:,None]*r,T[1]+(E[:,1]-T[1])[:,None]*r,T[2]-h[:,None]*(1-np.cos(S))],-1); t=np.stack([(E[:,0]-T[0])*np.cos(th)/np.sin(th),(E[:,1]-T[1])*np.cos(th)/np.sin(th),-h*np.sin(th)],1); t/=np.linalg.norm(t,axis=1,keepdims=True)
    lam=np.maximum(((Ft-E)*t).sum(1),.25)*b['corner']; K=E+t*lam[:,None]; v=np.linspace(0,1,36)[1:][None,:,None]; G=np.concatenate([d,(1-v)**2*E[:,None]+2*v*(1-v)*K[:,None]+v*v*Ft[:,None]],1); l=np.concatenate([np.zeros((len(g),1)),np.cumsum(np.linalg.norm(np.diff(G,axis=1),axis=2),1)],1); want=q[g]*l[:,-1]; Y=P.copy()
    for i in range(len(g)): Y[g[i]]=[np.interp(want[i],l[i],G[i,:,j]) for j in range(3)]
    w=np.zeros(len(P)); w[g]=1-st(.70,1.,q[g]); near=st(1.25,.95,q)*k; Y=f(Y); F=tris(Y,Q); mid_=st(4.2,1.2,abs(Y[:,0]))*st(106.5,111.,Y[:,1])*st(127.,121.,Y[:,1])*(Y[:,2]>2); Y=fair(Y,F,np.maximum(.85*near,2.4*mid_)); Y=.5*(Y+Y[m]*[-1,1,1]); return Y,w
# ---- neck and collar
MIDZ=PCH([117,118,120,122,124,126,127.5,128.5,129.3,130.,131.,132.,133.,134.,135.],[7.4,7.25,6.75,6.1,5.35,4.5,3.8,3.15,2.45,2.05,1.72,1.62,1.72,1.95,2.4])
def collar_base(X,Q,L,m):
    F=tris(X,Q); ax,y,z=abs(X[:,0]),X[:,1],X[:,2]; w=st(126,128,y)*st(133.8,132.6,y)*st(-4.5,-2.,z)*st(10.5,8.,ax); X=fair(X,F,2.4*w); X=.5*(X+X[m]*[-1,1,1])
    for _ in range(3):
        ax,y,z=abs(X[:,0]),X[:,1],X[:,2]; k=(ax<.35)&(z>-1.5)&(y>116)&(y<134.4)&(z<9); i=np.argsort(y[k]); yy=y[k][i]; zz=z[k][i]; u=np.arange(117,134.1,.5); cur=np.interp(u,yy,zz); dz=(MIDZ(u)-cur)*st(134.2,132.8,u); g=np.interp(y,u,dz,left=0,right=0); X=X.copy(); X[:,2]+=g*np.exp(-(ax/3.1)**2)*st(-2.5,0,z)
    F=tris(X,Q); ax,y,z=abs(X[:,0]),X[:,1],X[:,2]; w=st(126,128,y)*st(134.2,133.,y)*st(-3.5,-1.,z)*st(9.5,7.,ax); X=fair(X,F,1.*w); return .5*(X+X[m]*[-1,1,1])
CLA=np.array([(1.25,128.85),(2.6,129.05),(4.2,129.4),(5.8,129.72),(7.6,129.95),(9.4,130.05),(11.0,130.0)])     # the one course of the collar bone, front view
def clavicle(X,Q,m,amp=1.):
    from scipy.spatial import cKDTree
    s=np.where(X[:,0]>=0,1,-1.); f=lambda P:P*np.c_[s,s*s,s*s]; P=f(X); F=tris(X,Q); N=f(normals(X,F)); t=np.linspace(0,1,200); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(CLA,axis=0),axis=1))]; l/=l[-1]; cx,cy=[PCH(l,CLA[:,k])(t) for k in (0,1)]
    # height of the surface under the curve, seen from the front and above
    k=(P[:,1]>124)&(P[:,1]<133.5)&(N[:,2]+.6*N[:,1]>.05)&(P[:,0]>=-1e-6); T=cKDTree(P[k][:,:2]); d,j=T.query(np.c_[cx,cy],k=6); w=1/np.maximum(d,.05)**2; cz=(P[k][j][...,2]*w).sum(1)/w.sum(1); cz=smoothcurve(t,cz,1e-4)(t); C=np.c_[cx,cy,cz]; TC=cKDTree(C); dd,j=TC.query(P); tt=t[j]; e=P-C[j]; tan=np.gradient(C,axis=0); tan/=np.linalg.norm(tan,axis=1,keepdims=True); up=np.cross(N,tan[j]); up/=np.maximum(np.linalg.norm(up,axis=1,keepdims=True),1e-6); up*=np.where(up[:,1:2]>=0,1,-1); h=(e*up).sum(1); along=((e*tan[j]).sum(1)); far=np.exp(-(along/.8)**2)
    ridge=np.interp(tt,[0,.08,.3,.6,.85,1],[.44,.46,.40,.36,.30,.12]); hol=np.interp(tt,[0,.12,.3,.55,.8,1],[.0,.10,.34,.36,.16,0]); sub=np.interp(tt,[0,.3,.6,.8,1],[0,.04,.14,.18,0]); a=(ridge*np.exp(-(h/.62)**2)-hol*np.exp(-((h-1.55)/.85)**2)-sub*np.exp(-((h+1.6)/.9)**2))*far*st(4.,2.5,dd)*(N[:,2]+.8*N[:,1]>-.2); a-=.22*np.exp(-(P[:,0]/.75)**2-((P[:,1]-129.35)/.7)**2)*(P[:,2]>0); X=f(P+N*(a*amp)[:,None]); return .5*(X+X[m]*[-1,1,1]),C
PEL=PCH([78.2,79.5,81.,82.5,84.,85.5,87.,88.5,90.,91.5,93.],[-.5,2.7,4.75,5.95,6.75,7.33,7.72,7.98,8.13,8.22,8.24])     # front of the pelvis on the midline: flat, level with the thighs
def pelvis(X,Q,L,m):
    """the front below the belly runs down flat and lies level with the thighs"""
    for _ in range(3):
        ax,y,z=abs(X[:,0]),X[:,1],X[:,2]; k=(ax<.3)&(z>0)&(y>78.)&(y<94); i=np.argsort(y[k]); u=np.arange(79.4,93,.4); cur=np.interp(u,y[k][i],z[k][i]); g=np.interp(y,u,(PEL(u)-cur)*st(93,90,u),left=0,right=0); g=np.where(y<79.4,(PEL(79.4)-cur[0])*st(77.4,79.4,y),g); X=X.copy(); X[:,2]+=g*np.exp(-(ax/3.1)**2)*st(-1.,3.,z)
    F=tris(X,Q); ax,y,z=abs(X[:,0]),X[:,1],X[:,2]; X=fair(X,F,1.5*st(79.5,81.5,y)*st(92,88,y)*st(8.,5.,ax)*st(1.,3.5,z)); return .5*(X+X[m]*[-1,1,1])
def body(D):
    """smooth figure; the fine relief of the collar bones is put on later (relief.py) on the finer skin"""
    import bust2,axilla; X,Q,L,m=D['A'],D['Q'],D['L'],D['m']; X=collar_base(X,Q,L,m); X=pelvis(X,Q,L,m); X=axilla.web(X,Q,m,D['wa']); X,wb,_=bust2.bust(X,Q,m,D['wa']); return X,wb,None
def smoothtip(X,Q,wb):
    """bumps around the foremost part of the form, against its own smoothed surface"""
    x,y,z=X.T; k=(wb>.6)&(x>0); i=np.where(k)[0][z[k].argmax()]; near=(np.linalg.norm(X-X[i],axis=1)<4.); F=tris(X,Q); N=normals(X,F); Y=fair(X,F,1.*st(4.6,3.6,np.linalg.norm(X-X[i],axis=1))); e=abs(((X-Y)*N).sum(1)); return float(e[near].max()),X[i],int(near.sum())
if __name__=='__main__':
    D=pickle.load(open('fig2.pkl','rb')); X,wb,C=body(D); D.update(X=X,wb=wb,clav=C); b,tip,cnt=smoothtip(X,D['Q'],wb); x,y,z=X.T; k=wb>.6; print('largest small bump round the tip',round(b,3),'cm over',cnt,'points; tip',tip.round(2),'outer x',x[k].max().round(2),'at y',y[k][x[k].argmax()].round(1)); pickle.dump(D,open('fig3.pkl','wb')); w=sys.argv[1:]; ('1' in w) and show(X,D,'e1'); ('2' in w) and show(X,D,'e2',UP,(0,120,0),46,(720,720),3)
