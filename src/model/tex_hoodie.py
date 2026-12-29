"""paints the hoodie: the drawing's own shading carried onto the pattern sheet, continued by hand rules at back and sides; albedo, normal, ORM"""
from draw4 import *; from hoodmesh import *; from texlib import uvraster,pad,noise,height_to_normal,save,smooth01 as ss
from scipy.interpolate import PchipInterpolator as PC
from narrow import warp
BASE=np.array([163,158,158.])/255; GAIN=1.0; LIN=np.array([50,53,57.])/255; CORDC=np.array([196,192,191.])/255
HOODFOLD=[((-12.6,132.5),(-9.4,128.3),.45,.16,1.),((-13.3,130.6),(-9.6,128.0),.40,.17,1.),((-14.1,128.9),(-10.2,127.0),.25,.14,.8),((-11.2,133.6),(-9.2,130.6),.3,.12,.7),((12.4,132.0),(9.2,128.3),-.45,.16,1.),((13.0,130.4),(9.0,126.9),-.45,.17,1.),((11.2,133.5),(9.0,130.6),-.3,.12,.7),((13.6,128.9),(10.4,126.9),-.2,.13,.7)] # fold lines of the hood in the drawing: start, end, bow, width, strength
def lut(img,X,Y):
    if img.shape[0]>1408: return lut4(img,X,Y)
    """bilinear look-up of a drawing layer at cm positions"""
    X=np.asarray(X,float); sh=X.shape; mx=(CX+X.ravel()/K).astype(np.float32); my=(GY-np.asarray(Y,float).ravel()/K).astype(np.float32); n=len(mx); w=4096; p=(-n)%w; mx=np.r_[mx,np.zeros(p,np.float32)].reshape(-1,w); my=np.r_[my,np.zeros(p,np.float32)].reshape(-1,w)
    r=cv2.remap(img.astype(np.float32),mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); return r.reshape((-1,)+img.shape[2:])[:n].reshape(sh+img.shape[2:])
def blur_in(a,m,s):
    """blur that does not leak over the edge of a pattern piece"""
    m=m.astype(float); return gaussian_filter(a*m,s)/np.maximum(gaussian_filter(m,s),1e-3)*m
def split_layers(ly):
    """every layer as (mid tone, detail) of its grey value"""
    o={}
    for n,(im,M) in ly.items():
        g=im.mean(2)/255; w=np.ones_like(g); lp=gaussian_filter(g,5/K); m=g[M].mean(); mid=gaussian_filter(g,1.6/K); o[n]=dict(lp=lp/m,hp=g/np.maximum(lp,1e-3),fine=g/np.maximum(gaussian_filter(g,.55/K),1e-3),mid=mid/np.maximum(lp,1e-3),mean=m)
    return o
def paint(SZpx=2048,show=True):
    m=pickle.load(open('hoodmesh.pkl','rb')); R,P=drawing_pose(); from posing import skin_sleeve; V=m['V']; B=pickle.load(open('../data/meshes.pkl','rb'))['body']; from frontmap import posed; Vd=posed(m,R,P); Nd=normals(Vd,m['F']); sc=[ao.Rays([dict(V=V,F=m['F']),dict(V=B['V'],F=B['T'])])]; A=ao.occl(V+m['N']*.05,m['N'],sc,n=96,eps=.15,tau=9.)[:,0]
    # one value on both sides of a seam
    key=np.round(V*100).astype(np.int64); _,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel(); A=(np.bincount(inv,A)/np.bincount(inv))[inv]; Nd2=np.stack([np.bincount(inv,Nd[:,k])[inv] for k in range(3)],1); Nd2/=np.maximum(np.linalg.norm(Nd2,axis=1,keepdims=True),1e-9); A=ao.smooth(V,m['F'],A,4)
    at=np.c_[V,m['N'],Vd,Nd2,A,m['row']]; im,mask=uvraster(m['uv'],m['F'],at,SZpx,SZpx); pt,_=uvraster(m['uv'],m['F'],m['part'][:,None].astype(float),SZpx,SZpx); pt=np.where(mask,np.rint(pt[...,0]),-1).astype(int); px_=SZpx/m['SZ']
    Pa,Na,Pd,Nd_,ao_,row,col=im[...,:3],im[...,3:6],im[...,6:9],im[...,9:12],im[...,12],im[...,13],im[...,14]
    RAY=ao.Rays([dict(V=Vd[m['part'][m['F'][:,0]]<0] if False else Vd,F=m['F'][m['part'][m['F'][:,0]]<7])]); ly,big=layers4(); low_all=cv2.resize(cv2.GaussianBlur(big['all'][0][...,::-1]/255,(0,0),2.2/K*4),None,fx=1,fy=1); L=split_layers(ly); rgb=np.tile(BASE,mask.shape+(1,)); full=np.zeros(mask.shape);   # rgb: colour as drawn, full: where it counts
    def drawn(n,X,Y):
        """(smooth tone, sharp detail as a factor) of a layer at cm positions, display RGB"""
        c=lut4(big[n][0],X,Y)[...,::-1]/255; s=np.stack([lut(low[n][...,k],X,Y) for k in range(3)],-1); return s,np.clip(c/np.maximum(s,.05),.12,1.6)
    low={n:np.stack([gaussian_filter(ly[n][0][...,2-k]/255,2.2/K) for k in range(3)],-1) for n in ly}; MEAN={n:ly[n][0][ly[n][1]].mean(0)[::-1]/255 for n in ly}
    def tone(n,X,Y,k,kl=1.):
        s,d=drawn(n,X,Y); k=np.asarray(k)[...,None]; kl=np.asarray(kl)[...,None]*np.ones_like(k); return (MEAN[n]+(s-MEAN[n])*kl)*(1+(d-1)*k)
    g=np.ones(mask.shape); lo=np.ones(mask.shape); hgt=np.zeros(mask.shape); alb=np.tile(BASE,mask.shape+(1,)); rough=np.full(mask.shape,.86); metal=np.zeros(mask.shape); side=lambda k:np.interp
    # ------------------------------------------------ torso
    f=m['part']==0; e=f&(abs(abs(m['row'][:,1])-10)<.01); q=np.array(sorted({(round(float(y),3),round(float(abs(x)),3)) for x,y in Vd[e][:,:2]})); yy=np.linspace(82.5,128,120); am=np.array([q[np.argsort(abs(q[:,0]-y))[:4],1].mean() for y in yy]); am=gaussian_filter(am,1.5)
    def torso(X,Y,flip=1):
        a=np.interp(Y,yy,am); t=np.clip(X*flip/a,-1,1); l,r,c=[np.interp(Y,SIDE[:,0],SIDE[:,i]) for i in (1,2,3)]; ins=.42; xd=np.where(t<0,c+(-t)*(l+ins-c),c+t*(r-ins-c)); return xd,np.clip(Y,83.3,127.2)
    s=pt==0; xd,yd=torso(Pd[s][:,0],Pd[s][:,1]); T=L['torso']; g[s]=lut(T['hp'],xd,yd); lo[s]=lut(T['lp'],xd,yd); hgt[s]=np.log(np.clip(lut(T['fine'],xd,yd),.5,1.5))*.055+np.log(np.clip(lut(T['mid'],xd,yd),.5,1.5))*.10
    def calm(s,t,up):
        k=1-ss(.84,1.02,t)*.85; k=k*(1-ss(.74,.96,up)*.9); return k
    tt=abs(Pd[s][:,0])/np.interp(Pd[s][:,1],yy,am); k=calm(s,tt,Nd_[s][:,1]); u_=ss(124.2,126.2,Pd[s][:,1])*ss(7.,8.5,abs(Pd[s][:,0])); mid_=lut(T['mid'],xd,yd); g[s]=g[s]*(1-u_)+(1+(mid_-1)*.8)*u_; k=k*(1-.35*u_); g[s]=1+(g[s]-1)*k; lo[s]=1+(lo[s]-1)*(1-.30*ss(.85,1.1,tt)); hgt[s]*=k; rgb[s]=tone('torso',xd,yd,k,1-.30*ss(.85,1.1,tt)); full[s]=1
    s=pt==1; xd,yd=torso(Pd[s][:,0],Pd[s][:,1],-1); w=ss(110,100,Pd[s][:,1]); rgb[s]=tone('torso',xd,yd,w*.85*(1-ss(.84,1.02,abs(Pd[s][:,0])/np.interp(Pd[s][:,1],yy,am))*.85),.55); full[s]=1; hp=lut(T['hp'],xd,yd); g[s]=1+(hp-1)*w*.85; lo[s]=1.0; hgt[s]=(np.log(np.clip(lut(T['fine'],xd,yd),.5,1.5))*.055+np.log(np.clip(lut(T['mid'],xd,yd),.5,1.5))*.10)*w
    # ------------------------------------------------ sleeves: ring and side position decide where the drawing is read
    for k,p,O,I in (('sleeveL',3,OUTL,INL),('sleeveR',2,OUTR,INR)):   # the drawing's left is the character's right
        s=pt==p; O=np.array(O); I=np.array(I); r=np.clip(row[s],0,20); c=np.cos(col[s]*2*np.pi/16); o_=np.stack([np.interp(r,np.arange(21),O[:,i]) for i in (0,1)],1); i_=np.stack([np.interp(r,np.arange(21),I[:,i]) for i in (0,1)],1); W_=np.linalg.norm(o_-i_,axis=1); ins=.40/W_*2; c=np.clip(c,-1+ins,1-ins); q=i_+(o_-i_)*((1+c)/2)[:,None]; D=L[k]; g[s]=lut(D['hp'],q[:,0],q[:,1]); lo[s]=lut(D['lp'],q[:,0],q[:,1]); hgt[s]=np.log(np.clip(lut(D['fine'],q[:,0],q[:,1]),.5,1.5))*.055+np.log(np.clip(lut(D['mid'],q[:,0],q[:,1]),.5,1.5))*.10
        side_=np.clip((abs(np.cos(col[s]*2*np.pi/16))-.74)/.26,0,1); side_=side_*side_*(3-2*side_)*np.where(row[s]>16.6,.5,.8); g[s]=1+(g[s]-1)*(1-side_); lo[s]=1+(lo[s]-1)*(1-.6*side_); hgt[s]*=1-side_; fr=ss(2.5,0.,row[s]); g[s]=1+(g[s]-1)*(1-fr); hgt[s]*=1-fr; back=ss(.2,-.5,Nd_[s][:,2]); rgb[s]=tone(k,q[:,0],q[:,1],(1-side_)*(1-fr)*(1-.35*back),1-.6*side_); full[s]=1
    # ------------------------------------------------ hood
    s=pt==4; x,y=Pd[s][:,0],Pd[s][:,1]; w=ss(-.15,.30,Nd_[s][:,2]); ink=np.zeros(len(x)); soft=np.zeros(len(x))
    for (x0,y0),(x1,y1),bend,wd,am_ in HOODFOLD:
        d=np.array([x1-x0,y1-y0]); l_=np.hypot(*d); u=d/l_; q=np.stack([x-x0,y-y0],1); t=q@u/l_; o_=q@np.array([-u[1],u[0]])-bend*4*t*(1-t); k=ss(-.02,.12,t)*ss(1.02,.55,t); ww=wd*(.35+.65*np.clip(1-t,0,1)); ink=np.maximum(ink,am_*k*np.exp(-(o_/ww)**2)); soft=np.maximum(soft,.55*am_*k*np.exp(-np.maximum(o_*np.sign(bend+1e-9),0)/(5*ww))*np.exp(-(np.minimum(o_*np.sign(bend+1e-9),0)/ww)**2))
    g[s]=1-w*np.clip(.42*ink+.20*soft,0,.55); hgt[s]=-.05*w*ink; lo[s]=1.05
    # ------------------------------------------------ what faces the viewer in the drawing's pose takes the drawing as it stands (upper body, sleeves, hood)
    from frontmap import First; seen=mask&(pt<5); O_=Pd[seen]+Nd_[seen]*.06+np.array([0,0,.12]); vis=np.zeros(mask.shape); vis[seen]=~np.isfinite(np.where((q_:=RAY.dist(O_,np.tile([0,0,1.],(len(O_),1))))>200,np.inf,q_)); vis=blur_in(vis,mask,2.2*px_/13.6)
    x,y,nz=Pd[...,0],Pd[...,1],Nd_[...,2]; w=vis*ss(.12,.42,nz); w=np.where(pt<2,w*ss(107.,113.,y),np.where((pt==2)|(pt==3),w,np.where(pt==4,w*ss(-9.,-6.,Pd[...,2]),0)))
    # sideways shift from the model to the drawing: outline on outline, the crease between sleeve and chest on the drawn crease, nothing in the middle
    yy_=np.arange(99,128.01,.5); gx=np.arange(-26,26,.04); f_,_=First(Vd,m['F'])(*np.meshgrid(gx,yy_)); f_=np.asarray(f_).astype(int).reshape(len(yy_),-1); pm=np.where(f_>=0,m['part'][m['F'][np.maximum(f_,0),0]],-1); ex=np.zeros(mask.shape)
    LN={-1:([97,101,105,110,115,120,124,126.6,128],[15.3,15.1,14.95,14.85,14.75,14.5,14.2,13.8,13.6]),1:([97,101,105,110,115,120,124,126.6,128],[14.6,14.2,14.05,14.05,14.1,14.2,14.35,14.2,14.0])}
    for sg,sp,O in ((-1,3,OUTL),(1,2,OUTR)):
        b_=[]; o_=[]
        for r in pm: h=gx[(r==sp)&(gx*sg>0)]*sg; b_.append(h.min() if len(h) else np.nan); o_.append(h.max() if len(h) else np.nan)
        b_=np.array(b_); o_=np.array(o_); ok_=np.isfinite(b_); b_=gaussian_filter(np.interp(yy_,yy_[ok_],b_[ok_]),1.2); o_=gaussian_filter(np.interp(yy_,yy_[ok_],o_[ok_]),1.2); O_a=np.array(O[:9]); xo=np.interp(yy_,O_a[::-1,1],abs(O_a[::-1,0])); xl=np.interp(yy_,*LN[sg]); k=(x*sg>0)&((pt<4)); X_=abs(x[k]); Y_=y[k]; B_=np.interp(Y_,yy_,b_); Oo=np.interp(Y_,yy_,o_); eb=np.interp(Y_,yy_,xl-b_); eo=np.interp(Y_,yy_,np.clip(xo-o_,-1.2,1.2)); q=np.where(X_>B_,eb+(eo-eb)*np.clip((X_-B_)/np.maximum(Oo-B_,.5),0,1),eb*ss(0,1,(X_-(B_-5.))/5.)); ex[k]=q*sg*ss(130,126.5,Y_)
        print('crease',sg,[(float(a),round(float(b),1),round(float(c),1)) for a,b,c in zip(yy_[::8],b_[::8],xl[::8])])
    k=pt==4; L_=k&(x<0); ex[L_]=-np.interp(y[L_],[126,128,130,132,134],[.2,.3,.2,.3,.3])*ss(8,12,-x[L_]); R_=k&(x>0); ex[R_]=-np.interp(y[R_],[126,128,134],[.4,.2,.1])*ss(9,16,x[R_]); ey=-.42*np.exp(-(x/3.2)**2-((y-120.5)/3.5)**2)
    s=w>0; c=np.zeros(rgb.shape); c[s]=lut4(big['all'][0],(x+ex)[s],(y+ey)[s])[:,::-1]/255; know=np.zeros(mask.shape); know[s]=lut4(big['all'][1][...,None],(x+ex)[s],(y+ey)[s])[:,0]; w=w*np.where(pt==4,ss(.1,.6,blur_in(know,mask,3.)),1.); soft=np.zeros(rgb.shape); soft[s]=lut(low_all,(x+ex)[s],(y+ey)[s]); rgb=np.where((full>0)[...,None],rgb,BASE*(np.clip(g,.38,1.2)**.95*lo**.5)[...,None]); rgb=rgb*(1-w[...,None])+c*w[...,None]; full=np.where(pt<5,1.,full); hgt=hgt*(1-w)+w*np.where(s,np.log(np.clip(c.mean(-1)/np.maximum(soft.mean(-1),.05),.5,1.4))*.09,0); g_=g.copy()
    # ------------------------------------------------ seams (cm distances on the sheet come from the ring coordinates)
    def seam(s,d,w=.055,depth=.05,dark=.16,st_=True):
        k=np.exp(-(d/w)**2); g[s]*=1-dark*k; hgt[s]-=depth*k
        if st_: k2=np.exp(-((d-.28)/.05)**2); hgt[s]+=.012*k2; g[s]*=1-.03*k2
    for p in (0,1): s=pt==p; seam(s,abs(Pa[s][:,1]-87.1)*1.); u=abs(col[s]); d=(10-u)*1.45; k=np.exp(-(d/.10)**2)*(row[s]<13.2); g[s]*=1-.12*k; hgt[s]-=.03*k
    for p in (2,3): s=pt==p; seam(s,abs(row[s]-17.0)*.75,dark=.10)
    s=pt==4; d=col[s]*1.2; seam(s,d,w=.08,dark=.18); d=abs(col[s]-12.2)*.9; k=np.exp(-(d/.06)**2); g[s]*=1-.07*k; hgt[s]-=.02*k
    # rib knit in hem band and cuffs: only in the relief
    rib=np.zeros(mask.shape); s=(pt==0)|(pt==1); rib[s]=np.cos(col[s]*1.6*2*np.pi/.36)*.010*ss(86.8,86.4,Pa[s][:,1]); s=(pt==2)|(pt==3); rib[s]=np.cos(col[s]*1.05*2*np.pi/.36)*.010*ss(17.2,17.6,row[s]); hgt+=rib
    # ------------------------------------------------ colours
    aoS=np.clip(ao_/.80,0,1); shade=np.clip(g,.38,1.35)**.95*np.clip(lo,.55,1.35)**.50*(.80+.20*aoS); alb=BASE*shade[...,None]; cool=np.clip(1-shade,0,1)[...,None]; alb*=1-cool*np.array([.05,.045,.0]); own=(rgb*np.clip(g/np.maximum(g_,1e-3),.3,1.1)[...,None])*(.90+.10*aoS)[...,None]; alb=np.where(full[...,None]>0,own*GAIN,alb*GAIN)
    s=pt==5; from tex_skin import seg; P_=Pd[s][:,:2]; ln=np.zeros(s.sum())      # inside of the hood, with the few drawn folds on both sides of the neck
    for pts,w_ in (([(-7.2,133.6),(-4.9,133.05),(-3.4,132.95)],.10),([(-7.2,132.7),(-5.6,132.98),(-3.6,132.80)],.09),([(-7.2,132.2),(-5.2,132.35),(-3.7,132.70)],.09),([(3.3,132.75),(4.9,132.45),(6.8,131.75)],.10),([(3.9,132.72),(5.4,132.62),(7.,132.55)],.08),([(4.7,132.85),(5.8,133.1),(7.,133.15)],.09)): ln=np.maximum(ln,seg(P_,pts,w_)[0])
    ln*=Pd[s][:,2]<6; alb[s]=(LIN*(.62+.50*aoS[s][:,None]))*(1-.62*ln)[:,None]; rough[s]=.92
    s=pt==6; r=row[s]; alb[s]=BASE*(1-.42*ss(.5,3,r))[:,None]
    import cords; s=pt>=7; tip=col[s]>.5; alb[s]=CORDC; q=col[s]; rough[s]=np.where(tip,.34,.8); metal[s]=np.where(tip,.85,0); alb[s]=np.where(tip[:,None],np.array([.62,.62,.64]),CORDC*np.ones((s.sum(),1)))
    ln=np.zeros(s.sum())
    for sg_,L_ in cords.STROKES.items():
        for pts,w_ in L_: ln=np.maximum(ln,seg(Pa[s][:,:2],pts,w_)[0]*(Pa[s][:,0]*sg_>0)*(Na[s][:,2]>.2))
    alb[s]*=(1-.40*ln)[:,None]; q_=np.interp(Pa[s][:,1],[112.5,117.5],[.86,1.]); alb[s]*=np.where(tip,1,q_)[:,None]
    n=height_to_normal(hgt,px_,px_,mask); nn=(n*.5+.5)
    P_=int(px_*.45); alb=bleed(alb,mask,P_,BASE*.9); nn=bleed(nn,mask,P_,[.5,.5,1]); orm=bleed(np.stack([.35+.65*aoS,rough,metal],-1),mask,P_,[1,.86,0])
    return m,alb,nn,orm
if __name__=='__main__':
    import os; m,alb,nn,orm=paint(); D='../../viewer/assets/'; os.makedirs(D,exist_ok=True); save(D+'hoodie_albedo.jpg',alb,88); half=lambda a:cv2.resize(a,(1024,1024),interpolation=cv2.INTER_AREA); h=half(nn)*2-1; h/=np.linalg.norm(h,axis=-1,keepdims=True); save(D+'hoodie_normal.jpg',h*.5+.5,86,True); save(D+'hoodie_orm.jpg',half(orm),82)
    for f in ('albedo','normal','orm'): print(f,os.path.getsize(D+f'hoodie_{f}.jpg')//1024,'KB')
    cv2.imwrite(S+'th.png',np.hstack([cv2.resize(cv2.imread(D+f'hoodie_{f}.jpg'),(1100,1100),interpolation=cv2.INTER_AREA) for f in ('albedo','normal')]))
