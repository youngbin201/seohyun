"""check: writes build/look.glb, the VRChat version with some of the motions; the helper bones are moved the way the VRChat constraints will move them. Run from ../model"""
import sys,pickle,numpy as np
sys.path[:0]=['.','../export']
from scipy.spatial.transform import Rotation as Ro
from glb import W as Glb,mesh
CL=sys.argv[1].split(',') if len(sys.argv)>1 else ['tpose','stand','phone','cheer','sit','salute','walk','hello','fist']
D=pickle.load(open('../export/build/tpose_vrc.pkl','rb')); C=pickle.load(open('../vrchat/build/vrc.pkl','rb')); A={a['id']:a for a in pickle.load(open('../export/build/model.pkl','rb'))['anims']}; qm=lambda q:Ro.from_quat(q).as_matrix()
B=C['bones']; at={b['name']:i for i,b in enumerate(B)}; NAME=C['name']; old={v:k for k,v in NAME.items() if v in at}; con={h:(s,w,a) for h,s,w,a in C['con']}
hum=list(D['hum']); par=D['parent']; order=[]
def walk(n): order.append(n); [walk(c) for c in D['names'] if par[c]==n]
walk('root')
def world(a,f):
    q={n:a['rot'][n][f] for n in hum}
    for S in 'LR':
        for k in('upperArm','thigh'): q[f'{k}_{S}']=(Ro.from_quat(a['rot'][f'{k}_{S}'][f])*Ro.from_quat(a['rot'][f'{k}Twist_{S}'][f])).as_quat()
    W={}
    for n in order: L=qm(q[n]) if n in q else D['rest'][n]; W[n]=(W[par[n]]@L) if par[n] else L
    return W
def local(a,f):
    W=world(a,f); G={}; o=[]
    for b in B:
        n=b['name']; p=b['parent']; Op=B[at[p]]['O'] if p else np.eye(3); rest=Op.T@b['O']
        if old.get(n) in hum: G[n]=W[old[n]]@D['R'][old[n]].T@b['O']; L=(G[p].T if p else np.eye(3))@G[n]
        else: L=rest; G[n]=G[p]@L
        o.append(L)
    for i,b in enumerate(B):      # constraints, solved the way VRChat's rotation constraint is documented
        n=b['name']
        if n not in con: continue
        s,w,ax=con[n]; p=b['parent']; rest=B[at[p]]['O'].T@b['O']; t=G[p].T@G[s]
        if ax=='y': e=Ro.from_matrix(t).as_euler('YXZ'); t=Ro.from_euler('YXZ',[e[0],0,0]).as_matrix()
        o[i]=rest@Ro.from_rotvec(Ro.from_matrix(rest.T@t).as_rotvec()*w).as_matrix()
    return o
def build(path,parts,clips=CL,TXN=None):
    g=Glb(); g.j['scenes'][0]['nodes']=[]; N=g.j['nodes']; id={}
    for b in B:
        p=b['parent']; O=B[at[p]]['O'] if p else np.eye(3); t=O.T@(b['pos']-(B[at[p]]['pos'] if p else 0)); id[b['name']]=len(N); N.append(dict(name=b['name'],translation=t.tolist(),rotation=Ro.from_matrix(O.T@b['O']).as_quat().tolist()))
    for b in B:
        if b['parent']: N[id[b['parent']]].setdefault('children',[]).append(id[b['name']])
    g.j['scenes'][0]['nodes'].append(id['Hips']); T=dict(Skin_Face='face',Skin_Body='body',Hoodie='hoodie',Shorts='inner',Underwear='inner',Hair='hair',Face_Parts='faceparts',Face_Lines='faceparts',**(TXN or {})); mi={}
    for m in dict.fromkeys(p['mat'] for p in parts):
        k=dict(name=m,doubleSided=not m.startswith('Skin'),pbrMetallicRoughness=dict(baseColorTexture=dict(index=g.tex(T[m]+'_albedo')),metallicFactor=0.))
        if m=='Face_Lines': k['alphaMode']='BLEND'
        mi[m]=len(g.j['materials']); g.j['materials'].append(k)
    ib=np.tile(np.eye(4),(len(B),1,1))
    for i,b in enumerate(B): ib[i,:3,:3]=b['O'].T; ib[i,:3,3]=-b['O'].T@b['pos']
    g.j['skins'].append(dict(joints=[id[b['name']] for b in B],skeleton=id['Hips'],inverseBindMatrices=g.add(np.swapaxes(ib,1,2).reshape(-1,16))))
    for o in dict.fromkeys(p['obj'] for p in parts): q=[p for p in parts if p['obj']==o]; N.append(dict(name=o,mesh=mesh(g,o,q,mi,False,False),skin=0)); g.j['scenes'][0]['nodes'].append(len(N)-1)
    for c in clips:
        a=A[c]; F=len(a['t']); fr=np.unique(np.linspace(0,F-1,min(F,24)).astype(int)); Q=np.array([[Ro.from_matrix(m).as_quat() for m in local(a,f)] for f in fr]); ch=[]; sa=[]; t=g.add(a['t'][fr],mm=True)
        for i,b in enumerate(B):
            q=Q[:,i]; q=q*np.sign(np.r_[1,np.cumprod(np.where((q[1:]*q[:-1]).sum(1)<0,-1,1))])[:,None]; sa.append(dict(input=t,output=g.add(q),interpolation='LINEAR')); ch.append(dict(sampler=len(sa)-1,target=dict(node=id[b['name']],path='rotation')))
        sa.append(dict(input=t,output=g.add(a['loc']['hips'][fr]),interpolation='LINEAR')); ch.append(dict(sampler=len(sa)-1,target=dict(node=id['Hips'],path='translation'))); g.j['animations'].append(dict(name=c,channels=ch,samplers=sa))
    return g.write(path)
if __name__=='__main__': print('look.glb',round(build('../vrchat/build/look.glb',C['parts'])/1e6,1),'MB')
