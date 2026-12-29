"""stage 1: the base body gets the concept's proportions (still T-pose, coarse quads)"""
from bodybase import *
from scipy.interpolate import PchipInterpolator as PC
from scipy.spatial import cKDTree
st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def curve(tab,c): t=np.array(tab,float); return PC(t[:,0],t[:,c],extrapolate=True)
def base():
    """exactly symmetric cage: left half of the welded base plus its mirror image; verts 0..h-1 are the left half, midline first come first"""
    b=build(); mp,rep=weld(b['V'],b['F'],.004); P=b['V'][rep].copy(); G=mp[b['F']]; W=b['W'][rep]; T=b['T'][:,rep]; bn=b['bones']
    n=len(P); e=np.concatenate([G[:,[0,1]],G[:,[1,2]],G[:,[2,0]]]); nc,l=connected_components(sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n)),directed=False); big=np.argmax(np.bincount(l)); keep=l==big; ix=np.full(n,-1); ix[keep]=np.arange(keep.sum()); nails=dict(P=P[~keep],F=(lambda m,q:m[q])(np.cumsum(~keep)-1,G[~keep[G[:,0]]]),W=W[~keep]); G=ix[G[keep[G[:,0]]]]; P=P[keep]; W=W[keep]; T=T[:,keep]; rep=rep[keep]
    d,j=cKDTree(P).query(P*[-1,1,1]); from scipy.optimize import linear_sum_assignment
    ok=j[j]==np.arange(len(P)); m=np.where(ok,j,-1); left=np.where(~ok)[0]
    if len(left): C=np.linalg.norm(P[left][:,None]*[-1,1,1]-P[left][None],axis=2); r,c=linear_sum_assignment(C); m[left[r]]=left[c]
    sw=np.array([bn.index(x.replace('_L_','_#_').replace('_R_','_L_').replace('_#_','_R_')) for x in bn]); P=.5*(P+P[m]*[-1,1,1]); W=.5*(W+W[m][:,sw]); H=G[P[G].mean(1)[:,0]>0]; hv=np.unique(H); on=np.array([v for v in hv if m[v]==v or abs(P[v,0])<2e-3]); 
    e=np.sort(np.concatenate([H[:,[0,1]],H[:,[1,2]],H[:,[2,0]]]),1); ue,c=np.unique(e,axis=0,return_counts=True); bd=np.unique(ue[c==1]); bad=[v for v in bd if abs(P[v,0])>.05 and not (P[v,1]>137 and P[v,2]>4)]
    if bad: print('half mesh: open edge away from the middle at',P[bad].round(2))
    mid=np.array([abs(P[v,0])<.02 for v in hv]); hv=np.r_[hv[mid],hv[~mid]]; nm=mid.sum(); h=len(hv); id_=np.full(len(P),-1); id_[hv]=np.arange(h); H=id_[H]; Ph=P[hv].copy(); Ph[:nm,0]=0; Q,_=quads(Ph,H); mr=np.r_[np.arange(nm),np.arange(h,2*h-nm)]
    PP=np.r_[Ph,Ph[nm:]*[-1,1,1]]; fl=np.where(Q[:,[3]]>=0,Q[:,[3,2,1,0]],np.c_[Q[:,[2,1,0]],Q[:,3]]); QQ=np.r_[Q,np.where(fl>=0,mr[np.maximum(fl,0)],-1)]; src=np.r_[hv,m[hv[nm:]]]; mm=np.r_[mr,np.arange(nm,h)]
    WW=np.r_[W[hv],W[hv[nm:]][:,sw]]; FF=tris(PP,QQ[QQ[:,3]>=0]); FF=np.r_[FF,QQ[QQ[:,3]<0][:,:3]]
    return dict(P=PP,Q=QQ,F=FF,W=WW,T=T[:,src],bn=bn,mir=mm,nails=nails,J=b['joints'],tn=b['tn'],rep=rep[src],uv=b['uv'][rep[src]],half=h,nm=nm)
def sub(B_,n,Q,m):
    """subdivision of the symmetric cage; keeps an exact mirror map"""
    M,Q1=cc(n,Q); return M,Q1
def grp(B,*keys): return B['W'][:,[i for i,n in enumerate(B['bn']) if any(k in n for k in keys)]].sum(1)
FY=[(-5,-5),(0,0),(10.1,9.4),(51.6,48.4),(82,78.6),(86.8,83.6),(106.7,102.6),(113,110.3),(120,118.6),(127.1,126.6),(131,131),(150,150),(170,170)]
# torso: new y | half width | back z | front wall z
TO=[(74,16.5,-8.4,8.2),(78.6,16.7,-9.2,8.3),(83,16.65,-10.1,8.5),(87,16.1,-10.1,9.0),(91,15.05,-9.0,9.4),(95,13.7,-7.3,9.6),(99,12.3,-5.8,9.5),(102.5,11.25,-5.0,9.4),(105.5,11.1,-5.0,9.3),(109,11.7,-5.8,9.3),(113,12.6,-7.0,9.2),(117,13.3,-8.0,8.6),(121,13.7,-8.6,7.5),(125,13.6,-8.4,6.0),(128.5,12.6,-7.2,4.6),(131.5,6.0,-5.6,2.6),(135,3.1,-4.9,2.4)]
# base torso: old y | half width | back z | front wall z (bust left out)
TB=[(74,14.33,-7.09,7.62),(78,14.98,-7.24,8.0),(82,15.2,-7.2,8.0),(87,14.72,-8.51,8.12),(90,13.81,-8.81,8.78),(93,12.92,-8.23,9.69),(96,11.95,-6.45,10.43),(99,10.76,-4.23,10.94),(102,9.61,-2.99,11.27),(105,8.75,-2.0,11.46),(108,8.96,-2.26,11.28),(111,9.68,-3.29,10.85),(114,10.37,-4.09,10.2),(117,11.13,-5.3,9.4),(120,11.52,-5.93,8.5),(123,11.45,-6.27,7.5),(126,11.0,-6.23,6.6),(129,10.6,-5.26,5.29),(132,5.38,-4.67,2.16),(135,3.27,-4.17,2.48)]
# leg: new y | inner x | outer x | back z | front z
LO=[(-2,1.3,9.4,-7.5,12),(3,1.7,9.1,-7.6,9),(7,2.7,8.9,-7.2,4.2),(9.6,3.0,9.0,-6.5,1.7),(13.3,3.6,8.85,-6.1,.8),(16.9,3.8,8.95,-6.2,.7),(22.4,3.5,10.16,-6.9,1.0),(27.8,3.27,11.44,-7.9,1.4),(33.3,2.96,12.3,-8.5,1.9),(37,2.78,12.38,-8.6,2.3),(40.5,2.6,12.1,-8.1,2.9),(44.2,1.94,11.4,-6.9,3.9),(48,1.0,10.55,-5.6,5.1),(51.4,1.05,10.75,-5.3,5.6),(56.9,1.27,11.8,-5.5,6.2),(62.3,1.2,13.3,-6.2,6.9),(67.8,.66,14.8,-7.0,7.5),(73.2,.2,16.15,-7.9,8.0),(77,.12,16.6,-8.7,8.2),(83,.05,16.7,-9.6,8.4)]
LB=[(-2,1.19,8.61,-7.0,12.),(2,1.19,8.61,-7.1,10.3),(6,1.88,7.29,-7.13,3.98),(10,1.8,7.52,-6.45,1.31),(14,2.55,7.1,-6.44,.07),(18,2.6,7.47,-6.74,-.09),(22,2.5,7.96,-7.22,-.15),(26,2.3,8.51,-7.91,-.01),(30,1.9,9.21,-8.59,.28),(34,1.59,9.76,-9.11,.6),(38,1.54,10.09,-9.39,1.0),(42,1.83,10.04,-8.75,1.51),(46,2.29,9.71,-7.4,1.98),(50,2.19,9.27,-6.04,3.1),(54,1.95,9.48,-5.52,4.46),(58,1.62,10.15,-5.24,5.01),(62,1.54,11.19,-5.79,5.75),(66,1.6,12.35,-6.22,6.43),(70,1.38,13.42,-6.7,7.08),(74,.98,14.33,-7.09,7.62),(78,.71,14.98,-7.24,8.0),(82,.29,15.2,-7.16,8.03)]
SH=np.array([13.2,126.2,-1.2]); SH0=np.array([10.85,127.13,-.6]); AL=1.035
def shape(B):
    P=B['P']; fy=PC(*np.array(FY).T); y0=P[:,1]; s=np.where(P[:,0]>=0,1.,-1.); ax=abs(P[:,0]); y=fy(y0)
    c=lambda T,k,q:curve(T,k)(np.clip(q,T[0][0],T[-1][0]))
    # torso
    yt=np.clip(y0,TB[0][0],TB[-1][0]); kx=c(TO,1,y)/c(TB,1,yt); zb0,zf0=c(TB,2,yt),c(TB,3,yt); zb1,zf1=c(TO,2,y),c(TO,3,y); X=np.stack([P[:,0]*kx,y,zb1+(P[:,2]-zb0)/(zf0-zb0)*(zf1-zb1)],1)
    # legs
    yl=np.clip(y0,LB[0][0],LB[-1][0]); i0,o0,b0,f0=[c(LB,k,yl) for k in (1,2,3,4)]; i1,o1,b1,f1=[c(LO,k,y) for k in (1,2,3,4)]; foot=st(9,5,y0)
    xl=i1+(ax-i0)/(o0-i0)*(o1-i1); zl=b1+(P[:,2]-b0)/(f0-b0)*(f1-b1); zf=-7.2+(P[:,2]+7.13)*1.10; xf=5.55+(ax-4.75)*1.10+.05*(P[:,2]+3)*st(0,8,P[:,2]); L=np.stack([s*(xl*(1-foot)+xf*foot),y,zl*(1-foot)+zf*foot],1); wl=st(.0,1.,grp(B,'UpperLeg','LowerLeg','Foot','Toe')); wl=np.maximum(wl,st(79,74,y0))*st(84,75.5,y)
    # arms: scaled about the shoulder joint, thicker
    a0=ax-SH0[0]; th=np.interp(a0,[-2,4,14,21,27,40,44,60],[1.13,1.17,1.20,1.17,1.18,1.10,1.06,1.06]); ayc=np.interp(a0,[0,10,21,43,50],[125.9,126.1,126.05,126.1,126.1]); azc=np.interp(a0,[0,10,21,33,43,50],[0,-.15,-.5,.4,1.3,2.2]); A=np.stack([s*(SH[0]+a0*AL),SH[1]+(ayc-125.9)+(P[:,1]-ayc)*th,SH[2]+.4+(azc)+(P[:,2]-azc)*th],1)
    wa=grp(B,'UpperArm','LowerArm','Hand','Thumb','Index','Middle','Ring','Little','Sleeve'); wa=st(.05,.95,wa)
    Y=X*(1-wl)[:,None]+L*wl[:,None]; Y=Y*(1-wa)[:,None]+A*wa[:,None]
    # head stays; the neck glides over
    h=st(130.5,134.5,y0)[:,None]; nk=np.interp(y0,[131,134.5,137.5,140],[1,.90,.92,1.])*1.; H=np.c_[P[:,0]*np.where(P[:,2]<4,nk,1),P[:,1],P[:,2]]; return Y*(1-h)+H*h,wa,wl
def smooth(P,F,w,it=4,lam=.5):
    n=len(P); e=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); A=sp.coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); A.data[:]=1; D=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1)); L=D@A
    for _ in range(it): P=P+(L@P-P)*(lam*w)[:,None]
    return P
def view(P,Q,name,extra=None):
    from rast import sheet; M,Q1=cc(len(P),Q); X=M@P; f=tris(X,Q1); n=normals(X,f); m=[dict(V=X,F=f,N=n,color=(.96,.84,.77))]
    sheet([render(m,a,0,center=(0,80,0),span=166,size=(560,1000)) for a in (0,45,90,180)],4,S+name+'.png'); sheet([render(m,a,e,center=(0,112,0),span=66,size=(700,700)) for a,e in ((0,0),(40,0),(90,0))],3,S+name+'b.png'); return m
if __name__=='__main__':
    B=base(); Y,wa,wl=shape(B); Q=B['Q']; pickle.dump(dict(B=B,Y=Y,Q=Q),open('b1.pkl','wb')); view(Y,Q,'t8'); print(len(Y),Y.min(0).round(1),Y.max(0).round(1))
