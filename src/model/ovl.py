"""do pieces of the skin lie on top of each other on their sheet? (half of the body only, the other half is mirrored on purpose)"""
import pickle,numpy as np
def overlaps(uv,T,px=2048):
    P=uv[T]*px; cov=np.full((px,px),-1); out=[]
    for t in range(len(T)):
        p=P[t]; x0,y0=np.floor(p.min(0)).astype(int); x1,y1=np.ceil(p.max(0)).astype(int); X,Y=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5); d=(p[1,1]-p[2,1])*(p[0,0]-p[2,0])+(p[2,0]-p[1,0])*(p[0,1]-p[2,1])
        if abs(d)<1e-9: continue
        a=((p[1,1]-p[2,1])*(X-p[2,0])+(p[2,0]-p[1,0])*(Y-p[2,1]))/d; e=((p[2,1]-p[0,1])*(X-p[2,0])+(p[0,0]-p[2,0])*(Y-p[2,1]))/d; k=(a>1e-3)&(e>1e-3)&(a+e<1-1e-3); yy,xx=Y[k].astype(int),X[k].astype(int); ok=(yy>=0)&(yy<px)&(xx>=0)&(xx<px); yy,xx=yy[ok],xx[ok]; o=cov[yy,xx]
        for j in np.unique(o[o>=0]): out.append((t,j,int((o==j).sum())))
        cov[yy,xx]=t
    return out
if __name__=='__main__':
    from collections import Counter; import sys; from extras2 import load; M=load()
    for name in sys.argv[1:] or ('body','face'):
        b=M[name]; V,uv,T=b['V'],b['uv'],b['T']; ch=np.asarray(b['chart']) if 'chart' in b else np.zeros(len(V),int); c=V[T].mean(1); T=T[c[:,0]>0]; c=V[T].mean(1); O=overlaps(uv,T); C=Counter()
        for t,j,n in O: C[(int(ch[T[t,0]]),int(ch[T[j,0]]))]+=n
        print(name,'overlapping pairs',len(O),'pixels by charts',C.most_common(8))
        for t,j,n in sorted(O,key=lambda a:-a[2])[:12]: print('  ',n,c[t].round(1),'chart',ch[T[t,0]],'|',c[j].round(1),'chart',ch[T[j,0]])
