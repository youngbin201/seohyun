"""small glTF 2.0 writer: quantised attributes (KHR_mesh_quantization), sparse morph targets"""
import json,struct,numpy as np
from helpers import cap
GL=dict(f4=5126,u4=5125,u2=5123,i2=5122,u1=5121,i1=5120); TY={1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4',16:'MAT4'}
unit=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
class Glb:
    def __init__(s,name='HanSeohyun'): s.b=bytearray(); s.views=[]; s.acc=[]; s.j=dict(asset=dict(version='2.0',generator='seohyun pipeline'),extensionsUsed=['KHR_mesh_quantization'],extensionsRequired=['KHR_mesh_quantization'],scene=0,scenes=[dict(name=name,nodes=[])],nodes=[],meshes=[],skins=[],materials=[],animations=[]); s.size={}
    def view(s,raw,target=None,stride=None):
        while len(s.b)%4: s.b.append(0)
        v=dict(buffer=0,byteOffset=len(s.b),byteLength=len(raw))
        if target: v['target']=target
        if stride: v['byteStride']=stride
        s.b+=raw; s.views.append(v); return len(s.views)-1
    def add(s,a,t='f4',norm=False,target=None,minmax=False):
        a=np.asarray(a); a=a.reshape(len(a),-1); n=a.shape[1]; x=a.astype('<'+t if t[1]!='1' else t); stride=None; raw=x
        if x.itemsize*n%4 and target==34962: pad=(-(x.itemsize*n)%4)//x.itemsize; raw=np.hstack([x,np.zeros((len(x),pad),x.dtype)]); stride=raw.itemsize*raw.shape[1]
        k=dict(bufferView=s.view(raw.tobytes(),target,stride),componentType=GL[t],count=len(a),type=TY[n])
        if norm: k['normalized']=True
        if minmax: k['min']=[x.min(0).tolist()[i] for i in range(n)]; k['max']=[x.max(0).tolist()[i] for i in range(n)]
        s.acc.append(k); return len(s.acc)-1
    # ---- quantised kinds
    def i16(s,a,**k): return s.add(np.round(np.clip(a,-1,1)*32767),'i2',True,34962,**k)
    def i8(s,a): return s.add(np.round(np.clip(a,-1,1)*127),'i1',True,34962)
    def u8(s,a): return s.add(np.round(np.clip(a,0,1)*255),'u1',True,34962)
    def u16(s,a): assert a.min()>-1e-6 and a.max()<1+1e-6,(a.min(),a.max()); return s.add(np.round(np.clip(a,0,1)*65535),'u2',True,34962)
    def morph(s,d,tol=0):
        """displacements in units of the mesh scale, 16 bit, only the points that move"""
        q=np.round(np.clip(d,-1,1)*32767).astype('<i2'); q[abs(d).max(1)<=tol]=0; nz=np.where(abs(q).max(1)>0)[0]; k=dict(componentType=5122,normalized=True,count=len(q),type='VEC3',min=[int(v) for v in q.min(0)],max=[int(v) for v in q.max(0)])
        if len(nz): k['sparse']=dict(count=len(nz),indices=dict(bufferView=s.view(nz.astype('<u2').tobytes()),componentType=5123),values=dict(bufferView=s.view(q[nz].tobytes())))
        s.acc.append(k); return len(s.acc)-1
    def write(s,p):
        while len(s.b)%4: s.b.append(0)
        s.j.update(bufferViews=s.views,accessors=s.acc,buffers=[dict(byteLength=len(s.b))]); j={k:v for k,v in s.j.items() if v!=[]}; t=json.dumps(j,separators=(',',':')).encode(); t+=b' '*(-len(t)%4); s.size['json']=len(t); raw=struct.pack('<4sII',b'glTF',2,28+len(t)+len(s.b))+struct.pack('<I4s',len(t),b'JSON')+t+struct.pack('<I4s',len(s.b),b'BIN\0')+bytes(s.b); open(p,'wb').write(raw); return raw
def top(W,k=4):
    W=cap(W,k); i=np.argsort(-W,1,kind='stable')[:,:k]; w=np.take_along_axis(W,i,1); w=w/w.sum(1,keepdims=True); q=np.floor(w*255+.5).astype(int); q[:,0]+=255-q.sum(1); i=np.where(q>0,i,0); return i,q
def tangents(V,N,uv,T):
    e1,e2=V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]; d1,d2=uv[T[:,1]]-uv[T[:,0]],uv[T[:,2]]-uv[T[:,0]]; r=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; ok=abs(r)>1e-14; r=np.where(ok,r,1); s=(e1*d2[:,1:2]-e2*d1[:,1:2])/r[:,None]; t=(e2*d1[:,:1]-e1*d2[:,:1])/r[:,None]; A=np.linalg.norm(np.cross(e1,e2),axis=1,keepdims=True); s=unit(s)*A*ok[:,None]; t=unit(t)*A*ok[:,None]; S=np.zeros_like(V); B=np.zeros_like(V)
    for k in range(3): np.add.at(S,T[:,k],s); np.add.at(B,T[:,k],t)
    q=S-(S*N).sum(1,keepdims=True)*N; bad=np.linalg.norm(q,axis=1)<1e-9; q[bad]=np.cross(N[bad],[.3,.9,.1]); q=unit(q); w=np.where((np.cross(N,q)*B).sum(1)<0,-1.,1.); return np.c_[q,w]
