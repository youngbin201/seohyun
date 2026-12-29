"""welded, symmetric CC0 base (torso, arms, legs, hands, feet, head) as quads, in cm, T-pose, feet on y=0"""
from tools import *; from base import *; from mesh2 import *
Y0=3.57
def build():
    d=load(); B=d['meshes']['Body.baked']; F=d['meshes']['Face.baked']; V=[];FF=[];o=0;src=[];names=B['names']; allb=sorted(set(B['names'])|set(F['names'])); bi={n:i for i,n in enumerate(allb)}; W=[];part=[];T=[];uv=[]
    for k,m in enumerate((B,F)):
        for mat,f in m['prims']:
            if 'SKIN' in mat: FF.append(f+o); part+=[(k,mat)]*len(f)
        V.append(m['V']-[0,Y0,0]); w=np.zeros((len(m['V']),len(allb))); 
        for c in range(4): np.add.at(w,(np.arange(len(w)),np.array([bi[n] for n in m['names']])[m['J'][:,c]]),m['W'][:,c])
        W.append(w); o+=len(m['V']); uv.append(m['uv'])
    V=np.concatenate(V); W=np.concatenate(W); FF=np.concatenate(FF); uv=np.concatenate(uv); nb=len(B['V'])
    T=np.zeros((len(F['T']),len(V),3)); T[:,nb:]=np.array(F['T'])
    return dict(V=V,F=FF,W=W,bones=allb,T=T,tn=F['tn'],nb=nb,joints={k:v-[0,Y0,0] for k,v in d['joints'].items()},uv=uv,face=F)
if __name__=='__main__':
    b=build(); V,F=b['V'],b['F']; mp,rep=weld(V,F,.004); P=V[rep]; G=mp[F]; e=np.sort(np.concatenate([G[:,[0,1]],G[:,[1,2]],G[:,[2,0]]]),1); ue,c=np.unique(e,axis=0,return_counts=True); bd=ue[c==1]; n=len(P)
    nc,l=connected_components(sp.coo_matrix((np.ones(len(ue)),(ue[:,0],ue[:,1])),shape=(n,n)),directed=False); print('pieces',nc)
    for q in range(nc):
        s=np.where(l==q)[0]; bb=[i for i in np.unique(bd) if l[i]==q]; print(q,len(s),np.round(P[s].min(0),1),np.round(P[s].max(0),1),'border',len(bb))
