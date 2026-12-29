"""Small numba software rasteriser for fast clay / depth / normal previews of the meshes being sculpted."""
import numpy as np, numba as nb, cv2
@nb.njit(cache=True,fastmath=True)
def _rast(P,F,N,C,W,H,zb,nb_,cb,eb,EF,wid):
    for t in range(F.shape[0]):
        a,b,c=F[t,0],F[t,1],F[t,2]
        x0,y0,z0=P[a]; x1,y1,z1=P[b]; x2,y2,z2=P[c]
        A=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if A==0 or not (abs(A)<1e12): continue
        mnx=max(0,int(np.floor(min(x0,x1,x2)))); mxx=min(W-1,int(np.ceil(max(x0,x1,x2))))
        mny=max(0,int(np.floor(min(y0,y1,y2)))); mxy=min(H-1,int(np.ceil(max(y0,y1,y2))))
        iA=1.0/A
        l0=np.hypot(x2-x1,y2-y1)+1e-9; l1=np.hypot(x0-x2,y0-y2)+1e-9; l2=np.hypot(x1-x0,y1-y0)+1e-9
        aA=abs(A)
        for y in range(mny,mxy+1):
            for x in range(mnx,mxx+1):
                px=x+0.5; py=y+0.5
                w0=((x1-px)*(y2-py)-(x2-px)*(y1-py))*iA
                w1=((x2-px)*(y0-py)-(x0-px)*(y2-py))*iA
                w2=1-w0-w1
                if w0<-1e-6 or w1<-1e-6 or w2<-1e-6: continue
                z=w0*z0+w1*z1+w2*z2
                if z<zb[y,x]:
                    zb[y,x]=z
                    for k in range(3):
                        nb_[y,x,k]=w0*N[a,k]+w1*N[b,k]+w2*N[c,k]
                        cb[y,x,k]=w0*C[a,k]+w1*C[b,k]+w2*C[c,k]
                    e=0
                    if wid>0:
                        if EF[t,0] and w0*aA/l0<wid: e=1
                        if EF[t,1] and w1*aA/l1<wid: e=1
                        if EF[t,2] and w2*aA/l2<wid: e=1
                    eb[y,x]=e
def vnormals(V,F):
    fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); n=np.zeros_like(V)
    for k in range(3): np.add.at(n,F[:,k],fn)
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-20)
def tri(F):
    """quads (with -1 for tris) -> triangles + real edge flags"""
    F=np.asarray(F)
    if F.shape[1]==3: return F,np.ones((len(F),3),bool)
    q=F[:,3]>=0; T=[F[:,[0,1,2]],F[q][:,[0,2,3]]]
    e0=np.ones((len(F),3),bool); e0[q,1]=False   # edge opposite vertex1 is 2-0 (diagonal)
    e1=np.ones((q.sum(),3),bool); e1[:,2]=False  # edge opposite vertex2(3) is 0-2 (diagonal)
    return np.vstack(T),np.vstack([e0,e1])
def tri_best(V,F):
    """like tri(), but every quad is split along the diagonal that gives the flatter pair of triangles"""
    F=np.asarray(F).copy(); q=np.where(F[:,3]>=0)[0]; a,b,c,d=[V[F[q,k]] for k in range(4)]
    def n(p,q_,r): v=np.cross(q_-p,r-p); return v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-12)
    s1=(n(a,b,c)*n(a,c,d)).sum(1)-.02*np.linalg.norm(a-c,axis=1)/np.maximum(np.linalg.norm(b-d,axis=1),1e-9); s2=(n(b,c,d)*n(b,d,a)).sum(1)-.02*np.linalg.norm(b-d,axis=1)/np.maximum(np.linalg.norm(a-c,axis=1),1e-9)
    w=q[s2>s1]; F[w]=F[w][:,[1,2,3,0]]; return F
def cam(az,el):
    """az=0 looks at the front (+Z), az=90 shows the character's left side (+X); el>0 camera above"""
    a,e=np.radians(az),np.radians(el); f=np.array([np.sin(a)*np.cos(e),np.sin(e),np.cos(a)*np.cos(e)]) # towards camera
    r=np.array([np.cos(a),0,-np.sin(a)]); u=np.cross(f,r); return np.stack([r,u,f])
def render(meshes,az=0,el=0,center=(0,0,0),span=0.3,size=(500,500),ss=2,mode='clay',persp=0.0,wire=0,bg=(.18,.18,.2),light=None,cull=False):
    """meshes: list of dict(V,F,N?,color?); span = world height of the view; persp = 1/distance (0 -> ortho)"""
    W,H=size[0]*ss,size[1]*ss; R=cam(az,el); c=np.asarray(center,float)
    zb=np.full((H,W),1e9); nn=np.zeros((H,W,3)); cb=np.zeros((H,W,3)); eb=np.zeros((H,W),np.uint8)
    for m in meshes:
        V=np.asarray(m['V'],float); F,EF=m.get('_tri') or tri(m['F']); 
        N=m.get('N'); N=vnormals(V,F) if N is None else N
        col=np.asarray(m.get('color',(.8,.8,.8)),float); C=np.broadcast_to(col,V.shape).astype(float) if col.ndim==1 else col
        p=(V-c)@R.T; k=H/span
        if persp>0: s=1/(1-p[:,2]*persp); 
        else: s=1.0
        P=np.stack([W/2+p[:,0]*k*s,H/2-p[:,1]*k*s,-p[:,2]],1)
        _rast(P,F.astype(np.int64),(N@R.T).astype(float),C.copy(),W,H,zb,nn,cb,eb,EF,float(wire*ss) if m.get('wire',True) else 0.)
    hit=zb<1e8; n=nn/np.maximum(np.linalg.norm(nn,axis=2,keepdims=True),1e-9)
    fl=n[...,2:3]<0; n=np.where(fl,-n,n) if not cull else n
    if mode=='clay':
        L=light or [((-.45,.6,.65),.75,(1,.97,.93)),((.8,.1,.45),.28,(.85,.92,1)),((0,-.6,.5),.12,(1,.9,.85))]
        out=np.zeros((H,W,3))+.13*cb
        for d,i,co in L:
            d=np.array(d)/np.linalg.norm(d); out+=cb*np.array(co)*(i*np.clip((n@d),0,1)[...,None])
        h=np.array([-.3,.5,1.]); h/=np.linalg.norm(h); out+=.10*np.clip(n@h,0,1)[...,None]**40
        out=np.where(fl,out*.45,out)
    elif mode=='normal': out=n*.5+.5
    elif mode=='flat': out=cb
    elif mode=='toon':
        d=np.array([-.5,.55,.65]); d/=np.linalg.norm(d); l=np.clip(((n@d)-.12)/.06,0,1)[...,None]; out=cb*(l+(1-l)*np.array([.80,.62,.62]))
    elif mode=='depth':
        z=-zb; a,b=z[hit].min(),z[hit].max(); g=np.where(hit,(z-a)/(b-a+1e-9),0); out=np.dstack([g]*3)
    if wire: out=np.where(eb[...,None]>0,out*.25,out)
    out=np.where(hit[...,None],out,np.array(bg))
    if mode!='depth' and mode!='normal' and mode!='flat': out=np.clip(out,0,1)**(1/1.15)
    im=(np.clip(out,0,1)*255).astype(np.uint8)
    if ss>1: im=cv2.resize(im,size,interpolation=cv2.INTER_AREA)
    return im
def sheet(ims,cols,path=None,labels=None):
    h,w=ims[0].shape[:2]; r=(len(ims)+cols-1)//cols; S=np.zeros((r*h,cols*w,3),np.uint8)
    for i,im in enumerate(ims):
        im=im.copy()
        if labels: cv2.putText(im,str(labels[i]),(6,18),cv2.FONT_HERSHEY_SIMPLEX,.5,(255,230,0),1,cv2.LINE_AA)
        S[(i//cols)*h:(i//cols+1)*h,(i%cols)*w:(i%cols+1)*w]=im
    if path: cv2.imwrite(path,S[...,::-1])
    return S
def load_obj(p):
    V=[];F=[];G=[];g='';VT=[];FT=[]
    for l in open(p):
        t=l.split()
        if not t: continue
        if t[0]=='v': V.append([float(x) for x in t[1:4]])
        elif t[0]=='vt': VT.append([float(x) for x in t[1:3]])
        elif t[0]=='g': g=t[1] if len(t)>1 else ''
        elif t[0]=='f':
            i=[int(x.split('/')[0])-1 for x in t[1:]]; ft=[int(x.split('/')[1])-1 if '/' in x and x.split('/')[1] else -1 for x in t[1:]]
            F.append((i+[-1])[:4]); FT.append((ft+[-1])[:4]); G.append(g)
    return np.array(V),np.array(F),np.array(G),np.array(VT),np.array(FT)
