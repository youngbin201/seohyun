"""paints shorts and cotton underwear on their shared sheet: albedo, normal, ORM"""
from draw_clean import *; from innermesh import *; from texlib import uvraster,height_to_normal,save,smooth01 as ss; import ao
from lower import rays,legang
from draw_clean import K,GY,CX,fill,label,binary_erosion      # the later imports bring older ones along
def shorts_picture():
    """black cloth of the drawing (enlarged) without piping, outline and the shadow of the hem, continued to all sides; on a straight cm grid"""
    from big import img; from legpaint import px as at; from scipy.ndimage import distance_transform_edt; st_=.03; yy=np.arange(84,75,-st_); xx=np.arange(-18,17,st_); u,v=[c.astype(np.float32) for c in at(*np.meshgrid(xx,yy))]; c=cv2.remap(cv2.GaussianBlur(img().astype(np.float32),(0,0),.9),u,v,cv2.INTER_CUBIC); v_=c.max(2); X,Y=np.meshgrid(xx,yy); M=(v_<122)&(Y>76.7)&(Y<82.0)&(abs(X+1.05)<15.6); lab,n=label(M); k=np.bincount(lab.ravel()); k[0]=0; M=lab==k.argmax(); M=binary_erosion(M,iterations=7); j=distance_transform_edt(~M,return_distances=False,return_indices=True); f=c[j[0],j[1]]; b=cv2.GaussianBlur(f,(0,0),5); f=np.where(M[...,None],f,b); return f,M,xx,yy
def lut_cm(img,X,Y,xx,yy):
    """look-up on the straight cm grid"""
    from scipy.ndimage import map_coordinates; r=(yy[0]-np.asarray(Y))/(yy[0]-yy[1]); c=(np.asarray(X)-xx[0])/(xx[1]-xx[0]); return np.stack([map_coordinates(img[...,k],[r,c],order=1,mode='nearest') for k in range(3)],1)
def lut(img,X,Y):
    X=np.asarray(X,float); mx=(CX+X.ravel()/K).astype(np.float32); my=(GY-np.asarray(Y,float).ravel()/K).astype(np.float32); n=len(mx); w=4096; p=(-n)%w; mx=np.r_[mx,np.zeros(p,np.float32)].reshape(-1,w); my=np.r_[my,np.zeros(p,np.float32)].reshape(-1,w); r=cv2.remap(img.astype(np.float32),mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); return r.reshape((-1,)+img.shape[2:])[:n]
def paint(px=1024):
    M=pickle.load(open('innermesh.pkl','rb')); B=pickle.load(open('../data/meshes.pkl','rb'))['body']; alb=np.zeros((px,px,3)); mask=np.zeros((px,px),bool); h=np.zeros((px,px)); aoS=np.ones((px,px)); rough=np.full((px,px),.9); body=dict(V=B['V'],F=B['T']); d=M['px']*px/1024
    for name in ('shorts','panty','bra'):
        m=M[name]; V,N,T=m['V'],m['N'],m['T']; A=ao.occl(V+N*.06,N,[ao.Rays([dict(V=V,F=T),body])],n=96,eps=.12,tau=7.)[:,0]; key=np.round(V*100).astype(np.int64); _,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel(); A=(np.bincount(inv,A)/np.bincount(inv))[inv]; A=ao.smooth(V,T,A,3)
        im,ok=uvraster(m['uv'],T[:m['painted']],np.c_[V,N,A,m['kind'],m['aux']],px,px); P,n,a,k,x0,x1=im[...,:3][ok],im[...,3:6][ok],im[...,6][ok],np.rint(im[...,7][ok]),im[...,8][ok],im[...,9][ok]; a=np.clip(a/.78,0,1); ph=np.arctan2(P[:,0],P[:,2]); H=np.zeros(len(P)); R=np.full(len(P),.9)
        if name=='shorts':
            pic,Mk,X,Y=shorts_picture(); med=np.median(pic[Mk],0)[::-1]/255; q=V[(m['kind']<2)]; yy=np.linspace(76,83,30); aw=np.array([np.abs(q[np.argsort(abs(q[:,1]-y))[:60]][:,0]).max() for y in yy]); w_=np.interp(P[:,1],yy,aw); xd=-1.05+P[:,0]*15.7/w_; col=lut_cm(pic,xd,np.minimum(P[:,1]-.15,81.8),X,Y)[:,::-1]/255
            r_=rays(P); L=np.clip(.70+2.6*r_,0,1); lo,hi=np.array([34,30,31.])/255,np.array([74,68,70.])/255; rule=lo+(hi-lo)*L[:,None]; t=ss(-.05,.25,n[:,2])*ss(83.6,81.9,P[:,1])*(k==0); C=rule*(1-t[:,None])+col*t[:,None]; g=col.mean(1); H=np.log(np.clip(g/med.mean(),.4,1.8))*.05*t+r_*.05*(1-t); R[:]=.66
            C=C*(1-(1-t)*.28*(1-a)-t*.10*(1-a))[:,None]
            leg=k==2; an=abs(legang(P)); s=ss(132,168,an)*ss(3.4,1.2,abs(P[:,0])); white=np.array([243,241,241.])/255; gr=np.array([212,208,211.])/255; q=white+(gr-white)*(s*.95)[:,None]; q=q*(.93+.07*a[:,None]); ed=np.maximum(ss(.80,.93,x1),ss(.20,.07,x1))[:,None]; q=q+(np.array([44,38,41.])/255-q)*ed*.92; C=np.where(leg[:,None],q,C); R=np.where(leg,.75,R)
            wb=k==3; ga=np.cos(x0*2*np.pi/.62); q=np.array([52,48,50.])/255*(.86+.12*ga*ss(0,.2,x1)*ss(1,.8,x1))[:,None]; C=np.where(wb[:,None],q,C); H=np.where(wb,ga*.018,H); R=np.where(wb,.82,R)
        else:
            base=np.array([242,238,236.])/255; shc=np.array([206,196,200.])/255; C=shc+(base-shc)*ss(.12,.95,a)[:,None]; f=np.clip(x0,0,9)*(k<2); rr=11. if name=='panty' else 11.
            pl=np.cos(ph*rr*2*np.pi/.62+1.3*np.sin(ph*9)); e=np.exp(-np.maximum(f-.55,0)/.55)*(k<2); H=pl*.016*e; C=C*(1-.035*e*(.5-.5*pl))[:,None]
            if name=='panty':   # seams of the gusset
                for y0,sg in ((83.2,1),(82.4,-1)): dd=abs(P[:,1]-(y0-.10*P[:,0]**2*.25)); on=(P[:,2]*sg>0)&(k<2)&(abs(P[:,0])<4.4); b=np.exp(-(dd/.07)**2)*on; C=C*(1-.13*b)[:,None]; H-=.03*b
            if name=='bra':      # one sewn seam over each cup, from the strap past the foremost part into the fold, and the seam of the side panel
                on=(k<2)&(P[:,2]>0); xs=np.interp(P[:,1],[108.1,110.6,113.6,116.4,120.,124.6],[6.2,6.7,7.4,7.6,7.3,6.7]); w_=.5+.5*abs(n[:,2]); dd=abs(abs(P[:,0])-xs)*w_; b=np.exp(-(dd/.05)**2)*on; lip=np.exp(-((dd-.13)/.06)**2)*on; st_=np.exp(-((dd-.24)/.035)**2)*on*(np.cos(P[:,1]*2*np.pi/.34)>-.2)
                C=C*(1-.17*b-.05*st_)[:,None]; H+=-.045*b+.016*lip-.008*st_
            el=k>=2; rib=np.cos(x0*2*np.pi/.30); q=np.array([236,232,231.])/255*(.86+.14*a)[:,None]*(1-.10*ss(.84,1.,x1)-.10*ss(.16,.0,x1))[:,None]; C=np.where(el[:,None],q*(1-.02*(rib<0))[:,None],C); H=np.where(el,.006*rib,H); R=np.where(el,.82,.93)
        alb[ok]=C; h[ok]=H; aoS[ok]=a; rough[ok]=R; mask|=ok
    n=height_to_normal(h,d,d,mask)*.5+.5; W=int(6); return M,bleed(alb,mask,W,[.6,.58,.58]),bleed(n,mask,W,[.5,.5,1]),bleed(np.stack([.35+.65*aoS,rough,0*rough],-1),mask,W,[1,.9,0])
if __name__=='__main__':
    import os; M,a,n,o=paint(); D='../../viewer/assets/'; save(D+'inner_albedo.jpg',a,88); save(D+'inner_normal.jpg',n,86,True); save(D+'inner_orm.jpg',cv2.resize(o,(512,512),interpolation=cv2.INTER_AREA),82); print({f:os.path.getsize(D+f'inner_{f}.jpg')//1024 for f in ('albedo','normal','orm')})
    cv2.imwrite(S+'ti0.png',np.hstack([cv2.imread(D+'inner_albedo.jpg'),cv2.imread(D+'inner_normal.jpg')]))
