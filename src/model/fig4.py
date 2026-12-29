"""joints and weights of the slender figure, and a look at it with the arms hanging (always dressed)"""
from fig3 import *
import rig2, retarget as RT, helpers, posing
from body import BONES
def joints(D):
    J={k:np.array(v,float) for k,v in pickle.load(open('../start/rig2_boxy.pkl','rb'))['joints'].items()}; j=D['J3']
    new=dict(shoulder=(2.0,128.0,-.6),upperArm=tuple(j['S']),lowerArm=tuple(j['E']+[0,0,-.1]),thigh=(8.1,84.2,-.5),calf=(5.95,49.2,.75),breast=(6.0,119.3,3.9))
    for k,v in new.items():
        for S,sg in (('L',1),('R',-1)): J[k+S]=np.array(v)*[sg,1,1]
    J.update(hips=np.array([0,90.5,-.4]),spine=np.array([0,95.5,.6]),chest=np.array([0,102.5,.8]),upperChest=np.array([0,111.5,-.4]))
    for S in 'LR':
        for a,b in (('upperArm','lowerArm'),('lowerArm','hand'),('thigh','calf'),('calf','foot')): J[a+'Twist'+S]=.5*(J[a+S]+J[b+S])
    return J
def weights(D,J):
    rig2.J.clear(); rig2.J.update(J); bn=pickle.load(open('fig1_bn.pkl','rb')); rig2.bn[:]=bn; W=rig2.own(np.asarray(D['W']),D['X']); X=D['X']; e=np.linalg.norm((np.c_[abs(X[:,0]),X[:,1:]]-[12.2,119.3,.2])/[5.2,4.6,5.5],axis=1); return rig2.diffuse(W,tris(X,D['Q']),35,.5,keep=1-st(1.15,.45,e))      # the web of the arm pit gives way softly when the arm goes up
def use(J):
    RT.J0.clear(); RT.J0.update(J); posing.J0=RT.J0
def hang(J,down=78.,bend=12.,clav=0.,out=0.):
    """world rotations with hanging arms; down: degrees under the horizon, bend at the elbow (forwards)"""
    R={b:np.eye(3)[None].copy() for b in BONES}; un=lambda v:v/np.linalg.norm(v)
    for S,sg in (('L',1),('R',-1)):
        u=un(J['lowerArm'+S]-J['upperArm'+S]); f=un(J['hand'+S]-J['lowerArm'+S]); a=np.radians(down); t=np.array([sg*np.cos(a),-np.sin(a),0.]); C=rotz(-sg*np.radians(clav)); Ru=RT.between(u[None],t[None])[0]; axis=np.array([-1.,0,0]); f1=Ru@f; Rl=aa(axis,np.radians(bend))@Ru; R['shoulder'+S][0]=C
        for b in ('upperArm','upperArmTwist'): R[b+S][0]=Ru
        for b in ('lowerArm','lowerArmTwist','hand'): R[b+S][0]=Rl
        for q in ('thumb','index','middle','ring','pinky'):
            for k in (1,2,3): R[f'{q}{k}{S}'][0]=Rl
    return R,RT.fk(R,J['hips'][None])
if __name__=='__main__':
    D=pickle.load(open('fig3.pkl','rb')); J=joints(D); W=weights(D,J); use(J); D.update(J=J,W62=W); pickle.dump(D,open('fig4.pkl','wb')); X=D['X']; sys.exit() if len(sys.argv)<2 else 0; m=dressed(X,D['Q'],D['L'],D['wa'])[0]
    M,Q2=cc(len(X),D['Q']); W2=np.asarray(M@W); out=[]
    for dn,bd in ((78,10),(60,20),(20,30),(-50,20)):
        R,P=hang(J,dn,bd); V=posing.skin(m['V'],W2,R,P,0); out.append([dict(V=V,F=m['F'],N=normals(V,m['F']),c=m['c'])])
    sheet([look(k,a,0,center=(0,112,0),span=70,size=(620,620)) for k in out[:1] for a in (0,40,90,180)]+[look(k,0,0,center=(0,118,0),span=80,size=(620,620)) for k in out[1:]]+[look(out[3],180,0,center=(0,118,0),span=80,size=(620,620))],4,O+'h1.png')
