from bodybase import *
def sym(P,W,bones):
    """mirror partner of every vertex, and the averaged symmetric shape / weights"""
    from scipy.spatial import cKDTree; t=cKDTree(P); d,j=t.query(P*[-1,1,1]); return d,j
b=build(); mp,rep=weld(b['V'],b['F'],.004); P=b['V'][rep]; G=mp[b['F']]; W=b['W'][rep]; d,j=sym(P,W,b['bones']); print('mirror error max',d.max().round(3),'mutual',(j[j]==np.arange(len(P))).mean())
def cut(V,F,axis,v,mask=None):
    """points where the surface crosses the plane"""
    s=V[:,axis]-v; T=F if mask is None else F[mask[F].all(1)]; o=[]
    for a,c in ((0,1),(1,2),(2,0)):
        p,q=T[:,a],T[:,c]; k=(s[p]*s[q]<0); t=s[p[k]]/(s[p[k]]-s[q[k]]); o.append(V[p[k]]+(V[q[k]]-V[p[k]])*t[:,None])
    return np.concatenate(o)
if __name__=='__main__':
    bn=b['bones']; arm=W[:,[i for i,n in enumerate(bn) if any(k in n for k in ('UpperArm','LowerArm','Hand','Thumb','Index','Middle','Ring','Little','Sleeve'))]].sum(1); leg=W[:,[i for i,n in enumerate(bn) if any(k in n for k in ('UpperLeg','LowerLeg','Foot','Toe'))]].sum(1)
    print([n for n in bn if 'Hair' not in n])
    print('torso (arms excluded): y, half width, z range')
    for y in list(range(78,136,3)): 
        c=cut(P,G,1,y,arm<.5); c=c[c[:,0]>0]; print(y,round(c[:,0].max(),2),np.round([c[:,2].min(),c[:,2].max()],2),end=' | ')
    print('\nleg: y, x range, z range')
    for y in range(2,84,4):
        c=cut(P,G,1,y); c=c[c[:,0]>0]; print(y,np.round([c[:,0].min(),c[:,0].max()],2),np.round([c[:,2].min(),c[:,2].max()],2),end=' | ')
    print('\narm: x, y range, z range')
    for x in (12,14,16,18,20,24,28,32,36,40,44,48,52,54,56,60): c=cut(P,G,0,x,arm>.3); print(x,np.round([c[:,1].min(),c[:,1].max()],2),np.round([c[:,2].min(),c[:,2].max()],2),end=' | ')
