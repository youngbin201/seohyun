"""shorts, cotton panties and bra: cut from the body along smooth border curves, lifted off, pulled taut, edged with a folded trim"""
from hoodB import *
from scipy.interpolate import PchipInterpolator as PI
BW=B['W']; BA=B['wa']
LC=(8.35,-.35)
def legang(P): return np.degrees(np.arctan2(P[:,2]-LC[1],abs(P[:,0])-LC[0]))
def periodic(kn):
    k=np.array(sorted(kn),float); x=np.r_[k[:,0]-360,k[:,0],k[:,0]+360]; return PI(x,np.tile(k[:,1],3))
def clip(V,F,f,A=()):
    """part with f>0 of a triangle mesh; new border points sit exactly on f=0"""
    s=f>0; n=len(V); cache={}; add=[]; c=s[F].sum(1); out=[tuple(t) for t in F[c==3]]
    def cut(a,b):
        k=(min(a,b),max(a,b))
        if k not in cache: t=f[k[0]]/(f[k[0]]-f[k[1]]); cache[k]=n+len(add); add.append((k[0],k[1],min(max(t,.03),.97)))
        return cache[k]
    for t in F[(c>0)&(c<3)]:
        poly=[]
        for i in range(3):
            a,b=int(t[i]),int(t[(i+1)%3])
            if s[a]: poly.append(a)
            if s[a]!=s[b]: poly.append(cut(a,b))
        for i in range(1,len(poly)-1): out.append((poly[0],poly[i],poly[i+1]))
    I=np.array([(a,b) for a,b,_ in add]); t=np.array([q for *_,q in add])[:,None]; mix=lambda a:np.concatenate([a,a[I[:,0]]*(1-t)+a[I[:,1]]*t]); F2=np.array(out); u,inv=np.unique(F2,return_inverse=True); return mix(V)[u],inv.reshape(F2.shape),[mix(a)[u] for a in A]
def bloops(F):
    e={}
    for k in range(3):
        for a,b in zip(F[:,k],F[:,(k+1)%3]): e[(a,b)]=1
    nx={a:b for (a,b) in e if (b,a) not in e}; L=[]
    while nx:
        a=next(iter(nx)); l=[a]; b=nx.pop(a)
        while b!=a and b in nx: l.append(b); b=nx.pop(b)
        L.append(np.array(l))
    return L
def closed(P,ds,sm=1.):
    """even, smooth resampling of a closed curve"""
    from scipy.ndimage import gaussian_filter1d as gf
    Q=np.r_[P,P[:1]]; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q[:,:3],axis=0),axis=1)+1e-7)]; t=np.arange(0,l[-1],.1); q=np.stack([np.interp(t,l,Q[:,k]) for k in range(P.shape[1])],1); q=gf(q,sm/.1,axis=0,mode='wrap') if sm else q; n=max(int(round(l[-1]/ds)),6); i=np.linspace(0,len(q),n,endpoint=False); a=np.floor(i).astype(int); f=(i-a)[:,None]; return q[a]*(1-f)+q[(a+1)%len(q)]*f
def region(f,pad=2.2,sub=1):
    """body patch around a garment, refined once"""
    fv=np.where(BA<.3,f(BX),-99.); q=(fv[BQ]>-pad).all(1)&(BQ[:,3]>=0); Q=BQ[q]; u,inv=np.unique(Q,return_inverse=True); Q=inv.reshape(Q.shape); V=BX[u]; W=BW[u]
    for _ in range(sub): M,Q=cc(len(V),Q); V=M@V; W=M@W
    return V,Q,W
def decimate(V,F,ratio,keep=None):
    """collapse edges with Blender's modifier; border stays"""
    import bpy; me=bpy.data.meshes.new('m'); me.from_pydata(V.tolist(),[],F.tolist()); ob=bpy.data.objects.new('m',me); bpy.context.scene.collection.objects.link(ob); m=ob.modifiers.new('d','DECIMATE'); m.ratio=ratio; m.use_collapse_triangulate=True
    if keep is not None: g=ob.vertex_groups.new(name='k'); [g.add([int(i)],float(w),'REPLACE') for i,w in enumerate(keep) if w>0]; m.vertex_group='k'; m.vertex_group_factor=1.; m.invert_vertex_group=True
    dg=bpy.context.evaluated_depsgraph_get(); e=ob.evaluated_get(dg).to_mesh(); X=np.empty(len(e.vertices)*3); e.vertices.foreach_get('co',X); T=np.empty(len(e.loops),int); e.loops.foreach_get('vertex_index',T); X=X.reshape(-1,3); T=T.reshape(-1,3); bpy.data.objects.remove(ob); return X,T
def carry(P,V,F,A):
    """attributes at the nearest surface points"""
    import trimesh; m=trimesh.Trimesh(V,F,process=False); q,d,t=trimesh.proximity.closest_point(m,P); b=trimesh.triangles.points_to_barycentric(V[F[t]],q); b=np.clip(b,0,1); b/=b.sum(1,keepdims=True); return [(a[F[t]]*b[...,None]).sum(1) if a.ndim==2 else (a[F[t]]*b).sum(1) for a in A]
def trim(P,N,I,w,h=.13,ds=.9,sm=.5,hi=None,out=.07,rows=1):
    """folded edging along a closed border (P points, N surface normals, I inward directions); its outer face follows the cloth"""
    import trimesh; un=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
    A=closed(np.c_[P,N,I],ds,sm); P,N,I=A[:,:3],A[:,3:6],A[:,6:]; T=un(np.roll(P,-1,0)-np.roll(P,1,0)); N=un(N-(N*T).sum(1,keepdims=True)*T); J=np.cross(N,T); J*=np.sign((J*I).sum(1).mean()); m=len(P)
    mesh=trimesh.Trimesh(hi[0],hi[1],process=False)
    def on(a,b):
        """a cm into the cloth measured along it, b cm above it"""
        q=P.copy(); n=N; k=max(int(np.ceil(a/.5)),1)
        for _ in range(k): q=q+J*(a/k); q,_,t=trimesh.proximity.closest_point(mesh,q); bc=trimesh.triangles.points_to_barycentric(hi[0][hi[1][t]],q); n=un((hi[2][hi[1][t]]*bc[...,None]).sum(1))
        return q+n*b
    R=[on(w*.9,-h*.8),P-N*h*.8+J*.03,P-J*out+N*h*.15]+[on(w*(i/rows),h+.03*(i==rows)) if i else P+N*h for i in range(rows+1)]+[on(w+.03,-.05)]
    from scipy.ndimage import gaussian_filter1d as gf
    X=np.stack([gf(r,.7,axis=0,mode='wrap') for r in R],1); k=X.shape[1]; G=np.arange(m*k).reshape(m,k); L=np.roll(G,-1,0); Q=np.stack([G[:,:-1],L[:,:-1],L[:,1:],G[:,1:]],-1).reshape(-1,4); V=X.reshape(-1,3); f=tris(V,Q); nn=normals(V,f)
    if (nn.reshape(m,k,3)[:,3]*N).sum()<0: Q=Q[:,::-1]
    return dict(V=V,Q=Q,m=m,k=k,L=ds)
# ------------------------------------------------------------ shorts: hem from the drawing (angle round the thigh: 0 outside, 90 front, 180 inside, -90 back)
HEM=periodic([(-176,76.25),(-130,76.7),(-90,77.4),(-60,77.9),(-34,78.5),(-19,79.4),(-11,81.2),(-6,83.8),(-1.5,86.6),(2,87.6),(5.5,86.6),(11,84.6),(18,83.0),(30,81.25),(48,79.85),(82,78.4),(117,77.1),(152,76.35),(176,76.2)])
WAIST=97.6
def f_shorts(P):
    t=legang(P); y=P[:,1]; g=(HEM(t+1e-3)-HEM(t-1e-3))/2e-3*180/np.pi/8.4; return np.minimum(np.minimum((y-HEM(t))/np.sqrt(1+g*g),6),WAIST+.5*np.cos(np.arctan2(P[:,0],P[:,2]))*-1-y)
LEGO=periodic([(-178,80.4),(-150,79.9),(-120,79.7),(-90,80.6),(-60,82.5),(-30,84.9),(0,86.7),(30,87.0),(60,86.2),(90,84.2),(115,82.3),(140,80.9),(165,80.4)])
def smax(a,b,k): h=np.clip(.5+.5*(a-b)/k,0,1); return b+(a-b)*h+k*h*(1-h)
def f_panty(P):
    y=P[:,1]; X=abs(P[:,0]); t=legang(P); g=(y-LEGO(t))*.72; ph=np.arctan2(P[:,0],P[:,2]); w=92.2-.7*np.cos(ph); gus=np.minimum(2.5+1.3*st(2.5,8,abs(P[:,2]+.5))-X,(y-78.0-.4*X)*1.2); return np.minimum(smax(g,gus,1.2),w-y)
NECK_B=PI([0,1.5,3.,4.4,5.5,6.3,6.9,7.3,7.7,20],[117.9,118.1,119.0,120.6,122.4,123.9,125.0,125.9,127.2,170]); ARM_B=PI([0,40,43.5,46,49.5,55,63,72,82,96,115,140,180],[170,130.6,127.2,125.2,123.2,121.2,119.2,117.4,116.0,114.7,113.7,113.2,112.9])
BAND=PI([0,40,90,140,180],[107.3,107.4,107.9,108.5,108.8])      # lower edge: the band lies on the ribs right under the fold
def f_bra(P):
    X=abs(P[:,0]); y,z=P[:,1],P[:,2]; ph=np.degrees(np.arctan2(X,z)); low=BAND(ph); top=np.minimum(np.minimum(NECK_B(X)+np.where(z<0,99,0),ARM_B(ph)),125.0); return np.minimum(top-y,y-low)
def un(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def garment(name,f,off,form,ell,ratio,trims,marg=lambda V:np.full(len(V),.14),shape=None):
    from scipy.ndimage import gaussian_filter1d as gf
    V,Q,W=region(f); F=tris(V,Q); N=normals(V,F); X=V+N*off(V)[:,None]; pin=np.unique(np.concatenate(bloops(F))); mg=marg(V)
    def lay(X):
        if form is None: return X
        fm,wf,mm=form; r=np.hypot(X[:,0],X[:,2]); e=hat(np.maximum(fm(X)+mm-r,0)*wf(X),F,6); return X+np.c_[X[:,0],0*r,X[:,2]]/np.maximum(r,1e-6)[:,None]*e[:,None]
    nav=(abs(X[:,0])<2.2)&(abs(X[:,1]-95.)<3.2)&(X[:,2]>4)
    if nav.any(): nav[pin]=False; X=fill(X,umbrella(len(X),Q),nav)
    for k in range(3): X=lay(X); X=fair(X,F,ell(X)*(1,.7,.5)[k],pin=pin); n=normals(X,F); _,e=push(X,n,mg); X=X+n*hat(e,F,8)[:,None]
    if shape is not None: X=X+normals(X,F)*shape(X)[:,None]
    n=normals(X,F); cr=np.exp(-(V[:,0]/2.4)**2)*st(83.,81.,V[:,1]) if name=='panty' else 0.; X2,F2,(V2,W2,N2)=clip(X,F,f(X)*(1-cr)+f(V)*cr,(V,W,n)); u=np.unique(F2); L=[l for l in bloops(F2) if len(l)>12]
    for l in L:
        for _ in range(3): q=gf(X2[l],1.5,axis=0,mode='wrap'); X2[l]=push(q,un(N2[l]),np.full(len(l),float(mg.min())))[0]
    g=dict(name=name,hi=(X2,F2,un(N2)),trims=[],tw=[]); fc=X2[F2].mean(1); tr=cKDTree(fc); base=np.full(len(X2),9.)
    for l in L:
        P=X2[l]; T=np.roll(P,-1,0)-np.roll(P,1,0); nn=N2[l]; J=un(np.cross(nn,T)); q=fc[tr.query(P+J*.4)[1]]; J*=np.sign(((q-P)*J).sum(1).sum()); w,h,ds,sm,rows=trims(P); g['trims'].append(trim(P,nn,J,w,h,ds,sm,g['hi'],rows=rows)); g['tw'].append(w); base=np.minimum(base,cKDTree(closed(P,.15,sm)).query(X2)[0]-(w-(.30 if .7<w<1. else .55 if w>1.4 and name=='bra' else .13)))
    X3,F3,(V3,W3,N3,f3)=clip(X2,F2,base,(V2,W2,N2,f(X2)[:,None])); keep=np.zeros(len(X3))
    for l in bloops(F3): keep[l]=1
    Y,T=decimate(X3,F3,ratio,keep); g['V'],g['F']=Y,T; g['N'],g['W'],g['f'],g['rest']=carry(Y,X3,F3,[un(N3),W3,f3[:,0],V3]); g['N']=un(g['N'])
    for t in g['trims']: t['N'],t['W'],t['rest']=carry(t['V'],X2,F2,[un(N2),W2,V2]); t['smooth']=un(t['N'])
    print(name,'patch',len(F2),'->',len(T),'trims',[2*len(t['Q']) for t in g['trims']]); return g
CROT=np.array([-0.,78.6])
def rays(P):
    """folds that fan out from the crotch over the front of the shorts, as in the drawing"""
    x,y=P[:,0],P[:,1]-78.2; a=np.degrees(np.arctan2(y,x)); r=np.hypot(x,y); w=st(1.2,3.,r)*st(13.5,8.,r)*(P[:,2]>0); D=0*r
    for a0,wd,h in ((22,5,.16),(38,5,.20),(55,6,.16),(74,5,.10),(104,5,.10),(124,6,.17),(141,5,.20),(158,5,.15)): d=(a-a0)/wd; D+=h*(np.exp(-d*d)-.6*np.exp(-(d-1.7)**2)-.6*np.exp(-(d+1.7)**2)*.4)
    z=P[:,2]; ab=np.degrees(np.arctan2(y,abs(x))); D2=0*r
    for a0,wd,h in ((24,6,.12),(46,7,.10)): d=(ab-a0)/wd; D2+=h*(np.exp(-d*d)-.5*np.exp(-(d-1.7)**2))
    ph=np.arctan2(P[:,0],P[:,2]); ga=.07*(np.sin(ph*34+1.3*np.sin(ph*5))+.6*np.sin(ph*21+1.))*st(86.5,92.,P[:,1]); return D*w+D2*st(1.,3.,r)*st(12.,7.,r)*(z<-1)+ga
def shorts():
    fm=Form(78.,99.); t=lambda P:legang(P); inn=lambda P:st(118,150,abs(t(P)))*st(83,79.5,P[:,1])
    off=lambda P:(.42+.35*st(86,79,P[:,1]))*(1-inn(P))+.17*inn(P)+.75*np.exp(-((t(P)+15)/11)**2)*st(86,80.5,P[:,1])+.2*np.exp(-((t(P)-14)/9)**2)*st(86,81,P[:,1])
    return garment('shorts',f_shorts,off,(fm,lambda P:st(80.5,84.5,P[:,1])*.85*st(97.5,95,P[:,1]),.30),lambda P:1.4+1.4*np.exp(-(P[:,0]/3.4)**2)*st(80,84,P[:,1])-.6*st(82,78,P[:,1]),.26,lambda P:(.84,.11,1.05,.55,1) if P[:,1].mean()<92 else (2.8,.12,1.6,.8,2),marg=lambda P:.28-.14*inn(P),shape=rays)
def panty():
    fm=Form(79.,99.); return garment('panty',f_panty,lambda P:.125+.09*st(0.,1.6,f_panty(P)),(fm,lambda P:st(80.,84.,P[:,1])*.5*st(94,91.5,P[:,1]),.12),lambda P:.8+1.3*np.exp(-(P[:,0]/2.6)**2)-1.75*np.exp(-(P[:,0]/3.)**2)*st(84.,81.,P[:,1]),.34,lambda P:(1.2,.10,1.05,.8,1) if abs(P[:,0].mean())<3 else (.6,.10,1.05,.6,1),marg=lambda P:.115+.04*st(0.,1.6,f_panty(P)))
def bra():
    """soft cotton: every side lies in its own cup; the cloth only bridges the narrow valley between them, most at the neckline and hardly at the band"""
    fm=Form(103.,129.,hang=False); val=lambda P:np.where(P[:,2]>0,np.exp(-(P[:,0]/3.0)**4)*(.12+.42*st(110.4,117.4,P[:,1])),0.)
    g=garment('bra',f_bra,lambda P:.13+.08*st(0.,1.6,f_bra(P)),(fm,val,.03),lambda P:.38+.75*np.exp(-(P[:,0]/2.6)**2),.70,lambda P:(1.35,.10,1.05,.7,1) if P[:,1].mean()<110.5 else (.6,.10,1.05,.7,1),marg=lambda P:.115+.04*st(0.,1.6,f_bra(P)),shape=pulls); g['straps']=[strap(g,sg) for sg in (1,-1)]; return g
def pulls(P):
    """small folds of stretched cotton: from the strap into the cup, from the side towards the foremost part, and across the valley"""
    X=abs(P[:,0]); y,z=P[:,1],P[:,2]; o=0*X
    def fan(cx,cy,a0,wd,h,r0,r1,r2,r3): nonlocal o; dx,dy=X-cx,y-cy; r=np.hypot(dx,dy); a=np.degrees(np.arctan2(dy,dx)); d=((a-a0+180)%360-180)/wd; o=o+h*(np.exp(-d*d)-.5*np.exp(-(d-1.6)**2)-.5*np.exp(-(d+1.6)**2))*st(r0,r1,r)*st(r3,r2,r)
    for a0,h in ((-114,.06),(-98,.08),(-82,.06)): fan(6.9,125.9,a0,5.5,h,1.4,2.6,4.,7.)
    s=np.where(z>-1,1.,0.); q=o*s; o=0*X
    ph=np.degrees(np.arctan2(X,z+1.5)); u=(ph-80)*.15; v=y-113.8
    for k,(a0,h) in enumerate(((150,.08),(166,.10),(183,.08))): r=np.hypot(u,v); a=np.degrees(np.arctan2(v,u))%360; d=(a-a0)/6.; q=q+h*(np.exp(-d*d)-.5*np.exp(-(d-1.6)**2)-.5*np.exp(-(d+1.6)**2))*st(.8,1.8,r)*st(5.5,2.8,r)*st(20,40,ph)
    return q+.05*np.cos((y-115.9)*2*np.pi/1.7)*np.exp(-(X/1.5)**2)*st(110.9,112.4,y)*st(118.7,117.3,y)*(z>0)
STRAP=[(6.6,123.2,8.2),(6.95,124.8,6.6),(7.45,126.6,5.0),(7.95,128.4,3.2),(8.15,129.8,.6),(7.95,129.8,-2.6),(7.6,127.4,-5.4),(7.0,122.5,-7.4),(6.7,117.6,-7.0),(6.45,114.0,-6.2),(6.35,111.9,-5.7)]
def strap(g,sg,w=1.15,h=.11,n=34):
    """shoulder strap: lies on the body, bridges its hollows, ends under the edging of cup and band"""
    P=CS(np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.array(STRAP),axis=0),axis=1))],np.array(STRAP)*[sg,1,1]); l=P.x[-1]; p=P(np.linspace(0,l,90)); cup=g['hi'][0]; tr=cKDTree(cup)
    def sur(p): d,i=BT.query(p,k=6); q=1/(d+.2)**2; q/=q.sum(1,keepdims=True); return (BX[i]*q[...,None]).sum(1),un((BN[i]*q[...,None]).sum(1))
    for _ in range(12):
        c,n_=sur(p); p=p+n_*(.16-((p-c)*n_).sum(1))[:,None]; q=p.copy(); q[1:-1]=.25*p[:-2]+.5*p[1:-1]+.25*p[2:]; p=q
    for _ in range(60):
        q=p.copy(); q[1:-1]=.5*(p[:-2]+p[2:]); c,n_=sur(q); q=q+n_*np.maximum(.16-((q-c)*n_).sum(1),0)[:,None]; p[1:-1]=q[1:-1]
    c,N=sur(p); from scipy.ndimage import gaussian_filter1d as gf; N=un(gf(N,3,axis=0,mode='nearest')); i=np.linspace(0,89,n).round().astype(int); p,N=p[i],N[i]; T=un(np.gradient(p,axis=0)); N=un(N-(N*T).sum(1,keepdims=True)*T); J=np.cross(T,N); ww=np.interp(np.linspace(0,1,n),[0,.06,.15,1],[1.75,1.5,1.2,1.15])/1.15*w; sec=[(-.5,-.02),(-.46,.8),(0.,1.),(.46,.8),(.5,-.02)]; q_=np.linspace(0,1,n); hh=h*np.interp(q_,[0,.03,.09,.95,.985,1],[-1.5,.2,1.,1.,.2,-1.5]); V=np.stack([p+J*(a*ww)[:,None]+N*(b*hh+(hh-h))[:,None] for a,b in sec],1); m,k=V.shape[:2]; G=np.arange(m*k).reshape(m,k); Q=np.stack([G[:-1,:-1],G[:-1,1:],G[1:,1:],G[1:,:-1]],-1).reshape(-1,4); V=V.reshape(-1,3); f=tris(V,Q); nn=normals(V,f)
    if (nn.reshape(m,k,3)[:,2]*N).sum()<0: Q=Q[:,::-1]
    A=carry(V,BX,BF,[BW,BX]); return dict(V=V,Q=Q,m=m,k=k,L=np.linalg.norm(np.diff(p,axis=0),axis=1).mean(),W=A[0],rest=A[1],smooth=np.repeat(N,k,0))
def view(g,col,tc):
    m=[dict(V=g['V'],F=g['F'],N=g['N'],color=np.array(col))]
    for t in g['trims']+g.get('straps',[]): f=tris(t['V'],t['Q']); m.append(dict(V=t['V'],F=f,N=normals(t['V'],f),color=np.array(tc)))
    return m
if __name__=='__main__':
    import rast,sys; from rast import sheet; import cmpc; S='../out/r/'; w=sys.argv[1]; g=globals()[w](); pickle.dump(g,open(w+'.pkl','wb')); b=dict(V=BX,F=BF,N=BN,color=(.95,.8,.72)); m=view(g,*dict(shorts=((.20,.19,.20),(.9,.9,.9)),panty=((.86,.85,.84),(.78,.77,.77)),bra=((.86,.85,.84),(.78,.77,.77)))[w]); [q.update(color=np.array((.22,.21,.22))) for q in m[1:] if w=='shorts' and q['V'][:,1].mean()>90]
    c,s=dict(shorts=((0,86,0),36),panty=((0,86,0),36),bra=((0,117,0),36))[w]
    sheet([rast.render(m+[b],a,e,center=c,span=s,size=(760,680),mode='clay',persp=.002) for a,e in ((0,0),(40,5),(90,0),(180,0),(140,-15),(20,-30))],3,S+w+'.png')
    if w=='shorts': cmpc.cmp(m+[b],0,84,30,'shorts_c.png',size=(900,700))
