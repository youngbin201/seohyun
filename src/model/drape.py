"""how the long hair rests: every chain settles on the bare torso and on the dressed one (hood included)"""
import numpy as np,pickle,json
from scipy.ndimage import map_coordinates
Z=np.load('../data/collider.npz'); h,LO=float(Z['h']),Z['LO']
def field(A):
    G=np.stack(np.gradient(A,h),0)
    def f(P): c=((P-LO)/h).T; d=map_coordinates(A,c,order=1,mode='nearest'); g=np.stack([map_coordinates(G[k],c,order=1,mode='nearest') for k in range(3)],1); ins=((P>LO)&(P<LO+h*(np.array(A.shape)-1))).all(1); return np.where(ins,d,9.),g/np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-9)
    return f
SK=(np.array([0,147.6,-1.0]),np.array([9.3,10.9,10.3]))
def settle(P0,f,mar,k0,k1,sag,it=900,smooth=.16,keepx=.25,gx=.3):
    n=len(P0); L=np.linalg.norm(np.diff(P0,axis=0),axis=1); u=np.linspace(0,1,n); k=k0*(k1/k0)**u; P=P0.copy()
    for s in range(it):
        a=min(1,(it-s)/200)
        for i in range(1,n): t=P[i-1]+(P0[i]-P0[i-1]); P[i]+=(t-P[i])*k[i]; P[i,1]-=sag*a
        Q=P.copy(); P[1:-1]+=((Q[:-2]+Q[2:])/2-Q[1:-1])*smooth
        P[1:,0]+=(P0[1:,0]-P[1:,0])*keepx; d,g=f(P); g=g*[gx,1,1]; g/=np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-9); e=np.maximum(mar-d,0)*(np.arange(n)>0); P+=g*e[:,None]*.8
        q=(P-SK[0])/(SK[1]+.25); r=np.linalg.norm(q,axis=1); m=(r<1)&(np.arange(n)>0); P[m]=SK[0]+(P[m]-SK[0])/r[m][:,None]
        for i in range(1,n): v=P[i]-P[i-1]; P[i]=P[i-1]+v/np.linalg.norm(v)*L[i-1]
    return P
st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
def clearof(P,f,mar=.45,it=60):
    """a lock that lies on the chest never sinks into it: pushed out softly, lengths kept"""
    P=P.copy(); L=np.linalg.norm(np.diff(P,axis=0),axis=1)
    for _ in range(it):
        d,g=f(P); e=np.maximum(mar-d,0); e[:3]=0
        if e.max()<.02: break
        P+=g*[.3,.6,1.]*e[:,None]
        for i in range(1,len(P)): v=P[i]-P[i-1]; P[i]=P[i-1]+v/np.linalg.norm(v)*L[i-1]
    return P
def fronts():
    """front surface of the hoodie and of the bare chest above a point (x, y)"""
    from hoodC import Front; from skinmesh import build; m=pickle.load(open('hoodmesh.pkl','rb')); k=m['part']<5; hf=Front(m['V'],m['F'][k[m['F']].all(1)],box=(-19,19,100,140)); b=build()[0]['body']; bf=Front(b['V'],b['T'],box=(-19,19,100,140)); return lambda P:np.stack([hf(P[:,:2]),bf(P[:,:2])],1)
if __name__=='__main__':
    HB=fronts()
    m=pickle.load(open('hairmesh.pkl','rb')); F=dict(bare=field(Z['U']),worn=field(Z['D'])); out=dict(bare={},worn={})
    for c in m['C']:
        P=c['P']; fam=c['fam']; 
        if fam[:4] not in('back','side') and c['name'] not in('hairFly3','hairFly4'): continue
        if fam[:4]=='side':    # the locks are modelled lying on the hoodie; without it they lie the same way on the chest
            w=(HB(P)[:,0]-HB(P)[:,1])*st(130.5,125.5,P[:,1]); q=P.copy(); q[:,2]-=w; L=np.linalg.norm(np.diff(P,axis=0),axis=1); b=q.copy()
            for i in range(1,len(P)): v=q[i]-q[i-1]; b[i]=b[i-1]+v/np.linalg.norm(v)*L[i-1]
            out['worn'][c['name']]=clearof(P,F['worn']); out['bare'][c['name']]=b=clearof(b,F['bare']); print(c['name'],'dist worn',F['worn'](P)[0].round(1),'bare',F['bare'](b)[0].round(1)); continue
        for s,f in F.items(): mar=np.full(len(P),(.9 if fam=='back' else .55 if fam[:4]=='side' else 1.6)); q=settle(P,f,mar,.30,.02 if s=='worn' else .006,.035 if s=='bare' else .02); out[s][c['name']]=q; d=f(q)[0]
    pickle.dump(out,open('drape.pkl','wb'))
    for n in ('hairBack1','hairBack3','hairBack5','hairSide1L','hairSide2L'):
        c=[c for c in m['C'] if c['name']==n][0]; print(n); print('  model',' '.join(f'{p[0]:.0f},{p[1]:.0f},{p[2]:.0f}' for p in c['P'])); [print('  '+s,' '.join(f'{p[0]:.0f},{p[1]:.0f},{p[2]:.0f}' for p in out[s][n]),'dist',F[s](out[s][n])[0].round(1)) for s in out]
