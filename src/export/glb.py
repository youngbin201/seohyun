"""export, step 4: standard glTF binary with everything in it: plain float data, pictures, shapes, 25 motions -> out/HanSeohyun.glb. Run from model"""
import sys,json,pickle,struct,os,numpy as np
sys.path[:0]=['.','../export']
TX='../../export/textures/'
unit=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
class W:
    def __init__(s): s.b=bytearray(); s.v=[]; s.a=[]; s.im=[]; s.cache={}; s.j=dict(asset=dict(version='2.0',generator='HanSeohyun export'),scene=0,scenes=[dict(name='HanSeohyun',nodes=[0])],nodes=[],meshes=[],skins=[],materials=[],textures=[],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],images=[],animations=[])
    def view(s,raw,target=None):
        while len(s.b)%4: s.b.append(0)
        v=dict(buffer=0,byteOffset=len(s.b),byteLength=len(raw))
        if target: v['target']=target
        s.b+=raw; s.v.append(v); return len(s.v)-1
    def add(s,x,t='<f4',target=None,mm=False,norm=False):
        x=np.asarray(x); x=x.reshape(len(x),-1).astype(t); key=(x.tobytes(),t,x.shape[1],target) if len(x)<400 else None
        if key in s.cache and key: return s.cache[key]
        n=x.shape[1]; k=dict(bufferView=s.view(x.tobytes(),target),componentType={'<f4':5126,'<u2':5123,'<u4':5125,'u1':5121}[t],count=len(x),type={1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4',16:'MAT4'}[n])
        if norm: k['normalized']=True
        if mm: k['min']=x.min(0).tolist(); k['max']=x.max(0).tolist()
        s.a.append(k); 
        if key: s.cache[key]=len(s.a)-1
        return len(s.a)-1
    def morph(s,d):
        """moves of the points, only those that move are stored"""
        d=np.asarray(d,'<f4'); d=np.where(abs(d)<1e-7,0,d).astype('<f4'); nz=np.where(abs(d).max(1)>1e-6)[0]; k=dict(componentType=5126,count=len(d),type='VEC3',min=d.min(0).tolist(),max=d.max(0).tolist())
        if len(nz)>len(d)*.7: return s.add(d,mm=True,target=34962)
        if not len(nz): nz=np.array([0])
        k['sparse']=dict(count=len(nz),indices=dict(bufferView=s.view(nz.astype('<u4').tobytes()),componentType=5125),values=dict(bufferView=s.view(d[nz].tobytes()))); s.a.append(k); return len(s.a)-1
    def tex(s,f,wrap=0):
        if f not in s.cache: s.j['images'].append(dict(name=f,mimeType='image/png',bufferView=s.view(open(TX+f+'.png','rb').read()))); s.j['textures'].append(dict(sampler=0,source=len(s.j['images'])-1,name=f)); s.cache[f]=len(s.j['textures'])-1
        return s.cache[f]
    def write(s,p):
        while len(s.b)%4: s.b.append(0)
        s.j.update(bufferViews=s.v,accessors=s.a,buffers=[dict(byteLength=len(s.b))]); j={k:v for k,v in s.j.items() if v!=[]}; t=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode(); t+=b' '*(-len(t)%4); open(p,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(t)+len(s.b))+struct.pack('<I4s',len(t),b'JSON')+t+struct.pack('<I4s',len(s.b),b'BIN\0')+bytes(s.b)); return os.path.getsize(p)
MAT=dict(Skin_Face=('face',False),Skin_Body=('body',False),Hoodie=('hoodie',True),Shorts=('inner',True),Underwear=('inner',True),Hair=('hair',True),Face_Parts=('faceparts',True),Face_Lines=('faceparts',True))
def materials(g):
    ix={}
    for n,(t,two) in MAT.items():
        m=dict(name=n,doubleSided=two,pbrMetallicRoughness=dict(baseColorTexture=dict(index=g.tex(t+'_albedo')),metallicFactor=1. if t!='faceparts' else 0.,roughnessFactor=1. if t!='faceparts' else (.35 if n=='Face_Parts' else .9)))
        if t!='faceparts': o=g.tex(t+'_orm'); m['pbrMetallicRoughness']['metallicRoughnessTexture']=dict(index=o); m['occlusionTexture']=dict(index=o,strength=1.); m['normalTexture']=dict(index=g.tex(t+'_normal'),scale=1.)
        if n=='Face_Lines': m['alphaMode']='BLEND'
        ix[n]=len(g.j['materials']); g.j['materials'].append(m)
    return ix
def nodes(g,bones,posed=None):
    """bone nodes with their own axes; returns name -> node"""
    from scipy.spatial.transform import Rotation as Ro
    at={b['name']:b for b in bones}; N=g.j['nodes']; id={}
    for b in bones:
        p=at.get(b['parent']); O=p['O'] if p else np.eye(3); t=O.T@(b['pos']-(p['pos'] if p else 0)); q=Ro.from_matrix(O.T@b['O']).as_quat(); n=dict(name=b['name'],translation=[round(float(v),7) for v in t])
        if abs(q[3])<1-1e-12: n['rotation']=[float(v) for v in q/np.linalg.norm(q)]
        id[b['name']]=len(N); N.append(n)
    for b in bones:
        if b['parent']: N[id[b['parent']]].setdefault('children',[]).append(id[b['name']])
    return id
def skin(g,bones,id,name='Skeleton'):
    ib=np.tile(np.eye(4),(len(bones),1,1))
    for k,b in enumerate(bones): ib[k,:3,:3]=b['O'].T; ib[k,:3,3]=-b['O'].T@b['pos']
    g.j['skins'].append(dict(name=name,joints=[id[b['name']] for b in bones],skeleton=id[bones[0]['name']],inverseBindMatrices=g.add(np.swapaxes(ib,1,2).reshape(-1,16)))); return len(g.j['skins'])-1
def mesh(g,obj,ps,mi,k8=True,tang=True):
    pr=[]; names=list(ps[0]['morph'])
    for p in ps:
        n_=np.asarray(p['N'],'f4'); n_=np.where(np.linalg.norm(n_,axis=1,keepdims=True)<.5,np.array([[0,0,1.]]),n_); A=dict(POSITION=g.add(p['V'],mm=True,target=34962),NORMAL=g.add(unit(n_),target=34962),**({} if not tang or p['mat'].startswith(('Face_P','Face_L')) else dict(TANGENT=g.add(p['tan'],target=34962))),TEXCOORD_0=g.add(p['uv'],target=34962),JOINTS_0=g.add(p['J'][:,:4],'<u2',34962),WEIGHTS_0=g.add(p['W'][:,:4],target=34962))
        if k8 and p['W'][:,4:].max()>0: A['JOINTS_1']=g.add(p['J'][:,4:],'<u2',34962); A['WEIGHTS_1']=g.add(p['W'][:,4:],target=34962)
        if p.get('col') is not None: A['COLOR_0']=g.add(np.stack([p['col']]*3+[np.ones(len(p['V']))],1),target=34962)
        q=dict(attributes=A,indices=g.add(p['T'].reshape(-1),'<u2' if len(p['V'])<65535 else '<u4',34963),material=mi[p['mat']],mode=4)
        if names: q['targets']=[dict(POSITION=g.morph(p['morph'][k])) for k in names]
        pr.append(q)
    m=dict(name=obj,primitives=pr)
    if names: m['extras']=dict(targetNames=names); m['weights']=[0.]*len(names)
    g.j['meshes'].append(m); return len(g.j['meshes'])-1
OBJ=['Face','Hair','Body','Body_UnderHoodie','Body_UnderShorts','Hoodie','Shorts','Bra','Panty']
def thin(t,v,tol,quat):
    """a track that does not change keeps two keys"""
    d=2*np.arccos(np.clip(abs((v*v[:1]).sum(1)),0,1)).max() if quat else abs(v-v[:1]).max()
    return (t[[0,-1]],v[[0,-1]]) if d<tol else (t,v)
def animate(g,a,id,node):
    ch=[]; sa=[]
    def track(t,v,n,path): sa.append(dict(input=g.add(t,mm=True),output=g.add(v),interpolation='LINEAR')); ch.append(dict(sampler=len(sa)-1,target=dict(node=n,path=path)))
    for b,q in a['rot'].items(): t,v=thin(a['t'],q/np.linalg.norm(q,axis=1,keepdims=True),4e-4,True); track(t,v,id[b],'rotation')
    for k,p,tol in(('loc','translation',2e-5),('scale','scale',1e-4)):
        for b,x in a[k].items(): t,v=thin(a['t'],x,tol,False); track(t,v,id[b],p)
    t,v=thin(a['t'],a['hem'],1e-3,False); track(t,v.reshape(-1,1),node['Hoodie'],'weights'); g.j['animations'].append(dict(name=a['id'],channels=ch,samplers=sa))
if __name__=='__main__':
    M=pickle.load(open('../export/build/model.pkl','rb')); g=W(); root=dict(name='HanSeohyun',children=[]); g.j['nodes'].append(root); mi=materials(g); id=nodes(g,M['bones']); root['children'].append(id['root']); sk=skin(g,M['bones'],id); node={}
    for o in OBJ: node[o]=len(g.j['nodes']); g.j['nodes'].append(dict(name=o,mesh=mesh(g,o,[p for p in M['parts'] if p['obj']==o],mi),skin=sk)); root['children'].append(node[o])
    for a in M['anims']: animate(g,a,id,node)
    os.makedirs('../../export',exist_ok=True); s=g.write('../../export/HanSeohyun.glb'); print('GLB',round(s/1e6,1),'MB; pictures',len(g.j['images']),'clips',len(g.j['animations']),'accessors',len(g.a))
