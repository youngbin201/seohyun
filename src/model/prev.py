from eyes import *; from rast import sheet; import sys, rast, paint
render=lambda *a,**k:rast.render(*a,**k)[...,::-1] if k.get('mode')=='flat' else rast.render(*a,**k)
d=pickle.load(open('h2.pkl','rb')); H,X,X2=d['H'],d['X'],d['X2']; fc=Face(H,X); H.M3,Q3=cc(len(X2),H.Q2); H.F3=tris(H.M3@X2,Q3); print('lid fit residual',round(fc.lidres,3)); parts=build(fc); con,_=concept(); K=.121;GY=1350.;CX=354.9
def ms(col=True):
    V,Fh=(H.M3@X2,H.F3); n=normals(V,Fh); C=paint.skin(V); C=C+(paint.HATCH-C)*(.62*paint.hatch(V))[:,None]
    o=[dict(V=V,F=Fh,N=n,color=C/255)]
    for sg in (1,-1):
        P,Q,c=eyeball(fc,sg); o.append(dict(V=P,F=Q,color=c/255))
        for k,L in parts.items():
            for P,Q,c in L: o.append(dict(V=P*[sg,1,1],F=Q,color=c/255))
    mz=lambda x,y:fc.z(x,y); P,Q=ribbon(fc,mouthline(X,H),lambda u:.05+.09*st(0,.08,u)*st(1,.92,u),33,.05,z=mz); u=abs(P[:,0])/1.56; o.append(dict(V=P,F=Q,color=(np.array([146.,100,90])+(np.array([92.,56,52])-np.array([146.,100,90]))*st(.45,1,u)[:,None])/255))
    P,Q=ribbon(fc,[(-.10,141.45),(-.10,141.24),(-.10,141.03)],lambda u:.11*np.minimum(1,np.minimum(u/.2+.3,(1-u)/.2+.3)),5,.03,z=mz); o.append(dict(V=P,F=Q,color=np.tile([188.,148,138],(len(P),1))/255)); return o
if __name__=='__main__':
    o=ms(); span=17.; h=1100; w=1000; ims=[]
    im=render(o,0,0,center=(0,142.5,0),span=span,size=(w,h),mode='flat',bg=(.25,.22,.24)); s=h/span
    M=np.float32([[1/(s*K),0,CX-(w/2)/(s*K)],[0,1/(s*K),GY-(142.5+span/2)/K]]); c=cv2.warpAffine(con,M,(w,h),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP); cv2.imwrite(S+'f1.png',np.hstack([c,im,(c*.5+im*.5).astype(np.uint8)])); q=(slice(280,560),slice(20,980)); cv2.imwrite(S+'f3.png',np.vstack([cv2.resize(v[q],None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC) for v in (c,im)]))
    sheet([rast.render(o,a,e,center=(0,143.5,1),span=20,size=(620,620),mode='flat',persp=.004,bg=(.25,.22,.24)) for a,e in ((25,0),(50,0),(90,0),(0,-28),(30,-25),(0,25),(-35,15),(70,-15))],4,S+'f2.png')
