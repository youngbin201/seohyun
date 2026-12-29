"""the slender figure, stage 1 (T-pose, cm). The CC0 anime base keeps every form it was modelled with; only its outline is led onto the smooth curves of prof.py"""
from bodyC import *; from sculpt import *; import pickle, prof
OLD='../start/skin3_boxy.pkl'; SH=np.array([11.2,126.6,-1.2]); SH0=np.array([10.85,127.13,-.6]); AL=1.035
TH=([-2,2,6,14,21,27,40,44,60],[.98,.96,.94,.94,.99,.95,1.02,1.06,1.06])   # thickness of the arm against the base, over the distance from the shoulder
AY=([0,10,21,43,50],[125.9,126.1,126.05,126.1,126.1]); AZ=([0,10,21,33,43,50],[0,-.15,-.5,.4,1.3,2.2])
def wall(X,Q,L,m,wa):
    """rib cage without the bust: in round coordinates (angle, height) the radius inside the mask becomes the calmest surface (thin plate) through everything around it. angle and height of the points stay, so they lie as dense as they were modelled"""
    from scipy.interpolate import RBFInterpolator as RBF
    ax,y,z=abs(X[:,0]),X[:,1],X[:,2]; Z0=-.5; r=np.hypot(X[:,0],z-Z0); ph=np.degrees(np.arctan2(X[:,0],z-Z0)); e=np.hypot((ax-6.2)/8.6,(y-116.8)/np.where(y>116.8,9.4,9.2)); k=(e<1)&(abs(ph)<112)&(wa<.25)
    near=(~k)&(wa<.10)&(abs(ph)<135)&(y>100)&(y<129.5); rng=np.random.default_rng(0); i=np.where(near)[0]; i=i[rng.permutation(len(i))[:1500]]; i=np.unique(np.r_[i,m[i]]); sc=np.array([.17,1.]); R=RBF(np.c_[ph,y][i]*sc,r[i],kernel='thin_plate_spline',smoothing=2.,neighbors=None); rn=R(np.c_[ph,y][k]*sc); w=st(1.,.90,e[k]); rn=r[k]+(rn-r[k])*w; H=X.copy(); H[k,0]=rn*np.sin(np.radians(ph[k])); H[k,2]=Z0+rn*np.cos(np.radians(ph[k])); return .5*(H+H[m]*[-1,1,1]),k
def outline(X,F,wa,ys):
    """outer x, inner x, back z, front z per height"""
    o=np.full((len(ys),4),np.nan)
    for i,yy in enumerate(ys):
        s=X[:,1]-yy; q=[]
        for a,c in ((0,1),(1,2),(2,0)): p,r=F[:,a],F[:,c]; k=(s[p]*s[r]<0)&(wa[p]<.35)&(wa[r]<.35); t=s[p[k]]/(s[p[k]]-s[r[k]]); q.append(X[p[k]]+(X[r[k]]-X[p[k]])*t[:,None])
        q=np.concatenate(q); q=q[q[:,0]>=-1e-6]; o[i]=q[:,0].max(),q[:,0].min(),q[:,2].min(),q[:,2].max()
    return o
def smoothcurve(y,v,lam): from scipy.interpolate import make_smoothing_spline; return make_smoothing_spline(y,v,lam=lam)
def stage1():
    B=base(); M,Q=cc(len(B['P']),B['Q']); X0=M@B['P']; n=len(X0); L=umbrella(n,Q); m=cKDTree(X0).query(X0*[-1,1,1])[1]; W=np.asarray(M@B['W']); wa=M@st(.05,.95,grp(B,'UpperArm','LowerArm','Hand','Thumb','Index','Middle','Ring','Little','Sleeve')); Xw,kb=wall(X0,Q,L,m,wa); F=tris(X0,Q); fy=PC(*np.array(FY).T)
    ys=np.arange(9.,121.5,.5); o=outline(Xw,F,wa,ys); cr=ys[np.where(o[:,1]>.2)[0].max()]; print('crotch of the base at',cr,'->',round(float(fy(cr)),1))
    O0=smoothcurve(ys,o[:,0],.5); B0=smoothcurve(ys,o[:,2],.5); F0=smoothcurve(ys,o[:,3],.5); k=ys<cr-1; I0=smoothcurve(ys[k],o[k,1],.5)
    s=np.where(X0[:,0]>=0,1.,-1.); ax=abs(Xw[:,0]); y0=Xw[:,1]; y=fy(y0); yc=np.clip(y0,9,121); yn=fy(yc); top=st(119,125,y0)
    # trunk and legs share one outer curve; the inner curve runs out at the crotch
    i0=np.where(y0<cr,I0(np.clip(yc,9,cr-1)),0.)*st(cr+.5,cr-7,y0); i1=prof.inner(np.clip(yn,10,79.5))*st(float(fy(cr))+.5,float(fy(cr))-7,y); o0,o1=O0(yc),prof.outer(yn); x=i1+(ax-i0)/(o0-i0)*(o1-i1); x=np.where(y0>cr-.2,ax*o1/o0,x); b0,f0,b1,f1=B0(yc),F0(yc),prof.back(yn),prof.front(yn); kz=(f1-b1)/(f0-b0); z=b1+(Xw[:,2]-b0)*kz; yy=y+(0)*y
    T=np.stack([s*x,yy,z],1)
    # above the arm pit only the shift at that height is carried on, fading into the neck
    up=y0>119; 
    a0=ax-SH0[0]; th=np.interp(a0,*TH); A=np.stack([s*(SH[0]+a0*AL),SH[1]+(np.interp(a0,*AY)-125.9)+(X0[:,1]-np.interp(a0,*AY))*th,SH[2]+.4+np.interp(a0,*AZ)+(X0[:,2]-np.interp(a0,*AZ))*th],1)
    foot=st(12,6,y0); xf=5.55+(ax-4.75)*1.10+.05*(X0[:,2]+3)*st(0,8,X0[:,2]); zf=-7.2+(X0[:,2]+7.13)*1.10; T=T*(1-foot)[:,None]+np.stack([s*xf,y,zf],1)*foot[:,None]
    T=T*(1-wa)[:,None]+A*wa[:,None]; h=st(130.5,134.5,y0)[:,None]; nk=np.interp(y0,[131,134.5,137.5,140],[1,.90,.92,1.]); H=np.c_[X0[:,0]*np.where(X0[:,2]<4,nk,1),X0[:,1],X0[:,2]]; T=T*(1-h)+H*h; T=.5*(T+T[m]*[-1,1,1])
    return dict(B=B,T=T,Q=Q,L=L,m=m,W=W,wa=wa,X0=X0,Xw=Xw,kb=kb)
if __name__=='__main__':
    D=stage1(); T,Q=D['T'],D['Q']; F=tris(T,Q); ys=np.arange(11.,126,1.); o=outline(T,F,D['wa'],ys); e=o-np.c_[prof.outer(ys),np.where(ys<78,prof.inner(np.minimum(ys,79.5)),0),prof.back(ys),prof.front(ys)]; print('largest distance from the curves: outer',abs(e[:,0]).max().round(2),'at',ys[abs(e[:,0]).argmax()],'inner',abs(e[ys<70,1]).max().round(2),'back',abs(e[:,2]).max().round(2),'at',ys[abs(e[:,2]).argmax()],'front',abs(e[:,3]).max().round(2),'at',ys[abs(e[:,3]).argmax()]); g=lambda V,a,b:float(V[np.argmin(np.where((V[:,2]>0)&(D['wa']<.3),np.hypot(V[:,0]-a,V[:,1]-b),99)),2].round(1)); print('wall z over y 106..124 at x=0,3,6,9:',{b:[g(T,a,b) for a in (0,3,6,9)] for b in range(106,126,3)}); pickle.dump({k:v for k,v in D.items() if k!='B'},open('fig1.pkl','wb')); pickle.dump(D['B']['bn'],open('fig1_bn.pkl','wb'))
