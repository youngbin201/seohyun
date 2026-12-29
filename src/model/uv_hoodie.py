"""pattern sheet of the hoodie: front, back, two sleeves, hood; level 1 mesh"""
from uvtool import *; from mesh2 import *; import pickle
from hoodC import loops
def corners(c,sub=1):
    """per-corner cage coordinates carried through Catmull-Clark (same face order as cc)"""
    c=np.asarray(c,float)
    for _ in range(sub):
        o=[]
        for k in range(4): a=c[:,k]; o.append(np.stack([a,(a+c[:,(k+1)%4])/2,c.mean(1),(a+c[:,(k-1)%4])/2],1))
        c=np.concatenate(o)
    return c
def build(o,show=False):
    H=o['H']; n1=o['n1']; X=o['X2'][:n1]; Q=H['Q1']; T1=H['T1']; c=corners(o['corn']); t,side=T1[:,0],T1[:,3]; C=[]   # c: (row, column)
    assert len(c)==len(Q)
    sg=np.where(side==0,1,-1)[:,None]
    for name,sel in (('front',(t==0)|(t==2)),('back',(t==1)|(t==3))):
        q=np.where(sel)[0]; j,i=c[q,:,0],c[q,:,1]; row=np.where(t[q][:,None]>=2,13+j,j); s=1 if name=='front' else -1; u0=np.stack([i*2.4*sg[q]*s,row*2.4],-1); C.append((name,q,np.zeros((len(q),4),int),u0))
    for name,sd in (('sleeveL',0),('sleeveR',1)):
        q=np.where((t==4)&(side==sd))[0]; j,i=c[q,:,0],c[q,:,1]; mid=i.mean(1)[:,None]; ii=np.where(mid>8,i-16,i); w=(ii<-7.99).astype(int); u0=np.stack([ii*2.4,-j*2.4],-1); C.append((name,q,w,u0))
    out=[]; 
    for name,q,key,u0 in C:
        ids,vv,uv0=chart(Q[q],key,u0); T=quads2tri(ids); uv=arap(X[vv],T,uv0,60); s,fl=quality(X[vv],T,uv); up=(0,1,0); uv=upright(uv,X[vv],up); out.append(dict(name=name,faces=q,ids=ids,v=vv,uv=uv)); print(name,len(vv),'stretch',np.percentile(s,[1,50,99]).round(2),'flipped',fl,'size',np.ptp(uv,axis=0).round(1))
    h=o['hood']; m,n=h['m'],h['n']; HQ=h['Q']; r=HQ//n; l=HQ%n; rc=r.min(1); lc=l.min(1); half=(m-1)//2; cut=14
    for name,sel in (('hoodL',(rc<half)&(lc<cut)),('hoodR',(rc>=half)&(lc<cut)),('liningL',(rc<half)&(lc>=cut)),('liningR',(rc>=half)&(lc>=cut))):
        q=np.where(sel)[0]; u0=np.stack([r[q]*1.9,l[q]*2.0],-1).astype(float); ids,vv,uv0=chart(HQ[q],np.zeros((len(q),4),int),u0); T=quads2tri(ids); uv=arap(h['V'][vv],T,uv0,150,scale=np.full(len(vv),.6 if 'lin' in name else 1.)); s,fl=quality(h['V'][vv],T,uv); uv=upright(uv,h['V'][vv],(0,1,0)); print(name,len(vv),'stretch',np.percentile(s,[1,50,99]).round(2),'flipped',fl,'size',np.ptp(uv,axis=0).round(1)); out.append(dict(name=name,faces=q,ids=ids,v=vv,uv=uv))
    return out
if __name__=='__main__':
    import cords; o=cords.remake(pickle.load(open('hoodie3.pkl','rb')))
    import os
    if os.path.exists('hoodfit_x.pkl'): i,x=pickle.load(open('hoodfit_x.pkl','rb')); o['X2']=o['X2'].copy(); o['X2'][i]=x   # the pattern is laid out for the fitted sleeves
    C=build(o); pickle.dump(C,open('hooduv0.pkl','wb'))
    import cv2; im=np.full((900,2600,3),255,np.uint8); x0=10
    for ch in C:
        uv=ch['uv']; lo=uv.min(0); p=(uv-lo)*8; w=np.ptp(uv,axis=0)*8; pts=np.stack([p[:,0]+x0,860-p[:,1]],1)
        for q in ch['ids']: cv2.polylines(im,[np.round(pts[q]*8).astype(np.int32)],True,(120,90,60),1,cv2.LINE_AA,3)
        cv2.putText(im,ch['name'],(int(x0),890),0,.6,(0,0,200),1); x0+=w[0]+20
    cv2.imwrite('../out/r/uvh.png',im[:,:int(x0)+10])
    # lips and cords get little strips, then everything goes onto one sheet
    L=[]
    for k,l,R in o['lips']:
        P=[o['X2'][l]]+R; m=len(l); s=np.r_[0,np.cumsum(np.linalg.norm(np.roll(P[1],-1,0)-P[1],axis=1))]; t=np.r_[0,np.cumsum([np.linalg.norm(b-a,axis=1).mean() for a,b in zip(P[:-1],P[1:])])]; f=.5; I=np.arange(len(P)*(m+1)).reshape(len(P),m+1); ids=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4); uv=np.stack([np.tile(s*f,len(P)),np.repeat(-t*.8,m+1)],1); L.append(dict(name='lip_'+k,ids=ids,uv=uv,n=(len(P),m+1)))
    for sg,c in o['cords'].items():
        n=len(c['V'])//6; s=np.asarray(c['s'])*.8; I=np.arange(n*7).reshape(n,7); ids=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4); uv=np.stack([np.tile(np.array([0,.25,.75,1.,1.25,1.75,2.])*.8,n),np.repeat(-s,7)],1); L.append(dict(name='cord'+str(sg),ids=ids,uv=uv,n=(n,7)))
    A=C+L; W=113.; P,h=bitpack([(c['uv'],c['ids'],(0,) if c['name'] in ('front','back','sleeveL','sleeveR') else (0,1,2,3)) for c in A],W,.5); ar=lambda c:(lambda d,e:np.abs(d[:,0]*e[:,1]-d[:,1]*e[:,0]).sum()/2)(c['uv'][c['ids'][:,2]]-c['uv'][c['ids'][:,0]],c['uv'][c['ids'][:,3]]-c['uv'][c['ids'][:,1]]); print('sheet',W,'x',round(h,1),'fill',round(sum(ar(c) for c in A)/(W*h),2))
    for c,p in zip(A,P): c['sheet']=p
    pickle.dump(dict(charts=A,W=W,H=h),open('hooduv.pkl','wb')); im=np.full((int(h*12),int(W*12),3),255,np.uint8)
    for c in A:
        q=np.stack([c['sheet'][:,0]*12,(h-c['sheet'][:,1])*12],1)
        for f in c['ids']: cv2.polylines(im,[np.round(q[f]*8).astype(np.int32)],True,(120,90,60),1,cv2.LINE_AA,3)
    cv2.imwrite('../out/r/uvh.png',im)
