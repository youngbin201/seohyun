"""writes the whole character as one compact glTF binary (metres, Y up, facing +Z) and the side data the viewer needs"""
import pickle,json,os,sys,time,numpy as np
from glb2 import *; from body import BONES; from helpers import HALF,HPAR,HPOS,split,SLEEVE,SPAR,SPOS,sleeve_split
import earmove; from extras2 import load,st; from bustw import rebreast
R2=pickle.load(open('rig2.pkl','rb'))
HAND=('thumb','index','middle','ring','pinky')
def cordpath(q,n=7):
    """n bones along the middle of a draw cord"""
    c,s=np.asarray(q['c'],float),np.asarray(q['s'],float); t=np.linspace(0,s[-1],n+1); return np.stack([np.interp(t,s,c[:,k]) for k in range(3)],1)
def skeleton(M):
    J=[];par={};pos={}
    for b in BONES: J.append(b); pos[b]=np.asarray(R2['joints'][b],float); par[b]=R2['parent'][b]
    for b in HALF: J.append(b); pos[b]=pos[HPOS[b]]; par[b]=HPAR[b]
    for b in SLEEVE: J.append(b); pos[b]=pos[SPOS[b]]; par[b]=SPAR[b]
    def chain(name,P,root):
        pr=root
        for i in range(len(P)-1): n=f'{name}_{i+1}'; J.append(n); pos[n]=P[i]; par[n]=pr; pr=n
        n=f'{name}_end'; J.append(n); pos[n]=P[-1]; par[n]=pr
    for c in M['hair']['C']: chain(c['name'],np.asarray(c['P'],float),'head')
    cords={S:cordpath(M['hoodie']['cords'][sg]) for S,sg in (('L',1),('R',-1))}
    for S in 'LR': chain('string'+S,cords[S],'upperChest')
    return J,par,pos,cords
def hoodweights(M,cords):
    """cloth weights with sleeve bones, cords on their own chains; the first centimetre of a cord moves with the cloth it comes out of"""
    from scipy.spatial import cKDTree; m=M['hoodie']; W=sleeve_split(split(m['W'])); nb=W.shape[1]; W=np.hstack([W,np.zeros((len(W),14))]); sh=np.where(m['part']<2)[0]; t=cKDTree(m['V'][sh]); info=[]
    for i,(S,p) in enumerate((('L',7),('R',8))):
        P=cords[S]; L=np.linalg.norm(P[-1]-P[0]); d,j=t.query(P[:1],k=6); base=m['W'][sh[j[0]]].mean(0); base/=base.sum(); k=np.argsort(-base)[:4]; info.append((S,P,[(BONES[a],float(base[a])) for a in k if base[a]>.01])); v=np.where(m['part']==p)[0]; s=np.linspace(0,1,len(P)); from numpy.linalg import norm
        Q=np.stack([np.interp(np.linspace(0,7,141),np.arange(8),P[:,a]) for a in range(3)],1); u=np.linspace(0,7,141)[cKDTree(Q).query(m['V'][v])[1]]; f=np.clip(u-.5,0,6); a=np.floor(f).astype(int); r=f-a; w=np.zeros((len(v),W.shape[1])); w[np.arange(len(v)),nb+7*i+a]+=1-r; w[np.arange(len(v)),nb+7*i+np.minimum(a+1,6)]+=r; top_=np.clip(1-u/.8,0,1)[:,None]; bw=np.zeros(W.shape[1]); bw[:nb]=sleeve_split(split(base[None]))[0]; W[v]=w*(1-top_)+bw*top_
    return W,info
def reduce(a):
    """fewer keys where a straight line between two keys says the same: every track gets the coarsest step that stays within its tolerance"""
    n=len(a['t']); out=[]
    for b,q in a['rot'].items():
        tol=np.radians(1.1 if b.startswith(HAND) or b.startswith('toes') else .45 if b[:-1] in('hand','foot','lowerArm','lowerArmTwist','calfTwist') else .28); q=q/np.linalg.norm(q,axis=1,keepdims=True)
        ang=lambda x,y:2*np.arccos(np.clip(abs((x*y).sum(1)),0,1))
        if n<=2 or ang(q,np.repeat(q[:1],n,0)).max()<tol*.6: out.append((b,None,q[:1])); continue
        best=np.arange(n)
        for k in (12,8,6,5,4,3,2):
            m=max(int(np.ceil((n-1)/k)),1)+1; i=np.unique(np.round(np.linspace(0,n-1,m)).astype(int)); j=np.clip(np.searchsorted(i,np.arange(n),'right')-1,0,len(i)-2); f=((np.arange(n)-i[j])/(i[j+1]-i[j]))[:,None]; y=q[i[j]]*(1-f)+q[i[j+1]]*f; y/=np.linalg.norm(y,axis=1,keepdims=True)
            if ang(y,q).max()<tol: best=i; break
        out.append((b,best,q[best]))
    return out
MATS=dict(face='skin_face',body='skin_body',lines='face_lines',mouth='mouth',eyes='eyes',hair='hair',hoodie='hoodie',shorts='shorts',panty='panties',bra='bra')
def export(path,anims=None):
    M=load(); rebreast(M); X=pickle.load(open('extras2.pkl','rb')); G=Glb(); J,par,pos,cords=skeleton(M); N=G.j['nodes']; root=dict(name='HanSeohyun',children=[]); N.append(root); G.j['scenes'][0]['nodes']=[0]; id={}
    for n in J: id[n]=len(N); q=pos[par[n]] if par[n] else np.zeros(3); N.append(dict(name=n,translation=[round(float(v),5) for v in (pos[n]-q)*.01]))
    for n in J: (root if par[n] is None else N[id[par[n]]]).setdefault('children',[]).append(id[n])
    def skin(name,js,o,s):
        """the points are stored as 16 bit numbers in a box of the size s around o; the bind matrices undo that"""
        ib=np.tile(np.eye(4),(len(js),1,1)); 
        for k in range(3): ib[:,k,k]=s
        ib[:,3,:3]=o-np.array([pos[j] for j in js])*.01; G.j['skins'].append(dict(name=name,joints=[id[j] for j in js],skeleton=id['hips'],inverseBindMatrices=G.add(ib.reshape(-1,16)))); return len(G.j['skins'])-1
    hb=[f"{c['name']}_{i+1}" for c in M['hair']['C'] for i in range(len(c['P'])-1)]; sb=[f'string{S}_{i+1}' for S in 'LR' for i in range(7)]; HW,anchors=hoodweights(M,cords); sizes={}
    for k,m in M.items():
        a0=len(G.b); V=m['V']*.01; n=len(V); lo,hi=V.min(0),V.max(0); o=((lo+hi)/2).round(4); s=float(np.ceil((abs(V-o).max()+1e-5)*1e4)/1e4); headonly=k in('lines','mouth','eyes')
        if headonly: js=['head']; W=np.ones((n,1))
        elif k=='hair': js=['head']+hb; W=m['W']
        elif k=='hoodie': js=BONES+HALF+SLEEVE+sb; W=HW
        else: js=BONES+HALF; W=split(m['W'])
        used=np.where(W.max(0)>1e-3)[0]; js=[js[i] for i in used]; W=W[:,used]; ni=1 if headonly else 4 if k in('face','hair') else 8; i,w=top(W,max(ni,4)) if W.shape[1]>1 else (np.zeros((n,4),int),np.tile([255,0,0,0],(n,1))); uv=np.c_[m['uv'][:,0],1-m['uv'][:,1]]
        A=dict(POSITION=G.i16((V-o)/s,minmax=True),NORMAL=G.i16(m['N']) if k=='face' else G.i8(m['N']),JOINTS_0=G.add(i[:,:4],'u1',target=34962),WEIGHTS_0=G.add(w[:,:4],'u1',True,34962))
        if k not in('lines','mouth'): A['TEXCOORD_0']=G.u16(uv)
        if ni==8 and w[:,4:].any(): A['JOINTS_1']=G.add(i[:,4:],'u1',target=34962); A['WEIGHTS_1']=G.add(w[:,4:],'u1',True,34962)
        if k in('face','body','hoodie','shorts','panty','bra'): A['TANGENT']=G.i8(tangents(m['V'],m['N'],uv,m['T']))
        if k=='hair': A['TANGENT']=G.i8(np.c_[m['tan'],np.ones(n)]); A['_HAIR']=G.u8(m['h']); A['_PART']=G.add(np.c_[m['fam'],0*m['fam'],0*m['fam'],0*m['fam']],'u1',False,34962)
        if k in('lines','mouth'): A['COLOR_0']=G.u8(m['color'])
        if k=='shorts': q=np.arange(n)>=n-m['patch']; X[k]['ao'][q]=np.clip(X[k]['ao'][q],.60,.68)   # the saddle between the legs keeps the tone of the cloth around it
        if k in X: A['_AO']=G.u8(X[k]['ao'])
        if k=='face': A['_SOFT']=G.i16(X[k]['soft'])
        if k in('face','body'):
            c=X[k]['cover'].copy(); y=m['V'][:,1];
            if k=='body':   # inside the sleeve, more than a hand's breadth above the cuff, nothing of the arm can be seen
                aw=split(m['W'])[:,[q for q,b in enumerate(BONES+HALF) if b.startswith(('upperArm','lowerArm'))]].sum(1); up=np.array([-15.74,16.05,-2.25])/22.59; deep=(aw>.55)&(((np.abs(m['V']*[1,0,0])+m['V']*[0,1,1]-[40.26,90.6,.88])@up)>4.)&(c[:,0]>.3); c[deep,0]=1; c[deep,1]=9.
            fing=split(m['W'])[:,[q for q,b in enumerate(BONES+HALF) if b.startswith(HAND) or b.startswith('toes')]].sum(1) if k=='body' else np.zeros(n); x_,z_=abs(m['V'][:,0]),m['V'][:,2]
            line=np.stack([1-.5*np.clip(fing,0,1),np.ones(n),0*y,0*y],1)
            if k=='face': ow=st(1.0,1.22,np.hypot((x_-4.35)/2.75,(y-144.4)/2.05))*st(.02,.22,np.hypot(np.maximum(abs(x_)-1.5,0),y-138.8)); ear=st(7.6,8.4,x_)*st(1.8+earmove.D,.6+earmove.D,z_)*st(139.5,140.5,y)*st(149.5,148.5,y); line=np.stack([np.where(z_>1,ow,1.),X[k]['neck'],ear*.8,0*y],1)
            A['_LINE']=G.u8(line)
            hid=np.stack([(c[:,0]>.93)*(c[:,1]>4.5),(c[:,2]>.93)*(c[:,3]>3.) if k=='body' else 0*y,st(.80,.97,c[:,0])*st(.6,3.5,c[:,1]),st(.80,.97,c[:,2])*st(.4,2.,c[:,3]) if k=='body' else 0*y],1); 
            if k=='body': q=(x_<3.4)&(y>76.9)&(y<84); hid[q,1]=hid[q,3]=1   # between the legs of the shorts
            if k=='body':   # shoulder, armpit and upper arm sit inside the hoodie and never show; the belly stays, the hem may ride up over a lifted thigh
                q=((x_>10.2)&(x_<24)&(y>108)&(y<129.6))|((x_>8)&(y>97)&(y<119)); hid[q,0]=1; hid[y<97.5,0]=0
            A['_HIDE']=G.u8(hid)
        if k in('lines','eyes','mouth'): A['_PART']=G.add(np.c_[m['part'],0*m['part'],0*m['part'],0*m['part']],'u1',False,34962)
        if k=='hoodie': A['_PART']=G.add(np.c_[m['part'],0*m['part'],0*m['part'],0*m['part']],'u1',False,34962)
        if k in('shorts','panty','bra'): A['_PART']=G.add(np.c_[m['kind'],0*m['kind'],0*m['kind'],0*m['kind']],'u1',False,34962)
        pr=dict(attributes=A,indices=G.add(m['T'].reshape(-1),'u2',target=34963),material=len(G.j['materials'])); G.j['materials'].append(dict(name=MATS[k],doubleSided=k not in('face','body'),pbrMetallicRoughness=dict(baseColorFactor=[1,1,1,1],metallicFactor=0,roughnessFactor=.8))); me=dict(name=k,primitives=[pr],extras=dict(scale=s,offset=[float(v) for v in o])); a1=len(G.b)
        if m.get('morph'): pr['targets']=[dict(POSITION=G.morph(v*.01/s,2e-5/s)) for v in m['morph'].values()]; me['extras']['targetNames']=list(m['morph']); me['weights']=[0.]*len(m['morph'])
        G.j['meshes'].append(me); sizes[k]=(a1-a0,len(G.b)-a1); sk=skin(k,js,o,s); root['children'].append(len(N)); N.append(dict(name='mesh_'+k,mesh=len(G.j['meshes'])-1,skin=sk))
    a0=len(G.b); keys=raw=0
    for a in (anims or []):
        T={}; S=[];C=[]; t=np.asarray(a['t'],float); n=len(t)
        def tm(i):
            k=tuple(i); 
            if k not in T: T[k]=G.add(t[list(i)],minmax=True)
            return T[k]
        for b,i,q in reduce(a):
            if i is None: i=np.array([0,n-1]) ; q=np.repeat(q,2,0)
            keys+=len(i); raw+=n; S.append(dict(input=tm(i),output=G.add(np.round(q*32767),'i2',True))); C.append(dict(sampler=len(S)-1,target=dict(node=id[b],path='rotation')))
        i=np.arange(n); S.append(dict(input=tm(i),output=G.add(a['hips']*.01))); C.append(dict(sampler=len(S)-1,target=dict(node=id['hips'],path='translation'))); G.j['animations'].append(dict(name=a['id'],samplers=S,channels=C))
    sizes['anims']=(len(G.b)-a0,0); out=G.write(path); sizes['json']=(G.size['json'],0); dr=pickle.load(open('drape.pkl','rb')); flat=lambda P:[round(float(x)*.01,5) for x in np.asarray(P).ravel()]
    rad=lambda c:round((1.1 if c['fam']=='back' else .8 if c['fam'][:4]=='side' else .3)*.01,4)
    rig=dict(hairChains=[dict(name=c['name'],fam=c['fam'],n=len(c['P'])-1,rad=rad(c),**({k:flat(dr[k][c['name']]) for k in('bare','worn')} if c['name'] in dr['bare'] else {})) for c in M['hair']['C']],strings=[dict(side=S,n=7,anchor=[[b,round(w,4)] for b,w in a]) for S,_,a in anchors],bones=BONES+HALF,motions=[dict(id=a['id'],label=a['label'],group=a['group'],loop=a['loop'],**a['extra']) for a in anims or []])
    print('KB per part (points, shapes)',{k:(v[0]//1024,v[1]//1024) for k,v in sizes.items()}); print('keys kept',keys,'of',raw); return out,rig
if __name__=='__main__':
    import tools; from pack import pack; t=time.time(); an=pickle.load(open('../data/anims.pkl','rb')) if os.path.exists('../data/anims.pkl') else None; os.makedirs('../../viewer/js',exist_ok=True); raw,r=export('../out/seohyun_v2.glb',an); k=pack(raw,'../../viewer/assets/seohyun.json','model/gltf-binary'); json.dump(r,open('../../viewer/assets/rig.json','w'),separators=(',',':')); open('../../viewer/js/size.js','w').write(f'// bytes of the character file, for the loading bar\nexport const BYTES = {k};\n'); print('glb MB',round(len(raw)/1e6,2),'as text MB',round(k/1e6,2),round(time.time()-t,1),'s')
