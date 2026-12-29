"""head meshes for export with all expression shapes: face skin, drawn lines (lashes, brows, creases, mouth), eyes, inside of the mouth"""
from facerig2 import *; import skinmesh; from mesh2 import tris,normals
unit=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
r=rig(); FC=r.fc; V0=r.V; F0=r.F
# ------------------------------------------------------------ lower lid: the smooth skin rolls back .4 cm behind the cheek before it reaches the eye. Two thirds of that step are taken
# out (the same shift for every point at the same place), so that the eye still meets its drawn line when the face is seen from above
_lo=V0[r.lo]; _lo=_lo[np.argsort(_lo[:,0])]; _k=np.where((normals(V0,F0)[:,2]>.10)&(V0[:,0]>.4)&(V0[:,0]<9)&(V0[:,1]>140)&(V0[:,1]<150.5)&(V0[:,2]>0))[0]; ylow=lambda x:np.interp(x,_lo[:,0],_lo[:,1])
from scipy.interpolate import LinearNDInterpolator as _LI
DOLD=(lambda f:lambda x,y:np.nan_to_num(f(x,y),nan=-99.))(_LI(V0[_k][:,:2],V0[_k][:,2])); _x=np.linspace(2.3,6.2,60); _w=gf(np.maximum(DOLD(_x,ylow(_x)-.19)-np.interp(_x,_lo[:,0],_lo[:,2]),0),4,mode='nearest'); _z=np.interp(_x,_lo[:,0],_lo[:,2])+_w; near=lambda x:.68*st(2.3,3.1,x)*st(6.35,5.9,x)
def flush(P):
    """how far a skin point moves forward"""
    x=abs(P[:,0]); y=P[:,1]; b=ylow(x); return near(x)*np.maximum(np.interp(x,_x,_z)-P[:,2],0)*st(b-.34,b-.20,y)*st(b+.12,b+.05,y)*(P[:,2]>0)
FL0=flush(V0); V0[:,2]+=FL0
eyefwd=lambda x,y:(near(x)*np.interp(x,_x,_w)+.10*st(2.3,3.1,x)*st(6.35,5.9,x))*st(.62,.08,y-ylow(x))      # the lower part of the eye follows
def quadgrid(m,n,off=0): i=(np.arange(m-1)[:,None]*n+np.arange(n-1)[None]).ravel()+off; return np.stack([i,i+1,i+n+1,i+n],1)
# ------------------------------------------------------------ all skin shapes on the head points
SH={}
for k in list(EY)+list(CL): L=r.lids(k); SH['e_'+k+'_L']=L; SH['e_'+k+'_R']=r.mirror(L)
for k in MO: SH['m_'+k]=r.lips(k)
LD={k:r.limit(D) for k,D in SH.items()}   # displacement of the drawn surface
shutk=lambda k:next((q for q in CL if k in('e_'+q+'_L','e_'+q+'_R')),None)
for k in LD:
    if shutk(k): LD[k][:,2]-=FL0*(V0[:,0]*(1 if k.endswith('_L') else -1)>0)      # a shut lid lies where it always lay
# ------------------------------------------------------------ binding of lines to the skin
fn=np.cross(V0[F0[:,1]]-V0[F0[:,0]],V0[F0[:,2]]-V0[F0[:,0]]); FR=F0[(fn[:,2]>0)&(V0[F0][:,:,2].mean(1)>2.)]; TC=cKDTree(V0[FR].mean(1)[:,:2]); NV=normals(V0,F0)
def bind(x,y,k=40):
    p=np.stack([x,y],1); _,c=TC.query(p,k=k); t=FR[c]; a,b,d=[V0[t[:,:,i]][:,:,:2] for i in range(3)]; v0,v1,v2=b-a,d-a,p[:,None]-a; den=v0[...,0]*v1[...,1]-v0[...,1]*v1[...,0]; den=np.where(abs(den)<1e-9,1e-9,den); w1=(v2[...,0]*v1[...,1]-v2[...,1]*v1[...,0])/den; w2=(v0[...,0]*v2[...,1]-v0[...,1]*v2[...,0])/den; w0=1-w1-w2; m=np.minimum(np.minimum(w0,w1),w2); z=w0*V0[t[:,:,0],2]+w1*V0[t[:,:,1],2]+w2*V0[t[:,:,2],2]; s=np.where(m>-1e-4,z,-1e3+m); i=s.argmax(1); q=np.arange(len(p)); w=np.clip(np.stack([w0[q,i],w1[q,i],w2[q,i]],1),0,1); w/=w.sum(1,keepdims=True); return t[q,i],w
at=lambda b,A:(A[b[0]]*b[1][...,None]).sum(1)
class Lines:
    def __init__(s): s.V=[];s.Q=[];s.C=[];s.p=[];s.M={k:[] for k in list(LD)+['b_up_L','b_down_L','b_angry_L','b_sad_L','b_flat_L','b_up_R','b_down_R','b_angry_R','b_sad_R','b_flat_R']}; s.n=0
    def add(s,P,Q,C,part,mo,mirror=True):
        """one strip for her left side; mo: name without side -> displacement"""
        for sg in ((1,-1) if mirror else (1,)):
            g=np.array([sg,1,1.]); s.V.append(P*g); s.Q.append((Q if sg>0 else Q[:,::-1])+s.n); s.C.append(C); s.p.append(np.full(len(P),part)); s.n+=len(P)
            for k in s.M:
                side=k[-2:]; b=k[:-2] if side in('_L','_R') else k
                if side in('_L','_R') and mirror: d=mo.get(b) if (side=='_L')==(sg>0) else None
                else: d=mo.get(k if not mirror else b)
                s.M[k].append(np.zeros_like(P) if d is None else d*g)
def skinline(L,c,w,n,col,off=.05,soft=.022,part=2,mirror=True,al=1.,low=False):
    """soft edged ribbon lying on the skin: c curve (x,y), w(u) width, col(u) colour"""
    p=sp1(c,n); t=np.gradient(p,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); q=np.stack([-t[:,1],t[:,0]],1); q*=np.sign(q[n//2,1]) or 1; u=np.linspace(0,1,n); h=w(u)[:,None]/2; so=np.minimum(soft,h+.006); rw=[h+so,np.maximum(h-so,0),-np.maximum(h-so,0),-h-so]; a=[0,1,1,0]
    P=[];D={}
    for o in rw: x=p+q*o; b=bind(x[:,0],x[:,1]); P.append(at(b,V0)+unit(at(b,NV))*off); [D.setdefault(k,[]).append(at(b,d)) for k,d in LD.items() if abs(d).max()>0]
    C=np.c_[np.tile(col(u),(4,1)),np.repeat(a,n)*255.*al]
    if low:   # one calm sheet: the depth of the skin along the line, smoothed
        z=np.stack([np.maximum(FC.skin(*(p+q*o).T),D0(*(p+q*o).T)) for o in rw]); fit=np.stack([np.polyval(np.polyfit(u,a_,min(2,n-1)),u) for a_ in z]); P=np.concatenate([np.c_[p+q*o,a_] for o,a_ in zip(rw,fit+max((z-fit).max(),0)+off)]); L.add(P,quadgrid(4,n),C,part,ride(P,'low'),mirror); return
    mo={k[:-2] if k.endswith('_L') else k:np.concatenate(v) for k,v in D.items() if not k.endswith('_R')}; L.add(np.concatenate(P),quadgrid(4,n),C,part,mo,mirror)
# ------------------------------------------------------------ lash strips ride on the upper lid border
UL,LL=r.up,r.lo
def frame(P):
    """dense border with a calm tangent"""
    i=np.linspace(0,1,len(P)); t=np.linspace(0,1,241); D=CS(i,P)(t); T=np.gradient(gf(D[:,:2],14,axis=0,mode='nearest'),axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); return D,T,np.stack([-T[:,1],T[:,0]],1)
from scipy.interpolate import LinearNDInterpolator,NearestNDInterpolator
FRONT=np.where((NV[:,2]>.10)&(V0[:,0]>.4)&(V0[:,0]<9)&(V0[:,1]>140)&(V0[:,1]<150.5)&(V0[:,2]>0))[0]
def depth(V): p=V[FRONT]; f=LinearNDInterpolator(p[:,:2],p[:,2]); g=NearestNDInterpolator(p[:,:2],p[:,2]); return lambda x,y:(lambda v:np.where(np.isnan(v),g(x,y),v))(f(x,y))
EYES_=list(EY)+list(CL); B0=dict(up=frame(V0[UL]),lo=frame(V0[LL])); BM={k:dict(up=frame((V0+LD['e_'+k+'_L'])[UL]),lo=frame((V0+LD['e_'+k+'_L'])[LL])) for k in EYES_}; DP={k:depth(V0+LD['e_'+k+'_L']) for k in EYES_}; D0=depth(V0)
def lift(xy,z,P,k,mn=.045):
    """never below the skin of the posed face"""
    s0=D0(P[:,0],P[:,1]); f=DP[k]; top=np.max([f(xy[:,0]+dx,xy[:,1]+dy) for dx,dy in ((0,0),(0,.05),(0,-.05),(0,.10),(0,-.10),(.07,0),(-.07,0))],0) if k in CL else f(xy[:,0],xy[:,1]); return np.maximum(z,top+np.clip(P[:,2]-s0,mn*(1.8 if k in CL else 1),.3))
# the shut eye is drawn directly: middle line of the lash as y(x), its thickness, and where the outer lashes end
SHUT=dict(blink=dict(c=[(1.98,144.32),(2.55,143.87),(3.15,143.59),(3.90,143.44),(4.60,143.45),(5.30,143.60),(5.90,143.82),(6.40,144.02),(7.00,144.22)],tip=(7.02,144.12),s1=((4.95,-1),(5.32,-1),(5.62,143.20)),s2=((6.15,1),(6.50,1),(6.98,144.42))),
          happy=dict(c=[(2.02,143.70),(2.66,144.42),(3.28,144.82),(4.00,144.99),(4.72,144.93),(5.36,144.64),(5.90,144.20),(6.35,143.72),(6.75,143.22)],tip=(6.72,143.12),s1=((4.52,1),(4.98,1),(5.30,145.27)),s2=((6.02,1),(6.35,1),(6.86,143.78))))
def shutline(k): c=np.array(SHUT[k]['c']); f=CS(c[:,0],c[:,1]); return f,f.derivative()
def thick(x): u=(x-2.0)/4.7; return .012+.155*st(.02,.62,u)*st(1.12,.80,u),.030+.085*st(.02,.55,u)*st(1.12,.80,u)      # above, below the line
def edge(k,x,sg):
    f,g=shutline(k); a_,b_=thick(x); s_=g(x); n=np.stack([-s_,np.ones_like(s_)],1)/np.sqrt(1+s_**2)[:,None]; return np.c_[x,f(x)]+n*(np.where(np.asarray(sg)>0,a_,-b_))[:,None]
def on(k,xy,off): return np.c_[xy,lift(xy,np.full(len(xy),-9.),np.c_[xy,np.full(len(xy),-9.)],k)+off]
def ride(P,kind,k_open=None):
    """how a lash moves with each eye shape. band / tail / s1 / s2 = the parts of the upper lash, low = things at the lower border"""
    B=B0['lo' if kind=='low' else 'up']; D=B[0]; i=cKDTree(D[:,:2]).query(P[:,:2])[1]; out={}
    for k in EYES_:
        if k not in CL or kind=='low':
            D1=BM[k]['lo' if kind=='low' else 'up'][0]; mv=D1-D if kind=='low' else gf(D1-D,5,axis=0,mode='nearest'); r_=P+mv[i]; z=lift(r_[:,:2],r_[:,2],P,k)
            if kind=='low': z=r_[:,2]-1.2 if k in CL else r_[:,2]+max((DP[k](r_[:,0],r_[:,1])+.03-r_[:,2]).max(),0)        # lower lines go under the skin when the eye shuts
            if kind=='band': z=np.where(np.arange(len(P))>=180,r_[:,2],z)
            r_=np.c_[r_[:,:2],z]
        elif kind=='band':
            n=30; xa=np.interp(P[:n,0],[2.02,6.90],[2.0,6.80]); xb=np.interp(P[5*n:6*n,0],[2.02,6.20],[2.0,6.46]); A=on(k,edge(k,xa,1),.03); C_=on(k,edge(k,xb,-1),.03); r_=np.concatenate([on(k,A[:,:2]+(C_-A)[:,:2]*f,.03+.028*np.sin(np.pi*f)) for f in BAND]+[C_+[0,.05,-.16]])
        elif kind=='tail':
            A=edge(k,np.array([6.80]),1)[0]; C_=edge(k,np.array([6.46]),-1)[0]; v=np.tile(np.linspace(0,1,11),6)[:,None]; t=np.repeat(BAND,11)[:,None]; t=t+(np.repeat((0,.47,.49,.51,.53,1.),11)[:,None]-t)*st(0,.3,v); e=A+(C_-A)*t; r_=on(k,e+(np.array(SHUT[k]['tip'])-e)*v**.8,.028+(.002+.028*np.sin(np.pi*t[:,0]))*(1-v[:,0]))
        else:
            (x0,s0),(x1,s1),t=SHUT[k][kind]; A,C_=edge(k,np.array([x0,x1]),[s0,s1]); w=np.linspace(0,1,7)[:,None]; t=np.array(t); m=.5*(A+C_); b=(m-edge(k,np.array([.5*(x0+x1)]),-s0)[0])*.35; L=A-b+(t-A+b)*w; R=C_-b+(t-C_+b)*w; r_=on(k,np.concatenate([L,.5*(L+R),R]),.022)
        out['e_'+k]=r_-P
    return out
# ------------------------------------------------------------ brows: own shapes, always on the forehead
BR=dict(up=lambda u:(0*u,.52+.06*np.sin(np.pi*u)),down=lambda u:(-.05+0*u,-.40+.10*u),angry=lambda u:(-.20*(1-u),-.62+.80*u**.9),sad=lambda u:(-.08*(1-u),.55-.95*u),flat=lambda u:(0*u,-.06-.10*np.sin(np.pi*u)+.22*u))
def brow(L):
    n=16; u=np.linspace(0,1,n); w=.055+.115*st(0,.18,u)*st(1.05,.40,u)
    def shp(dx,dy):
        p=sp1(BROW,n)+np.stack([dx,dy],1); t=np.gradient(p,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); q=np.stack([-t[:,1],t[:,0]],1); h=w[:,None]/2; so=np.minimum(.025,h); P=[]
        for o in (h+so,h-so,-h+so,-h-so): x=p+q*o; P.append(np.c_[x,FC.z(x[:,0],x[:,1])+.05])
        return np.concatenate(P)
    P=shp(0*u,0*u); mo={'b_'+k:shp(*f(u))-P for k,f in BR.items()}; col=np.array([22.,18,26]); L.add(P,quadgrid(4,n),np.c_[np.tile(col,(4*n,1)),np.repeat([0,255.,255,0],n)],0,mo)
def eye_z(x,y,clip=False):
    q=lid_loop(200); c=np.array([4.2,144.35]); a=np.arctan2(y-c[1],x-c[0]); qa=np.arctan2(q[:,1]-c[1],q[:,0]-c[0]); o=np.argsort(qa); R=np.interp(a,np.r_[qa[o]-2*np.pi,qa[o],qa[o]+2*np.pi],np.tile(np.hypot(*(q-c).T)[o],3)); rho=np.hypot(x-c[0],y-c[1])/R; z=FC.lid(x,y)-.24-.10*(1-np.minimum(rho,1)**2)-.30*np.maximum(rho-1,0)+eyefwd(x,y); return (np.where(rho>1.2,np.minimum(z,FC.z(x,y)-.07),z) if clip else z),rho
def rim(L):
    """thickness of the lids: from the border back to the eye"""
    l=np.r_[UL,LL[::-1][1:]]; n=len(l); nu=len(UL)
    def shp(V): p=V[l]; d=p[:,:2]-[4.2,144.35]; q=p[:,:2]+unit(d)*.04; return np.r_[p,np.c_[q,eye_z(q[:,0],q[:,1])[0]-.05]]
    P=shp(V0); mo={'e_'+k:shp(V0+LD['e_'+k+'_L'])-P for k in EYES_}; c=np.where((np.arange(n)<nu)[:,None],np.array([12.,8,12]),np.array([246.,190,174])); c=c+(np.array([150.,92,86])-c)*((np.arange(n)<nu)*st(2.75,2.1,V0[l][:,0]))[:,None]; c[nu-1]=[70,36,38]; ot=(np.arange(n)>=nu)*st(5.55,5.95,V0[l][:,0]); c=c+(np.array([52.,26,30])-c)*ot[:,None]; L.add(P,quadgrid(2,n),np.c_[np.tile(c,(2,1)),np.full(2*n,255.)],3,mo)
tap=lambda a,b,w:(lambda u:w*np.minimum(1,np.minimum((u+.02)/a,(1.02-u)/b))**.7); con=lambda *c:(lambda u:np.tile(np.array(c,float),(len(u),1)))
def lower(L):
    """dark line under the eye and the small red ticks beside it"""
    skinline(L,LOWLINE,tap(.35,.35,.115),12,lambda u:np.array([24.,17,34])+(np.array([150.,72,68])-np.array([24.,17,34]))*np.maximum(st(.30,.0,u),st(.72,1.,u))[:,None],off=.03,low=True)
    for a,b in TICKS: skinline(L,[a,((a[0]+b[0])/2,(a[1]+b[1])/2+.01),b],tap(.4,.4,.105),5,con(172,44,42),low=True)
def lines():
    L=Lines(); parts=build(FC); rim(L); lower(L); lh=[(np.c_[P[:,:2],P[:,2]+np.maximum(D0(P[:,0],P[:,1])-DOLD(P[:,0],P[:,1]),0)*(DOLD(P[:,0],P[:,1])>0)],Q,C) for P,Q,C in parts['lash']]; P,Q,C=lh[0]; L.add(P,Q,np.c_[C,np.full(len(P),255.)],1,ride(P,'band')); P,Q,C=lh[1]; L.add(P,Q,np.c_[C,255-70*np.tile(np.linspace(0,1,11),6)**3],1,ride(P,'tail'))
    for i,(P,Q,C) in enumerate(lh[2:]): L.add(P,Q,np.c_[C,np.full(len(P),255.)],1,ride(P,('s1','s2')[i]))
    skinline(L,CREASE,lambda u:(.128-.06*u)*np.minimum(1,np.minimum((u+.05)/.12,(1.02-u)/.45))**.8,14,lambda u:np.array([106.,38,30])+(np.array([190.,120,102])-np.array([106.,38,30]))*st(.45,1.,u)[:,None])
    brow(L); skinline(L,[(-.115,141.47),(-.105,141.24),(-.09,141.02)],lambda u:.052*np.minimum(1,np.minimum(u/.2+.3,(1-u)/.2+.5)),5,con(208,92,92),off=.03,mirror=False,soft=.012)
    # mouth: one half line above the border, one below; they part when the mouth opens. Always the same width, taken from the posed border
    LIP=np.where((NV[:,2]>.05)&(abs(V0[:,0])<4.2)&(V0[:,1]>135.2)&(V0[:,1]<141.6)&(V0[:,2]>3))[0]
    def dep(V): p=V[LIP]; f=LinearNDInterpolator(p[:,:2],p[:,2]); g=NearestNDInterpolator(p[:,:2],p[:,2]); return lambda q:(lambda v:np.where(np.isnan(v),g(q[:,0],q[:,1]),v))(f(q[:,0],q[:,1]))
    n=25; u=np.linspace(0,1,n); al0=abs(2*u-1); w=(.030+(.036+.038*np.exp(-((al0-.70)/.24)**2))*st(0,.06,u)*st(1,.94,u))/2; al=abs(2*u-1)
    for l,sg in ((r.mu,1),(r.ml,-1)):
        idx=np.linspace(0,len(l)-1,n)
        def rows(V,op=0):
            q=CS(np.arange(len(l)),V[l])(idx); t=np.gradient(gf(q[:,:2],.8,axis=0,mode='nearest'),axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); nq=np.stack([t[:,1],-t[:,0]],1)*sg; f=dep(V); R=[]
            for o,h in ((-.022-.024*op,.03+.02*op),(w*(1-.35*op)-.006,.035+.03*op),(w*(1-.35*op)+.012,.03+.02*op)): x=q[:,:2]+nq*np.broadcast_to(o,n)[:,None]; R.append(np.c_[x,np.maximum(f(x),q[:,2]-.02)+h])
            return np.concatenate([np.c_[q[:,:2],q[:,2]-.01] if op else R[0]]+R)   # first row: ties the raised line to the border of an open mouth
        P=rows(V0); mo={k:rows(V0+d,'l' in MO[k[2:]])-P for k,d in LD.items() if k[0]=='m'}; col=np.array([96.,30,36])+(np.array([72.,14,24])-np.array([96.,30,36]))*st(.25,.6,al)[:,None]; Q=quadgrid(4,n); Q=Q if sg<0 else Q[:,::-1]; L.add(P,Q,np.c_[np.tile(col,(4,1)),np.repeat([255.,255,255,0],n)],2,mo,False)
    V=np.concatenate(L.V); Q=np.concatenate(L.Q); T=tris(V,Q); T=T.reshape(2,-1,3).transpose(1,0,2).reshape(-1,3); M={k:np.concatenate(v) for k,v in L.M.items()}; M={k:v for k,v in M.items() if abs(v).max()>1e-4}; return dict(name='lines',V=V,T=T,N=np.tile([0,0,1.],(len(V),1)),uv=np.zeros((len(V),2)),color=np.concatenate(L.C)/255,part=np.concatenate(L.p),morph=M)
def eyes():
    V=[];T=[];uv=[];p=[];M={k:[] for k in ('look_L','look_R','look_U','look_D','look_S')}; off=0; c=np.array([4.2,144.35])
    def polar(P,na,nr): F=[]; i=np.arange(na); j=(i+1)%na; F.append(np.stack([np.zeros(na,int),1+i,1+j],1)); [F.extend([np.stack([1+a*na+i,1+(a+1)*na+i,1+(a+1)*na+j],1),np.stack([1+a*na+i,1+(a+1)*na+j,1+a*na+j],1)]) for a in range(nr-1)]; return np.concatenate(F)
    for sg in (1,-1):
        g=np.array([sg,1,1.]); q=lid_loop(33)[:-1]; ks=(.4,.72,.87,1.,1.28); xy=np.concatenate([c[None]]+[c+(q-c)*k for k in ks]); z,rho=eye_z(xy[:,0],xy[:,1],True); P=np.c_[xy,z]; F=polar(P,32,5); fa=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]])[:,2].sum(); F=F if fa*sg>0 else F[:,::-1]
        V.append(P*g); T.append(F+off); uv.append(np.full((len(P),2),.5)); p.append(np.zeros(len(P))); [M[k].append(np.zeros_like(P)) for k in M]; off+=len(P)
        a=np.linspace(0,2*np.pi,32,endpoint=False); rr=(.3,.62,.88,1.); e=np.concatenate([[[0,0]]]+[np.stack([np.cos(a),np.sin(a)],1)*k for k in rr]); ic=np.array([IRIS['cx'],IRIS['cy']])
        def disc(dx,dy,k=1.): xy=ic+e*IRIS['r']*k+[dx,dy]; return np.c_[xy,eye_z(xy[:,0],xy[:,1])[0]+.045]
        P=disc(0,0); F=polar(P,32,4); fa=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]])[:,2].sum(); F=F if fa*sg>0 else F[:,::-1]; V.append(P*g); T.append(F+off); uv.append(np.stack([.5+.5*e[:,0]*sg,.5+.5*e[:,1]],1)); p.append(np.ones(len(P))); off+=len(P)
        for k,o in dict(look_L=(.55*sg,0),look_R=(-.55*sg,0),look_U=(0,.34),look_D=(0,-.40),look_S=(0,-.02,.80)).items(): M[k].append((disc(*o)-P)*g)
    V=np.concatenate(V); T=np.concatenate(T); return dict(name='eyes',V=V,T=T,N=normals(V,T),uv=np.concatenate(uv),part=np.concatenate(p),morph={k:np.concatenate(v) for k,v in M.items()})
TEETH=dict(A=138.95,I=138.72,E=138.84,O=138.98,laugh=138.72,grin=138.74,shout=139.12)          # lower edge of the upper row, when it shows
TLOW=dict(I=138.66,grin=138.68)
TA,TB=13,18
def mouth():
    n=17; ang=np.linspace(0,1,n)
    def ring(V):
        u=CS(np.arange(len(r.mu)),V[r.mu])(np.linspace(0,len(r.mu)-1,n)); l=CS(np.arange(len(r.ml)),V[r.ml])(np.linspace(0,len(r.ml)-1,n)); return np.r_[u,l[::-1][1:-1]]
    def bag(V,k):
        L=ring(V); m=len(L); w=abs(L[:,0]).max(); cy=.5*(L[:n,1].max()+L[n:,1].min()); sgn=np.r_[np.ones(n),-np.ones(m-n)]; sgn[[0,n-1]]=0; h=np.sqrt(np.clip(1-(L[:,0]/w)**2,0,1))*sgn; R=[L-[0,0,.004],L+np.c_[np.sign(L[:,0])*.04*(abs(L[:,0])/w)**3,.05*np.sign(h)*abs(h)**.5,np.full(m,-.07)]]
        for dz,hy,rx in ((.55,.22,1.05),(1.35,.34,1.02),(2.3,.10,.75)): R.append(np.c_[L[:,0]*rx,cy+(L[:,1]-cy)*rx+hy*h,L[:,2]*.6+8.6*.4-dz])
        R.append(np.array([[0,cy,8.6-2.9]])); return np.concatenate(R),m
    P,m=bag(V0,None); i=np.arange(m); j=(i+1)%m; Q=np.concatenate([np.stack([a*m+i,a*m+j,(a+1)*m+j,(a+1)*m+i],1) for a in range(4)]); T=np.r_[tris(P,Q),np.stack([4*m+i,4*m+j,np.full(m,5*m)],1)]; dep=np.r_[np.repeat([0,0,.35,.75,1.],m),1.]; a,b=np.array([190.,94,92]),np.array([112.,38,44]); C=a+(b-a)*st(0,.9,dep)[:,None]
    up=lambda V:V[r.mu][:,1].max(); lo=lambda V:V[r.ml][:,1].min()
    def teeth(V,k,low):
        nx=13; x=np.linspace(-1,1,nx); wd=min(max(abs(V[r.mu][:,0]).max()*.98,.5),1.55); zl=V[r.mu][:,2].max()-.42; X=x*wd; z=zl-.30*X*X*(1+.05*X*X)
        if not low: e=TEETH.get(k); y0=up(V)+.30; y1=e if e else up(V)+.18; ya=[y0,y1+.06,y1,y1]; dz=[-.05,0.,-.03,-.25]
        else: zl=V[r.ml][:,2].min()-.30; z=zl-.30*X*X*(1+.05*X*X); e=TLOW.get(k); y0=lo(V)-.35; y1=e if e else lo(V)-.18; ya=[y0,y1-.05,y1,y1]; dz=[-.12,-.08,-.10,-.30]
        s=1 if not low else -1; return np.concatenate([np.c_[X,np.full(nx,y)+s*.035*X*X*(q>0),z+d] for q,(y,d) in enumerate(zip(ya,dz))])
    def tongue(V,k):
        a_=TA;b_=TB; op=up(V)-lo(V); t=.5-.5*np.cos(np.pi*np.linspace(0,1,a_)); f=np.linspace(0,2*np.pi,b_,endpoint=False); A,B=np.meshgrid(t,f,indexing='ij'); rad=np.clip(1-abs(2*A-1)**2.6,0,1)**.5; w=min(max(abs(V[r.mu][:,0]).max()*.78,.35),1.05); hh=min(.12+.16*op,.36); y=lo(V)-.02+.20*op*(op>.25)-(.3 if op<.25 else 0); return np.stack([w*rad*np.cos(B),y+hh*rad*np.sin(B)-.25*(1-A)*0,8.05-2.3*(1-A)-.25*(w*rad*np.cos(B))**2-.12*max(op-.8,0)],-1).reshape(-1,3)
    parts=[(lambda V,k:bag(V,k)[0],T,C,0),(lambda V,k:teeth(V,k,False),tris(teeth(V0,None,False),quadgrid(4,13)[:,::-1]),np.tile([252.,248,246],(52,1)),1),(lambda V,k:teeth(V,k,True),tris(teeth(V0,None,True),quadgrid(4,13)),np.tile([244.,236,234],(52,1)),1)]
    g=np.arange(TA*TB).reshape(TA,TB); h=np.roll(g,-1,1); q=np.stack([g[:-1],h[:-1],h[1:],g[1:]],-1).reshape(-1,4); parts.append((tongue,tris(tongue(V0,None),q),np.tile([228.,122,120],(TA*TB,1)),2)); V=[];TT=[];CC=[];p=[];off=0; M={k:[] for k in LD if k[0]=='m'}
    for f,t,c,pt in parts:
        P=f(V0,None); V.append(P); TT.append(t+off); CC.append(c); p.append(np.full(len(P),pt)); off+=len(P)
        for k in M: M[k].append(f(V0+LD[k],k[2:])-P)
    V=np.concatenate(V); TT=np.concatenate(TT); return dict(name='mouth',V=V,T=TT,N=normals(V,TT),uv=np.zeros((len(V),2)),color=np.c_[np.concatenate(CC)/255,np.ones(len(V))],part=np.concatenate(p),morph={k:np.concatenate(v) for k,v in M.items()})
def skin_morphs(src,S):
    n=len(r.XS); o={}
    for k,D in SH.items(): A=np.zeros((n,3)); A[r.ix]=D; o[k]=(S.op@A)[src]
    return o
def everything_head():
    o,S_=skinmesh.build(); f=o['face']; f['morph']=skin_morphs(f['src'],S_); d=flush(f['V']); f['V']=f['V']+np.c_[0*d,0*d,d]
    for k,m in f['morph'].items():
        if shutk(k): m[:,2]-=d*(f['V'][:,0]*(1 if k.endswith('_L') else -1)>0)
    n=normals(f['V'],f['T']); q=(d>.004)[:,None]; f['N']=np.where(q,n,f['N']); return dict(face=f,lines=lines(),eyes=eyes(),mouth=mouth())
def posed(H,w):
    """linear mix as in the viewer"""
    return {k:m['V']+sum((a*m['morph'][n] for n,a in w.items() if n in m.get('morph',{})),np.zeros_like(m['V'])) for k,m in H.items()}
if __name__=='__main__':
    H=everything_head(); pickle.dump(H,open('headmesh2.pkl','wb')); print({k:(len(m['V']),len(m['T']),len(m['morph'])) for k,m in H.items()})
