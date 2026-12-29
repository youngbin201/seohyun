"""VRChat, step 5: the pictures as layered PSD files (flat colour / folds and detail as multiply / highlights as add / UV lines hidden), so that recolouring takes one click. Run from ../model:  python ../vrchat/psd.py <out folder> [name ...]"""
import sys,os,pickle,cv2,numpy as np,scipy.sparse as sp,scipy.sparse.csgraph as cg
from PIL import Image
from psd_tools import PSDImage
from psd_tools.constants import BlendMode,Compression
C=pickle.load(open('../vrchat/build/vrc.pkl','rb')); TX='../../export/textures/'; out=sys.argv[1]; os.makedirs(out,exist_ok=True)
def mask(ps,S,grow=9):
    m=np.zeros((S,S),np.uint8)
    for uv,T in ps: cv2.fillPoly(m,list(np.round(uv[T]*S*16).astype(np.int32)),255,shift=4) if False else [cv2.fillConvexPoly(m,q,255,shift=4) for q in np.round(uv[T]*S*16).astype(np.int32)]
    return cv2.dilate(m,np.ones((grow,grow),np.uint8)) if grow else m
def wires(ps,S):
    m=np.zeros((S,S,4),np.uint8); a=np.zeros((S,S),np.uint8)
    for uv,T in ps: cv2.polylines(a,list(np.round(uv[T]*S*16).astype(np.int32)),True,255,1,cv2.LINE_AA,shift=4)
    m[...,:3]=(40,120,255); m[...,3]=a; return m
def P(obj=None,mat=None): return [(p['uv'],p['T']) for p in C['parts'] if (obj is None or p['obj']==obj) and (mat is None or p['mat']==mat)]
def split(img,m):
    """flat colour, multiply and add layers that give the picture back"""
    x=img.astype('f4'); base=np.percentile(x[m>0],99.0,axis=0); base=np.maximum(np.round(base),8); mul=np.clip(np.round(x/base*255),0,255); add=np.clip(x-np.round(base*mul/255),0,255); return base,mul,add
rgba=lambda c,a:Image.fromarray(np.dstack([np.clip(c,0,255).astype(np.uint8),a.astype(np.uint8)]),'RGBA')
def save(name,S,groups,uv,back=None):
    psd=PSDImage.new('RGB',(S,S)); put=lambda im,n,mode=BlendMode.NORMAL:psd.create_pixel_layer(im,name=n,blend_mode=mode,compression=Compression.RLE)
    if back is not None: put(Image.new('RGBA',(S,S),tuple(int(v) for v in back)+(255,)),'Background')
    for title,ls in groups:
        L=[put(im,n,mode) for n,im,mode in ls]
        if len(groups)>1 or len(ls)>1: psd.create_group(L,name=title)
    g=put(Image.fromarray(wires(uv,S)[...,:],'RGBA'),'UV (guide)'); g.visible=False; f=os.path.join(out,name+'.psd'); psd.save(f); return f
def check(f,img,m):
    c=np.asarray(PSDImage.open(f).composite(force=True).convert('RGB')).astype(int); d=abs(c-img.astype(int)).max(2)[m>0]; print(f'  {os.path.basename(f)} {os.path.getsize(f)/1e6:.1f} MB, layers give the picture back within {np.percentile(d,99.9):.0f}/255 (worst {d.max()})',flush=True)
def cloth(name,tex,items):
    img=cv2.cvtColor(cv2.imread(TX+tex+'_albedo.png')[...,:3],cv2.COLOR_BGR2RGB); S=len(img); G=[]; all_=np.zeros((S,S),np.uint8)
    for t,ps in items:
        m=mask(ps,S); m[all_>0]=0; all_|=m; b,mu,ad=split(img,m); ls=[('Color',rgba(np.broadcast_to(b,img.shape),m),BlendMode.NORMAL),('Detail (multiply)',rgba(mu,m),BlendMode.MULTIPLY)]
        if ad[m>0].max()>1: ls.append(('Highlight (add)',rgba(ad,m),BlendMode.LINEAR_DODGE))
        G.append((t,ls))
    f=save(name,S,G,sum((p for _,p in items),[]),back=np.median(img[all_>0],0)); check(f,img,mask(sum((p for _,p in items),[]),S,0))
def faceparts():
    i=cv2.imread(TX+'faceparts_albedo.png',-1); img=cv2.cvtColor(i[...,:3],cv2.COLOR_BGR2RGB); al=i[...,3]; S=len(img); found={}
    for p in C['parts']:
        if p['mat'] not in('Face_Lines','Face_Parts'): continue
        T=p['T']; e=np.r_[T[:,[0,1]],T[:,[1,2]]]; n,l=cg.connected_components(sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(len(p['V']),)*2)); mv=lambda k,q:float(np.linalg.norm(p['morph'][k][q],axis=1).mean())
        for a in np.unique(l[T]):
            q=l==a; y=p['V'][q][:,1].mean(); x=p['V'][q][:,0].mean(); t='Mouth' if y<1.41 else 'Iris' if mv('Look_L',q)>1e-4 else 'Eyebrow' if mv('Brow_Up_L',q)+mv('Brow_Up_R',q)>1e-3 else 'Eye white' if p['mat']=='Face_Parts' else 'Eyelashes and lines'; found.setdefault(t,[]).append((p['uv'],T[q[T[:,0]]]))
    used=np.zeros((S,S),np.uint8); G=[]
    for t in('Eye white','Iris','Eyelashes and lines','Eyebrow','Mouth'):
        if t not in found: continue
        m=mask(found[t],S,7); m[used>0]=0; used|=m; G.append((t,rgba(img,np.where(m>0,al,0)),BlendMode.NORMAL))
    f=save('Face_Parts',S,[('Parts',G)],sum(found.values(),[])); c=np.asarray(PSDImage.open(f).composite(force=True).convert('RGBA')).astype(int); m=mask(sum(found.values(),[]),S,0)>0; print('  Face_Parts.psd',round(os.path.getsize(f)/1e6,1),'MB',[g[0] for g in G],'alpha within',int(abs(c[...,3]-al)[m].max()))
JOB=dict(Hoodie=lambda:cloth('Hoodie','hoodie',[('Hoodie',P('Hoodie'))]),Clothes=lambda:cloth('Shorts_Underwear','inner',[('Shorts',P('Shorts')),('Bra',P('Bra')),('Panty',P('Panty'))]),Face=lambda:cloth('Face','face',[('Face',P(mat='Skin_Face'))]),Body=lambda:cloth('Body','body',[('Body',P('Body_base'))]),Hair=lambda:cloth('Hair','hair',[('Hair',P('Hair'))]),Parts=faceparts)
if __name__=='__main__': [JOB[k]() for k in(sys.argv[2:] or JOB)]
