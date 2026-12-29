"""the new face mesh: a regular layout of quads instead of the triangles of the old one.
rings run round the eye (E) and the mouth (M), a grid lies on the bridge of the nose (N), rows run from the forehead round the outer side of the eye to the nose (C), short extra rows close the
forehead (F), a band runs from the nose over the cheek to the ear (B), loops parallel to the mouth go down over jaw and chin (J). Only the corners of these fields are points with five lines,
none of them lies in the cheek. Two more loops (P) run from the front of the ear along the jaw to the throat, below them a grid (U, W) covers throat and side of the neck.
The outer edge follows edge loops of the base: over the forehead, in front of and under the ear, down the side of the neck and round its foot, so scalp, ear and shoulders join without a break. (cm)"""
import tools,pickle,sys,numpy as np
from mesh2 import *; from sculpt import st,dome,fair,umbrella
from scipy.interpolate import LinearNDInterpolator as LI,NearestNDInterpolator as NI,PchipInterpolator as PC,CubicSpline as CS
from scipy.spatial import cKDTree
import trimesh
SEAM=[38,302,300,297,292,288,286,284,281,272,269]          # points of the coarse cage: over the forehead and down in front of the ear
EARB=[269,270,266,264,74]; REAR=[74,63,61,59,57,56,53]; FOOT=[53,86,90,91,11]      # under the ear, down the side of the neck, round its foot to the front
Nx,I,EU,EL,Er,Rc,Rf,Rr,Mr=5,6,15,13,4,6,2,4,7; M1_,M2_=4,14; C1F=9; C1=16; NS=20; NJ=C1+Rf+Rr+M2_-NS; UR=6; JN=2*Nx+EU+EL-I-C1-M1_; HALF_M=M1_+M2_
unit=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
def arc(P): t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; return t/t[-1]
def res(P,u):
    """points of a polyline at the positions u (0..1 of its length)"""
    P=np.asarray(P,float); t=arc(P); s=CS(t,P)(np.linspace(0,1,600)) if len(P)>3 else np.stack([np.interp(np.linspace(0,1,600),t,P[:,k]) for k in range(P.shape[1])],1); l=arc(s); return np.stack([np.interp(u,l,s[:,k]) for k in range(P.shape[1])],1)
class Old:
    """the head as it is: cage, smooth surface without the nose, borders of lids and lips"""
    def __init__(s,X=None):
        d=pickle.load(open('h2.pkl','rb')); s.H=H=d['H']; G=s.G=pickle.load(open('skin3c.pkl','rb')); s.mp=mp=G['mp']; s.Q=G['Q']; s.X=G['X'] if X is None else X; n=len(s.X); q=mp[H.Q1]; s.QH=q; A,q2=cc(n,s.Q); B,q3=cc(A.shape[0],q2); s.A=A; s.op=(B@A).tocsr(); V3=s.op@s.X; s.V=V3; s.q2=q2; s.q3=q3
        s.lim=V3[:n]; s.n=n
        near={}; e=np.sort(np.concatenate([q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]]),1); e=np.unique(e,axis=0)
        for a,b in e: near.setdefault(a,set()).add(b); near.setdefault(b,set()).add(a)
        def path(C):
            c=[mp[v] for v in C]; L=[c[0]]
            for a,b in zip(c[:-1],c[1:]): m=[v for v in near[a]&near[b]]; assert len(m)==1,(a,b,m); L+=[m[0],b]
            return np.array(L)
        s.near=near; s.seam,s.earb,s.rear,s.foot=[path(C) for C in (SEAM,EARB,REAR,FOOT)]; L=list(s.seam)+list(s.earb[1:])+list(s.rear[1:])+list(s.foot[1:]); a,b=H.eyeL1,None
        from headA import split_eye
        up,lo=split_eye(H.X1,H.eyeL1); s.up,s.lo=mp[up],mp[lo]; l=mp[H.mouth1]; p=s.X[l]; i=np.argmax(p[:,0]); l=np.roll(l,-i); j=np.argmin(s.X[l][:,0]); a,b=l[:j+1],np.r_[l[j:],l[0]][::-1]; s.mu,s.ml=(a,b) if s.X[a[1:-1],1].mean()>s.X[b[1:-1],1].mean() else (b,a)
        # faces of the old face: everything inside the seam
        ms=G['m']; cut={tuple(sorted(x)) for x in list(zip(L[:-1],L[1:]))+list(zip(ms[L[:-1]],ms[L[1:]]))}; ed={}
        for f,qq in enumerate(q):
            for k in range(4): ed.setdefault(tuple(sorted((qq[k],qq[(k+1)%4]))),[]).append(f)
        c=s.X[q].mean(1); st_=int(np.argmin(np.linalg.norm(c-[3.5,140.5,8.2],axis=1))); seen={st_}; todo=[st_]
        while todo:
            f=todo.pop()
            for k in range(4):
                e_=tuple(sorted((q[f][k],q[f][(k+1)%4])))
                if e_ in cut: continue
                for g in ed[e_]:
                    if g not in seen: seen.add(g); todo.append(g)
        s.inside=np.array(sorted(seen)); print('old face',len(s.inside),'quads inside the seam of',len(L),'points; reaches x',c[s.inside][:,0].min().round(1),c[s.inside][:,0].max().round(1),'y',c[s.inside][:,1].min().round(1),c[s.inside][:,1].max().round(1),'z',c[s.inside][:,2].min().round(1))
        # smooth surface: level 3 of the head, nose taken off
        hv=(V3[:,1]>127.5)&(np.hypot(V3[:,0],V3[:,2])<13); f=q3[hv[q3].all(1)]; u,inv=np.unique(f,return_inverse=True); V=V3[u]; F=tris(V,inv.reshape(f.shape)); x,y,z=V.T; k=(z>7)&(y>139.75)&(y<144.7)&(abs(x)<np.interp(y,[139.7,140.6,142,143.4,144.7],[1.5,1.75,1.6,1.35,.7])); V=dome(V,F,k); s.SV,s.SF=V,F; s.SN=normals(V,F); s.mesh=trimesh.Trimesh(V,F,process=False)
        ear=np.asarray((s.op@np.bincount(mp,H.ear,n)))[u]; r=np.hypot(V[:,0],V[:,2]+1); a=np.arctan2(V[:,0],V[:,2]+1); ok=(V[:,2]>-4)&(ear<.02)&(V[:,1]>134.9)&(V[:,1]<157)&((s.SN[:,0]*np.sin(a)+s.SN[:,2]*np.cos(a))>.12); s.fr=LI(np.c_[a[ok]*9,V[ok,1]],r[ok]); s.nr=NI(np.c_[a[ok]*9,V[ok,1]],r[ok])
    def cyl(s,p):
        """(angle in cm at radius 9, height) -> point on the surface"""
        p=np.asarray(p,float); r=s.fr(p); r=np.where(np.isnan(r),s.nr(p),r); a=p[...,0]/9; return np.stack([r*np.sin(a),p[...,1],r*np.cos(a)-1],-1)
    def un(s,P): P=np.asarray(P,float); return np.stack([np.arctan2(P[...,0],P[...,2]+1)*9,P[...,1]],-1)
    def front(s,xy):
        """front view (x,y) -> cylinder place"""
        xy=np.asarray(xy,float); a=np.arcsin(np.clip(xy[...,0]/9.6,-1,1))
        for _ in range(30): p=np.stack([a*9,xy[...,1]],-1); r=s.fr(p); r=np.where(np.isnan(r),s.nr(p),r); a=.5*a+.5*np.arcsin(np.clip(xy[...,0]/r,-.999,.999))
        return np.stack([a*9,xy[...,1]],-1)
    def on(s,P): return trimesh.proximity.closest_point(s.mesh,P)[0]
    LN=1.6
    def onn(s,P,N):
        """closest place on the surface that also faces the same way: a point beside a fold cannot jump to the other side of it"""
        if not hasattr(s,'kd'):
            V,F,M=s.SV,s.SF,s.SN; e=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1),axis=0); s.DP=np.r_[V,V[e].mean(1),V[F].mean(1)]; s.DN=unit(np.r_[M,M[e].mean(1),M[F].mean(1)]); s.kd=cKDTree(np.c_[s.DP,s.DN*s.LN])
        d,i=s.kd.query(np.c_[P,unit(N)*s.LN],k=6); w=1/np.maximum(np.linalg.norm(P[:,None]-s.DP[i],axis=2),1e-3)**2; w=w*(d<d[:,:1]*1.6+.05); w/=w.sum(1,keepdims=True); a,n=s.DP[i],s.DN[i]; q=P[:,None]-((P[:,None]-a)*n).sum(2,keepdims=True)*n; q=(q*w[...,None]).sum(1); c=(a*w[...,None]).sum(1); d=q-c; l=np.linalg.norm(d,axis=1,keepdims=True); return c+d*np.minimum(1,.45/np.maximum(l,1e-9))
    def settle(s,G,axis,it=60,edge=None):
        """evens out the inside of a grid on the surface; axis: points of the body's middle, to tell outside from inside"""
        G=G.copy()
        for k in range(it):
            a=np.gradient(G,axis=0); b=np.gradient(G,axis=1); N=unit(np.cross(a,b)); 
            if ((N*(G-axis)).sum(2)).mean()<0: N=-N
            M=.25*(G[:-2,1:-1]+G[2:,1:-1]+G[1:-1,:-2]+G[1:-1,2:]); G[1:-1,1:-1]=s.onn(M.reshape(-1,3),N[1:-1,1:-1].reshape(-1,3)).reshape(M.shape)
        return G
def tfi(T,B,L,R):
    """grid between four curves: top T and bottom B (m points), left L and right R (k points), first index runs from top to bottom"""
    T,B,L,R=[np.asarray(a,float) for a in (T,B,L,R)]; k,m=len(L),len(T); tt,tb,sl,sr=arc(T),arc(B),arc(L),arc(R); i=np.linspace(0,1,k)[:,None]; j=np.linspace(0,1,m)[None]; t=tt[None]*(1-i)+tb[None]*i; s=sl[:,None]*(1-j)+sr[:,None]*j; s,t=s[...,None],t[...,None]
    return (1-s)*T[None]+s*B[None]+(1-t)*L[:,None]+t*R[:,None]-((1-s)*(1-t)*T[0]+(1-s)*t*T[-1]+s*(1-t)*B[0]+s*t*B[-1])
YN=[146.25,145.8,145.35,144.9,144.42,143.9,143.38]                    # heights of the rows on the middle line: bridge,
YC=[143.38,142.98,142.64,142.35,142.10,141.88,141.60]                  # nose down to its tip and under it,
YB=[141.60,141.27,140.93,140.60,140.26]; YM=[140.26,139.97,139.71,139.47,139.26,139.08,138.94]; YT=[146.25,146.95,147.75,148.7,149.8,151.05,152.5,154.35]
class Layout:
    def __init__(s,O):
        s.O=O; s.id={}; s.P=[]; s.Q=[]; s.tag=[]; eb,re_,ft=O.lim[O.earb],O.lim[O.rear],O.lim[O.foot]; jo=O.on(res([O.lim[O.seam][-1],(6.45,140.9,2.35),(5.95,139.6,2.7),(5.2,138.35,3.0),(4.1,137.25,3.3),(2.8,136.5,3.6),(1.4,136.1,3.9),(0,135.95,4.0)],np.linspace(0,1,NJ+1))); jo[-1,0]=0; jo[0]=O.lim[O.seam][-1]; sm=np.r_[O.lim[O.seam],jo[1:]]; s.sm=sm; mid=lambda ys:np.stack([0*np.array(ys),np.array(ys,float)],1); un=O.un
        # ---- borders
        eu=res(O.lim[O.up],np.linspace(0,1,EU+1)); el=res(O.lim[O.lo],np.linspace(0,1,EL+1)); lid=np.r_[eu,el[::-1][1:-1]]; ne=EU+EL; s.ne=ne      # ring: inner corner - top - outer corner - back along the bottom
        o=I//2; lid=np.roll(lid,-o,0); s.lid=lid; L2=un(lid)         # starts three points up the upper lid = upper corner of the nose grid; the last six segments face the nose
        c=np.array([un(np.array([4.2,144.35,7.6]))[0],144.35]); d=L2-c; nn=unit(d/np.array([2.35**2,1.45**2])); w=np.interp(np.degrees(np.arctan2(nn[:,1],nn[:,0])),[-180,-150,-90,-30,0,40,90,140,180],[.62,.72,.98,1.05,1.05,1.05,1.05,.80,.62]); out=L2+nn*w[:,None]
        for _ in range(3): out=.25*np.roll(out,1,0)+.5*out+.25*np.roll(out,-1,0)
        out=c+(out-c)*1.02; s.out=out; gr=np.array([0,.15,.38,.67,1.]); E=L2[None]*(1-gr[:,None,None])+out[None]*gr[:,None,None]
        # nose grid between ring points ne-I..ne(=0)
        inn=[(ne-a)%ne for a in range(I+1)]; left=out[inn]; top=res([left[0],[.5*left[0,0],146.05],[0,146.25]],np.linspace(0,1,Nx+1)); bot=res([left[-1],[.55*left[-1,0],143.28],[0,143.38]],np.linspace(0,1,Nx+1)); N=tfi(top,bot,left,mid(YN))
        # rows round the eye
        n_o=ne-I; inner=np.r_[top[::-1],out[1:n_o+1],bot[1:]]; cc_=2*Nx+n_o; s.cc=cc_; s1=un(sm)
        fr=lambda *p:O.front(np.array(p,float)); 
        pc=s1[C1+Rf]; low=res(np.r_[[pc],fr((6.72,142.35),(5.85,141.25),(4.7,140.62),(3.4,140.45),(2.2,140.72),(1.15,141.18)),[[0,141.60]]],np.interp(np.linspace(0,1,cc_-C1+1),[0,.35,.75,1],[0,.36,.80,1])); tp=res(np.r_[[[0,152.5]],s1[C1F+Rf][None]+[-1.2,.7],s1[C1F+Rf][None]] if 0 else np.r_[[[0,152.5]],[[2.6,152.4]],[[5.6,151.6]],[s1[C1F+Rf]]],np.interp(np.arange(C1F+1),[0,C1F],[0,1])); outer=np.r_[tp,s1[C1F+Rf+1:C1+Rf+1],low[1:]]
        C=tfi(inner,outer,mid(YT[:Rc+1]),mid(YC)); F=tfi(tp,s1[:C1F+1],mid(YT[Rc:]+[156.4]),s1[C1F:C1F+Rf+1][::-1])
        # band, mouth, jaw
        half=lambda b:(lambda p:p[p[:,0]>=-1e-6])(O.lim[b]); mu=half(O.mu)[::-1]; ml=half(O.ml)[::-1]; mu[0,0]=ml[0,0]=0; nu=HALF_M//2; lip=np.r_[res(mu,np.linspace(0,1,nu+1)),res(ml,np.linspace(0,1,HALF_M-nu+1))[::-1][1:]]; s.lip=lip
        ring=res(fr((0,140.26),(.75,140.20),(1.5,139.98),(2.15,139.55),(2.62,138.98),(2.78,138.35),(2.62,137.7),(2.12,137.12),(1.45,136.76),(.72,136.58),(0,136.52)),np.linspace(0,1,HALF_M+1)); g=np.array([1,.80,.61,.44,.29,.165,.07,0]); L1=un(lip); M=ring[None]*g[:,None,None]+L1[None]*(1-g[:,None,None])
        a0=s1[C1+Rf+Rr]; bl=res(np.r_[[a0],fr((5.95,140.35),(5.0,139.85),(3.9,139.55),(3.0,139.42)),[ring[M1_]]],np.interp(np.linspace(0,1,JN+1),[0,.5,1],[0,.56,1])); lowb=np.r_[bl,ring[:M1_][::-1]]; Bn=tfi(low,lowb,s1[C1+Rf:C1+Rf+Rr+1],mid(YB))
        cy=O.cyl; s.E,s.N,s.C,s.F,s.B,s.M=[cy(a) for a in (E,N,C,F,Bn,M)]; s.E[0]=lid; s.M[-1]=lip
        z=lambda k:O.SV[(abs(O.SV[:,0])<.14)&(O.SV[:,2]>3.2)&(O.SV[:,1]<138.7)]; pr=z(0); pr=pr[np.argsort(-pr[:,1])]; ch=s.chain(pr); s.ch=ch; u0=arc(ch); st0=np.interp(136.52,ch[:60][::-1,1],u0[:60][::-1]) if 0 else u0[np.argmin(abs(ch[:,1]-136.52)+9*(ch[:,2]<6.6))]; g=np.interp(np.arange(JN+1),[0,3,JN],[0,.24,1.]); end=np.stack([np.interp(st0+(1-st0)*g,u0,ch[:,k]) for k in range(3)],1); end[-1]=sm[-1]
        J=tfi(s.M[0][M1_:],sm[C1+Rf+Rr:],cy(bl[::-1]),end); s.J=J; s.J[1:-1,1:-1]=O.on(s.J[1:-1,1:-1].reshape(-1,3)).reshape(JN-1,M2_-1,3)
        # two more loops along the jaw, side of the neck, throat
        t2=np.array([0,135.72,3.0]); po=np.r_[eb[2:7],O.on(res([eb[6],(5.65,139.3,1.6),(4.9,138.0,1.9),(3.9,136.95,2.2),(2.7,136.2,2.5),(1.35,135.85,2.85),t2],np.linspace(0,1,NJ-4+1)))[1:]]; po[-1,0]=0; md=.5*(sm[NS:]+po); md[0]=eb[1]; P=np.stack([sm[NS:],md,po]); P[1,1:]=O.on(P[1,1:]); P[1,-1,0]=0; s.PP=P
        U=tfi(eb[8:5:-1],np.stack([re_[UR],.5*(re_[UR]+po[4+UR]),po[4+UR]]),re_[:UR+1],po[4:4+UR+1]); ax=lambda A:np.stack([0*A[...,0],A[...,1],0*A[...,0]-.9],-1); U=np.r_[U,[res([re_[UR+1],[3.6,137.0,.6],po[4+UR]],[0,.5,1])]]; U=O.settle(U,ax(U))[:-1]; s.U=U; vr=len(re_)-1-UR
        lp=O.SV[(abs(O.SV[:,0])<.12)&(O.SV[:,2]>.2)&(O.SV[:,1]<po[-1,1]+.02)&(O.SV[:,1]>ft[-1,1]-.02)]; lp=lp[np.argsort(-lp[:,1])]; e_=np.r_[[po[-1]],np.stack([np.zeros(vr-1),np.interp(np.arange(1,vr)/vr,[0,1],[po[-1,1],ft[-1,1]])],1) @ np.array([[0,0,0],[0,1.,0]]),[ft[-1]]]; e_[1:-1,2]=np.interp(-e_[1:-1,1],-lp[:,1],lp[:,2]); W=tfi(np.r_[U[-1],po[4+UR+1:]],ft,re_[UR:],e_); W=O.settle(W,ax(W)); s.W=W; s.glue()
    def chain(s,p):
        """points of the middle line in order, from the lower lip to the throat"""
        top=p[np.argmax(p[:,1])]; o=[top]; left=np.delete(p,np.argmax(p[:,1]),0); left[:,0]=0
        while len(left):
            d=np.linalg.norm(left[:,1:]-o[-1][1:],axis=1); i=d.argmin()
            if d[i]>.9: break
            o.append(left[i]); left=np.delete(left,np.where(d<=.12)[0] if (d<=.12).any() else [i],0)
        o=np.array(o); o=o[np.r_[True,np.linalg.norm(np.diff(o,axis=0),axis=1)>.05]]; o[:,0]=0; return o
    def glue(s):
        """common points of neighbouring fields get one number"""
        O=s.O; ne=s.ne; seam=lambda k:('S',k)
        def cn(a,t): return ('E',Er,0) if 0 else cinner(t) if a==0 else (seam(t+Rf) if a==Rc and C1F<=t<=C1 else ('C',a,t))
        def cinner(t): return nn(0,Nx-t) if t<=Nx else (('E',Er,(t-Nx)%ne) if t<=Nx+ne-I else nn(I,t-Nx-(ne-I)))
        def nn(a,b): return ('E',Er,(ne-a)%ne) if b==0 else ('N',a,b)
        en=lambda r,k:('E',r,k%ne)
        fn=lambda a,t:cn(Rc,t) if a==0 else (seam(t) if a==Rf else (seam(C1F+Rf-a) if t==C1F else ('F',a,t)))
        bn=lambda a,t:cn(Rc,C1+t) if a==0 else (seam(C1+Rf+a) if t==0 else ('B',a,t))
        mn=lambda r,k:bn(Rr,s.cc-C1-k) if (r==0 and k<=M1_) else ('M',r,k)
        jn=lambda a,t:mn(0,M1_+t) if a==0 else (bn(Rr,JN-a) if t==0 else (seam(C1+Rf+Rr+t) if a==JN else ('J',a,t)))
        pn=lambda a,t:seam(NS+t) if a==0 else (('EB',a) if t==0 else (('EB',2+t) if (a==2 and t<=4) else ('P',a,t)))
        un_=lambda i,b:('EB',8-b) if i==0 else (('R',i) if b==0 else (pn(2,4+i) if b==2 else ('U',i,b)))
        wn=lambda i,c_:(un_(UR,c_) if c_<=2 else pn(2,4+UR+c_-2)) if i==0 else (('D',c_) if i==len(O.rear)-1-UR else (('R',UR+i) if c_==0 else ('W',i,c_)))
        s.old={**{('S',k):O.seam[k] for k in range(NS+1)},**{('EB',k):O.earb[k] for k in range(1,9)},**{('R',k):O.rear[k] for k in range(1,len(O.rear))},**{('D',k):O.foot[k] for k in range(1,len(O.foot))}}
        def num(k,p):
            if k==('R',0): k=('EB',8)
            if k==('D',0): k=('R',len(O.rear)-1)
            if k not in s.id: s.id[k]=len(s.P); s.P.append(np.asarray(p,float)); s.tag.append(k)
            return s.id[k]
        for k in range(len(s.sm)): num(seam(k),s.sm[k])
        for nm,A,f,wrap in (('E',s.E,en,True),('M',s.M,mn,False),('N',s.N,nn,False),('C',s.C,cn,False),('F',s.F,fn,False),('B',s.B,bn,False),('J',s.J,jn,False),('P',s.PP,pn,False),('U',s.U,un_,False),('W',s.W,wn,False)):
            a,b=A.shape[:2]; g=np.array([[num(f(i,j),A[i,j]) for j in range(b)] for i in range(a)]); setattr(s,'g'+nm,g); h=np.roll(g,-1,1) if wrap else g[:,1:]; g=g if wrap else g[:,:-1]; s.Q.append(np.stack([g[:-1],h[:-1],h[1:],g[1:]],-1).reshape(-1,4))
        s.P=np.array(s.P); s.Q=np.concatenate(s.Q); assert (np.sort(s.Q,1)[:,1:]!=np.sort(s.Q,1)[:,:-1]).all()
        # outwards: the turn of one quad on the forehead is handed on over the common edges
        ed={}
        for f,q in enumerate(s.Q):
            for k in range(4): ed.setdefault(tuple(sorted((q[k],q[(k+1)%4]))),[]).append((f,q[k]<q[(k+1)%4]))
        assert max(len(v) for v in ed.values())<=2
        turn=np.full(len(s.Q),-1); c=s.P[s.Q].mean(1); f0=int(np.argmin(np.linalg.norm(c-[2,151,9],axis=1))); p=s.P[s.Q[f0]]; turn[f0]=int(np.cross(p[2]-p[0],p[3]-p[1])[2]<0); todo=[f0]
        while todo:
            f=todo.pop(); q=s.Q[f]
            for k in range(4):
                for g,d in ed[tuple(sorted((q[k],q[(k+1)%4])))]:
                    if g!=f and turn[g]<0: mine=(q[k]<q[(k+1)%4]); turn[g]=turn[f] if d!=mine else 1-turn[f]; todo.append(g)
        assert (turn>=0).all(); s.Q=np.where(turn[:,None]==1,s.Q[:,::-1],s.Q)
if __name__=='__main__':
    import shutil,os
    if not os.path.exists('skin3c.pkl'): shutil.copy('skin3.pkl','skin3c.pkl')
    O=Old(); L=Layout(O); print('rows',dict(C1=C1,JN=JN,cc=L.cc),'points',len(L.P),'quads',len(L.Q)); pickle.dump(dict(P=L.P,Q=L.Q,tag=L.tag),open('ft0.pkl','wb'))
    from wirelook import wire; import cv2; S='../out/r9/'; cv2.imwrite(S+'ft0.png',np.hstack([wire(L.P,L.Q,a,e,c=(3,144,0),span=27,size=(860,900)) for a,e in ((0,0),(45,0),(90,0),(40,-40))]))
