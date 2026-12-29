"""largest twist between a long bone and its helper, and between helper and hand/foot, in every motion (degrees)"""
import pickle,sys,numpy as np
from rig2 import J
def ang(q,ax): return np.degrees(2*np.arctan2(q[:,:3]@ax,q[:,3]))
def run(path):
    A=pickle.load(open(path,'rb'))
    for a in A:
        r=a['rot']; g=lambda n:np.asarray(r[n],float) if n in r else np.tile([0,0,0,1.],(len(a['t']),1)); o=[]
        for h,c in (('upperArm','lowerArm'),('lowerArm','hand'),('thigh','calf'),('calf','foot')):
            for S in 'LR':
                ax=J[c+S]-J[h+S]; ax=ax/np.linalg.norm(ax); q=g(h+'Twist'+S); t=(ang(q,ax)+180)%360-180; q2=g(c+S) if h in('lowerArm','calf') else None; o.append(f"{h[:-0 or None]}{S} {np.abs(t).max():.0f}"+(f"/{np.abs((ang(q2,ax)+180)%360-180).max():.0f}" if q2 is not None else ''))
        print(a['id'].ljust(11),' '.join(o))
if __name__=='__main__': run(sys.argv[1] if len(sys.argv)>1 else '../data/anims.pkl')
