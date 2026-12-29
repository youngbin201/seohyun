"""CC0 VRoid sample avatar (HairSample_Female, licence CC0 in the file) -> welded base meshes in cm, facing +z, T-pose."""
import json,struct,numpy as np,pickle,sys
P='../out/dl/vrm/HairSample_Female.vrm'
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}; NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
class GLB:
    def __init__(s,p):
        b=open(p,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; s.j=json.loads(b[20:20+n]); s.b=b[28+n:]
    def acc(s,i):
        a=s.j['accessors'][i]; n=NC[a['type']]; dt=np.dtype(CT[a['componentType']]); o=np.zeros((a['count'],n),dt)
        if 'bufferView' in a:
            v=s.j['bufferViews'][a['bufferView']]; st=v.get('byteStride',0) or n*dt.itemsize; q=v.get('byteOffset',0)+a.get('byteOffset',0)
            o=np.lib.stride_tricks.as_strided(np.frombuffer(s.b,np.uint8,(a['count']-1)*st+n*dt.itemsize,q).copy(),(a['count'],n*dt.itemsize),(st,1)).copy().view(dt).reshape(-1,n)
        if 'sparse' in a:
            p=a['sparse']; bi=s.j['bufferViews'][p['indices']['bufferView']]; bv=s.j['bufferViews'][p['values']['bufferView']]; idx=np.frombuffer(s.b,CT[p['indices']['componentType']],p['count'],bi.get('byteOffset',0)+p['indices'].get('byteOffset',0)); o=o.copy(); o[idx]=np.frombuffer(s.b,dt,p['count']*n,bv.get('byteOffset',0)+p['values'].get('byteOffset',0)).reshape(-1,n)
        return o
M=np.array([-100.,100.,-100.])
def load():
    g=GLB(P); j=g.j; nodes=j['nodes']; par={c:i for i,n in enumerate(nodes) for c in n.get('children',[])}
    def world(i):
        p=np.zeros(3)
        while i is not None: p=p+np.array(nodes[i].get('translation',[0,0,0])); i=par.get(i)
        return p*M
    out=dict(joints={n['name']:world(i) for i,n in enumerate(nodes)},parent={nodes[c]['name']:nodes[i]['name'] for c,i in par.items()})
    meshes={}
    for ni,n in enumerate(nodes):
        if 'mesh' not in n: continue
        m=j['meshes'][n['mesh']]; sk=j['skins'][n['skin']]; names=[nodes[k]['name'] for k in sk['joints']]
        for p in m['primitives']:
            a=p['attributes']; mat=j['materials'][p['material']]['name']; F=g.acc(p['indices']).reshape(-1,3).astype(int)
            meshes.setdefault(m['name'],dict(V=g.acc(a['POSITION']).astype(float)*M,N=g.acc(a['NORMAL']).astype(float)*np.sign(M),uv=g.acc(a['TEXCOORD_0']).astype(float),J=g.acc(a['JOINTS_0']).astype(int),W=g.acc(a['WEIGHTS_0']).astype(float),names=names,prims=[],T=[g.acc(t['POSITION']).astype(float)*M for t in p.get('targets',[])],tn=(m.get('extras') or p.get('extras') or {}).get('targetNames',[])))['prims'].append((mat,F))
    out['meshes']=meshes; return out
if __name__=='__main__':
    d=load()
    for k,m in d['meshes'].items(): print(k,m['V'].shape,[(a,len(f)) for a,f in m['prims']][:12],len(m['T']))
    J=d['joints']; print({k:np.round(v,1).tolist() for k,v in J.items() if k.startswith('J_') and 'Sec_Hair' not in k and not any(q in k for q in ('Thumb','Index','Middle','Ring','Little'))})
