"""joint positions of the new body in its A-pose and its skin weights on the character's own bones"""
from sculpt import *; from mesh2 import *; import pickle; from body import BONES,SKEL; from bodyE import down
d=pickle.load(open('b3.pkl','rb')); X,Q,m=d['X'],d['Q'],d['m']; W=np.asarray(d['W']); bn=d['bn']; col=lambda n:W[:,bn.index(n)]; VR=dict(hips='J_Bip_C_Hips',spine='J_Bip_C_Spine',chest='J_Bip_C_Chest',upperChest='J_Bip_C_UpperChest',neck='J_Bip_C_Neck',head='J_Bip_C_Head')
for S in 'LR':
    VR.update({b+S:f'J_Bip_{S}_{v}' for b,v in dict(shoulder='Shoulder',upperArm='UpperArm',lowerArm='LowerArm',hand='Hand',thigh='UpperLeg',calf='LowerLeg',foot='Foot',toes='ToeBase').items()})
    for f,v in dict(thumb='Thumb',index='Index',middle='Middle',ring='Ring',pinky='Little').items(): VR.update({f'{f}{k}{S}':f'J_Bip_{S}_{v}{k}' for k in (1,2,3)})
def ring(a,b):
    """centre of the blend between two bones"""
    w=col(VR[a])*col(VR[b]); return (X*w[:,None]).sum(0)/w.sum(),w.sum()
if __name__=='__main__':
    for a,b in (('hips','spine'),('spine','chest'),('chest','upperChest'),('upperChest','neck'),('neck','head'),('upperChest','shoulderL'),('shoulderL','upperArmL'),('upperArmL','lowerArmL'),('lowerArmL','handL'),('hips','thighL'),('thighL','calfL'),('calfL','footL'),('footL','toesL'),('handL','index1L'),('handL','middle1L'),('handL','pinky1L'),('handL','thumb1L'),('thumb1L','thumb2L'),('middle1L','middle2L')): c,w=ring(a,b); print(a,b,c.round(2),round(float(w),1))
    J=d['JT']; print({k:down(np.array(v)[None])[0].round(2).tolist() for k,v in J.items() if v is not None and k[:3] in('upp','low','han','mid','thu')})
    f=tris(X,Q)
    for y in (4,7,9.6,12,20,30,40,46,48.4,51,55,60,70,76,80,84,88,92,96,100,105,110,115,120,125,128,131,134,137):
        import numpy as np
        r=[]
        a=X[(abs(X[:,1]-y)<.8)&(X[:,0]>0)&(d['wa']<.4)]; r=(a.min(0).round(1).tolist(),a.max(0).round(1).tolist()); print(y,'x',r[0][0],r[1][0],'z',r[0][2],r[1][2])
