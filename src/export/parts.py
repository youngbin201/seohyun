"""export, step 1: every part of the character with plain, unique picture coordinates. Brows, lashes, mouth and eyes share one small sheet, the hair gets its own. Run from model."""
import sys,os,pickle,json,cv2,numpy as np
sys.path.insert(0,'.'); from extras2 import load; from bustw import rebreast
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
OUT='../export/build/'
def islands(T,n): g=coo_matrix((np.ones(3*len(T)),(T.ravel(),np.roll(T,1,1).ravel())),(n,n)); return connected_components(g,directed=False)
def raster(uv,T,C,px,pad=6):
    """values of the points spread over the triangles of a sheet (v runs down), then bled over the edges"""
    C=np.asarray(C,float); im=np.zeros((px,px,C.shape[1])); w=np.zeros((px,px),bool); P=uv*px-.5
    for t in T:
        p=P[t]; lo=np.maximum(np.floor(p.min(0)-1).astype(int),0); hi=np.minimum(np.ceil(p.max(0)+1).astype(int),px-1); X,Y=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1)); a,b,c=p; d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(d)<1e-9: continue
        l1=((X-a[0])*(c[1]-a[1])-(Y-a[1])*(c[0]-a[0]))/d; l2=((b[0]-a[0])*(Y-a[1])-(b[1]-a[1])*(X-a[0]))/d; l0=1-l1-l2; k=(l0>-.02)&(l1>-.02)&(l2>-.02)
        if k.any(): L=np.clip(np.stack([l0,l1,l2],-1)[k],0,1); L/=L.sum(1,keepdims=True); im[Y[k],X[k]]=L@C[t]; w[Y[k],X[k]]=True
    return im,w
def bleed(im,w,n):
    im=im.copy(); w=w.copy(); K=np.ones((3,3))
    for _ in range(n):
        s=cv2.blur(im*w[...,None],(3,3),borderType=cv2.BORDER_CONSTANT).reshape(im.shape); c=cv2.blur(w.astype(float),(3,3),borderType=cv2.BORDER_CONSTANT); new=(c>0)&~w; im[new]=s[new]/c[new][:,None]; w|=new
    return im,w
class Shelf:
    """packs upright boxes in rows"""
    def __init__(s,px,gap,x0=0,y0=0,x1=None): s.px,s.g,s.x0,s.x,s.y,s.h,s.x1=px,gap,x0+gap,x0+gap,y0+gap,0,x1 or px
    def put(s,w,h):
        if s.x+w+s.g>s.x1: s.x=s.x0; s.y+=s.h+s.g; s.h=0
        r=(s.x,s.y); s.x+=w+s.g; s.h=max(s.h,h); assert s.y+h<=s.px,('sheet full',s.y+h); return r
def flat(V,dens,pca=True):
    """lay a small patch flat: along its own longest direction"""
    c=V.mean(0); u,s,vt=np.linalg.svd(V-c,full_matrices=False); a,b=vt[0],vt[1]; q=np.stack([(V-c)@a,(V-c)@b],1); q-=q.min(0); return q*dens
ROWS=[2,2,4,4,4,4,4,4,7,7,6,6,3,3,3,3,4,4,4,4,4,4,4]   # drawn lines: every stroke is a little grid of rows, its points run along the row
def strip(V,rows,dens,least=7.):
    """lay a stroke out by its own grid: u = length along the stroke, v = width across it; every band keeps a few texels, however thin the stroke is"""
    g=V.reshape(rows,-1,3); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(g,axis=1),axis=2).mean(0))]*dens; w=np.linalg.norm(np.diff(g,axis=0),axis=2).mean(1)*dens; c=g.shape[1]-1; u=u*max(min(1.,1000/max(u[-1],1e-9)),least*c/max(u[-1],1e-9)); d=np.diff(u); d=np.maximum(d,3.); u=np.r_[0,np.cumsum(d)]; v=np.r_[0,np.cumsum(np.maximum(w,least))]; return np.stack(np.meshgrid(u,v),-1).reshape(-1,2)
def small_sheet(M,px=2048):
    """lines, mouth and eyes on one sheet with alpha"""
    img=np.zeros((px,px,4)); uvs={}
    iris=cv2.imread('../../viewer/assets/iris.jpg')[...,::-1]/255.; I=1000; img[8:8+I,8:8+I,:3]=np.clip(cv2.resize(iris,(I,I),interpolation=cv2.INTER_CUBIC),0,1); img[8:8+I,8:8+I,3]=1
    e=M['eyes']; uv=np.zeros((len(e['V']),2)); k=e['part']>.5; uv[k]=(8+np.clip(np.c_[e['uv'][k,0],1-e['uv'][k,1]],.004,.996)*I)/px   # the viewer reads the picture with v running down
    # eye white: the painted tones of the shader, both eyes share the patch
    x=abs(e['V'][~k,0]); y=e['V'][~k,1]; W0=(1.0,7.2); H0=(142.5,146.1); S=130.; bx,by=1040,8; uv[~k]=np.c_[bx+(x-W0[0])*S,by+(H0[1]-y)*S]/px
    w,h=int((W0[1]-W0[0])*S),int((H0[1]-H0[0])*S); X,Y=np.meshgrid(W0[0]+(np.arange(w)+.5)/S,H0[1]-(np.arange(h)+.5)/S); ss=lambda a,b,t:(lambda q:q*q*(3-2*q))(np.clip((t-a)/(b-a),0,1)); d=X-4.; top=145.39-.10*d*d-np.where(d<0,.014*d**4,0)
    c=np.array([227.,216,214])+(np.array([239.,240,243])-np.array([227.,216,214]))*((1-ss(2.4,3.3,X))*(1-ss(143.4,144.4,Y)))[...,None]; c=c+(np.array([196.,178,184])-c)*(.55*ss(-.20,.0,Y-top))[...,None]; img[by:by+h,bx:bx+w,:3]=c/255; img[by:by+h,bx:bx+w,3]=1; uvs['eyes']=uv
    # mouth and lines: patches laid flat, as large as the rest of the sheet allows
    todo=[]
    for name in('mouth','lines'):
        m=M[name]; n,l=islands(m['T'],len(m['V'])); uvs[name]=np.zeros((len(m['V']),2)); assert name=='mouth' or n==len(ROWS),n
        for i in range(n): v=np.where(l==i)[0]; todo.append((name,v,(lambda d,P=m['V'][v]:flat(P,.7*d)) if name=='mouth' else (lambda d,P=m['V'][v],r=ROWS[i]:strip(P,r,d))))
    best=None
    for d in range(300,90,-5):
        Q=[f(d) for _,_,f in todo]; od=sorted(range(len(todo)),key=lambda i:-Q[i][:,1].max()); sh=Shelf(px,8,0,1016); at=[None]*len(todo)
        try:
            for i in od: at[i]=sh.put(int(np.ceil(Q[i][:,0].max()))+1,int(np.ceil(Q[i][:,1].max()))+1)
        except AssertionError: continue
        best=d; break
    print('patches',len(todo),'density of the lines',best,'px per cm')
    for (name,v,_),q,(x0,y0) in zip(todo,Q,at): uvs[name][v]=(q+[x0+.5,y0+.5])/px
    for name in('mouth','lines'): q=uvs[name][M[name]['T']]*px; e,f=q[:,1]-q[:,0],q[:,2]-q[:,0]; print(name,'triangles without area on the sheet',int((abs(e[:,0]*f[:,1]-e[:,1]*f[:,0])<.5).sum()))
    print('small sheet used down to',sh.y+sh.h,'of',px); chk={}
    for name in('mouth','lines'):
        m=M[name]; C=np.asarray(m['color'],float); im,w=raster(uvs[name],m['T'],C,px); im2,w2=bleed(im,w,5); im2[...,3]=np.where(w,im2[...,3],0 if name=='lines' else 1); im2[...,3]=np.where(w2&~w,bleed(im[...,3:],w,5)[0][...,0],im2[...,3]); img[w2]=im2[w2]
        p=uvs[name][m['T']].mean(1)*px-.5; g=img[np.round(p[:,1]).astype(int),np.round(p[:,0]).astype(int)]; f=C[m['T']].mean(1); e_=abs(g-f).max(1); e_=np.where((g[:,3]<.03)&(f[:,3]<.03),0,e_); chk[name]=(np.percentile(e_,[50,95,100]).round(3).tolist())
    print('colour error in the middle of the triangles',chk); return img,uvs
def hair_sheet(m,px=4096):
    """every lock unrolled into an upright strip: front columns, then the narrow back; one seam at a side edge"""
    T,V,h=m['T'],m['V'],m['h']; n,l=islands(T,len(V)); R=[]
    for i in range(n):
        v=np.where(l==i)[0]; rows=len(np.unique(h[v,3].round(6))); cols=len(v)//rows; g=v.reshape(rows,cols); P=V[g]; wd=np.linalg.norm(np.diff(np.concatenate([P,P[:,:1]],1),axis=1),axis=2); ln=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P.mean(1),axis=0),axis=1))]
        nb=2 if cols==7 else 0; nf=cols-nb; R.append(dict(g=g,wd=wd,ln=ln,nb=nb,nf=nf))
    # height of a strip follows its length, all strips of one row of the sheet share the scale
    tot=sum(r['wd'].mean(0)[:r['nf']-1].sum()+.45*r['wd'].mean(0)[r['nf']-1:].sum() for r in R); order=sorted(range(n),key=lambda i:-R[i]['ln'][-1]); best=None
    def lay(sx,sy):
        sh=Shelf(px,7); at={}
        for i in order:
            r=R[i]; w=r['wd'].mean(0).copy(); w[r['nf']-1:]*=.45; W=max(w.sum()*sx,14); H=max(r['ln'][-1]*sy,20)
            try: at[i]=(*sh.put(int(np.ceil(W)),int(np.ceil(H))),W,H,w)
            except AssertionError: return None
        return at,sh.y+sh.h
    for sy in np.arange(20,70,1.):
        for k in (1.,1.25,1.5,1.8,2.2,2.6):
            q=lay(sy*k,sy)
            if q and (best is None or sy*sy*k>best[0]): best=(sy*sy*k,sy*k,sy,q)
    _,sx,sy,(at,used)=best; print('hair sheet: across',round(sx,1),'along',sy,'px per cm, used down to',used,'of',px)
    src=[];uv=[];Tn=[];base=0
    for i in range(n):
        r=R[i]; x,y,W,H,w=at[i]; g=r['g']; rows,cols=g.shape; g2=np.c_[g,g[:,:1]]; u=np.r_[0,np.cumsum(w)]/w.sum(); X=x+u*W; Y=y+r['ln']/r['ln'][-1]*H; src.append(g2.ravel()); uv.append(np.stack(np.broadcast_arrays(X[None,:],Y[:,None]),-1).reshape(-1,2)/px)
        look={}; ts=T[l[T[:,0]]==i]; inv={int(a):(k//cols,k%cols) for k,a in enumerate(g.ravel())}
        for t in ts:
            rc=[inv[int(a)] for a in t]; cs=[c for _,c in rc]; wrap=max(cs)-min(cs)>cols/2 or (cols==3 and set(cs)=={0,2}); Tn.append([base+a*(cols+1)+(cols if (wrap and c==0) else c) for a,c in rc])
        base+=rows*(cols+1)
    src=np.concatenate(src); uv=np.concatenate(uv); Tn=np.array(Tn); q=uv[Tn]; e,f=q[:,1]-q[:,0],q[:,2]-q[:,0]; A=e[:,0]*f[:,1]-e[:,1]*f[:,0]; print('hair points',len(V),'->',len(src),'triangles',len(Tn),'turned over',int((A>0).sum()),int((A<0).sum()),'empty',int((abs(A)<1e-12).sum())); return src,uv,Tn
if __name__=='__main__':
    M=load(); rebreast(M); img,uvs=small_sheet(M); cv2.imwrite('../export/tex/faceparts_albedo.png',np.round(np.clip(img,0,1)*255).astype(np.uint8)[...,[2,1,0,3]],[cv2.IMWRITE_PNG_COMPRESSION,7]); src,uv,T=hair_sheet(M['hair']); pickle.dump(dict(M=M,small=uvs,hair=dict(src=src,uv=uv,T=T)),open(OUT+'parts.pkl','wb')); print('sheet KB',os.path.getsize('../export/tex/faceparts_albedo.png')//1024)
