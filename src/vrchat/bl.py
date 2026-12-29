"""VRChat, step 2: writes one FBX (centimetres, Y up, facing +Z: nothing is turned or scaled in Unity) or one .blend from a list of parts and bones.
python bl.py <data.pkl> <out.fbx|out.blend>      run from ../model with the bpy python"""
import bpy,sys,os,pickle,math,numpy as np,bmesh
from mathutils import Vector
data,out=sys.argv[1:3]; fbx=out.endswith('.fbx'); D=pickle.load(open(data,'rb')); BN=D['bones']; at={b['name']:i for i,b in enumerate(BN)}
if fbx: C=np.eye(3); SC=100.
else: C=np.array([[1,0,0],[0,0,-1],[0,1,0]],float); SC=1.
P=lambda v:(np.asarray(v)@C.T)*SC
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.name='HanSeohyun'; sc.unit_settings.system='METRIC'; sc.unit_settings.scale_length=.01 if fbx else 1.
ad=bpy.data.armatures.new('Armature'); arm=bpy.data.objects.new('Armature',ad); sc.collection.objects.link(arm); bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='EDIT'); kids={}
for b in BN: kids.setdefault(b['parent'],[]).append(b)
for b in BN:
    O=C@b['O']; k=[c for c in kids.get(b['name'],[]) if not c['name'].endswith(('Helper_L','Helper_R'))]; L=max([float((c['pos']-b['pos'])@b['O'][:,1]) for c in k] or [0]); L=L if L>.008 else .03 if not b.get('chain') else .012; e=ad.edit_bones.new(b['name']); h=P(b['pos']); e.head=h; e.tail=h+O[:,1]*L*SC; e.align_roll(Vector(O[:,2])); e.use_connect=False
    if b['parent']: e.parent=ad.edit_bones[b['parent']]
bpy.ops.object.mode_set(mode='OBJECT'); err=max(np.abs(np.array(ad.bones[b['name']].matrix_local.to_3x3())-C@b['O']).max() for b in BN); assert err<1e-3,err; ad.display_type='STICK'; img={}
def pic(n,data=False):
    if n not in img: i=bpy.data.images.load(os.path.abspath(D['tex']+n+'.png')); i.name=n; i.colorspace_settings.name='Non-Color' if data else 'sRGB'; img[n]=i
    return img[n]
def material(n):
    m=bpy.data.materials.new(n); m.use_nodes=True; t=m.node_tree; bs=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED'); bs.inputs['Roughness'].default_value=.9; bs.inputs['Metallic'].default_value=0; k=D['mats'].get(n)
    if k:
        q=t.nodes.new('ShaderNodeTexImage'); q.image=pic(k+'_albedo'); q.location=(-900,300); t.links.new(q.outputs['Color'],bs.inputs['Base Color'])
        if n=='Face_Lines': t.links.new(q.outputs['Alpha'],bs.inputs['Alpha']); m.surface_render_method='BLENDED'
        if os.path.exists(D['tex']+k+'_normal.png'): q=t.nodes.new('ShaderNodeTexImage'); q.image=pic(k+'_normal',True); q.location=(-900,-300); nm=t.nodes.new('ShaderNodeNormalMap'); nm.location=(-560,-300); t.links.new(q.outputs['Color'],nm.inputs['Color']); t.links.new(nm.outputs['Normal'],bs.inputs['Normal'])
    m.use_backface_culling=n.startswith('Skin'); return m
mats={}
def build(obj,ps):
    names=list(ps[0]['morph']); ml=list(dict.fromkeys(p['mat'] for p in ps)); o=np.cumsum([0]+[len(p['V']) for p in ps]); cat=lambda k:np.concatenate([p[k] for p in ps]); V,N,J,W,UV=cat('V'),cat('N'),cat('J'),cat('W'),cat('uv'); T=np.concatenate([p['T']+a for p,a in zip(ps,o)]); mi=np.concatenate([np.full(len(p['T']),ml.index(p['mat'])) for p in ps]); M={k:np.concatenate([p['morph'][k] for p in ps]) for k in names}; col=np.concatenate([p['col'] if p.get('col') is not None else np.ones(len(p['V'])) for p in ps])
    d=sum((v*(1.+.37*i) for i,v in enumerate(M.values())),np.zeros_like(V)); w=np.stack([(J*W).sum(1),(J**1.5*W).sum(1),(W**2).sum(1)],1); key=np.concatenate([np.round(V*2e4),np.round(N*60),np.round(d*1e4),np.round(w*20)],1).astype(np.int64); _,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); inv=inv.ravel(); order=np.argsort(first); rank=np.empty(len(first),int); rank[order]=np.arange(len(first)); inv=rank[inv]; first=first[order]; t=inv[T]; ok=(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,2]!=t[:,0]); s=np.sort(t,1); _,f=np.unique(s,axis=0,return_index=True); u=np.zeros(len(t),bool); u[f]=True; ok&=u; t,uvT,mi=t[ok],UV[T[ok]],mi[ok]
    me=bpy.data.meshes.new(obj); me.from_pydata(P(V[first]).tolist(),[],t.tolist()); me.polygons.foreach_set('material_index',mi.astype(np.int32)); me.polygons.foreach_set('use_smooth',np.ones(len(t),bool)); u=me.uv_layers.new(name='UVMap'); q=uvT.reshape(-1,2).copy(); q[:,1]=1-q[:,1]; u.data.foreach_set('uv',q.astype('f4').ravel())
    for n in ml:
        if n not in mats: mats[n]=material(n)
        me.materials.append(mats[n])
    if fbx and any(p.get('col') is not None for p in ps): a=me.color_attributes.new('Col','BYTE_COLOR','CORNER'); c=col[first][t].ravel(); a.data.foreach_set('color_srgb',np.stack([c,c,c,np.ones_like(c)],1).astype('f4').ravel())
    assert len(me.polygons)==len(t); me.update(); me.normals_split_custom_set_from_vertices((N[first]@C.T).tolist()); ob=bpy.data.objects.new(obj,me); sc.collection.objects.link(ob); md=ob.modifiers.new('Armature','ARMATURE'); md.object=arm; Jm,Wm=J[first],W[first]
    if not fbx: ob.parent=arm
    for b in np.unique(Jm[Wm>0]):
        g=ob.vertex_groups.new(name=BN[b]['name'])
        for c in range(Jm.shape[1]):
            for i in np.where((Jm[:,c]==b)&(Wm[:,c]>0))[0]: g.add([int(i)],float(Wm[i,c]),'ADD')
    if names:
        ob.shape_key_add(name='Basis',from_mix=False); base=P(V[first])
        for k in names: kb=ob.shape_key_add(name=k,from_mix=False); kb.data.foreach_set('co',(base+(M[k][first]@C.T)*SC).astype('f4').ravel()); kb.slider_min=0; kb.slider_max=1; kb.value=D.get('on',{}).get((obj,k),0.) if not fbx else 0.
    print(f'  {obj}: points {len(V)} -> {len(first)}, triangles {len(t)}, groups {len(ob.vertex_groups)}, shapes {len(names)}, materials {ml}',flush=True); return ob
ob={o:build(o,[p for p in D['parts'] if p['obj']==o]) for o in dict.fromkeys(p['obj'] for p in D['parts'])}
if fbx:
    import io_scene_fbx.fbx_utils as fu
    H=fu.RIGHT_HAND_AXES; H[('Z','Y')]=H[('Y','-Z')]      # the numbers already are Y up, facing +Z: the header has to say so
    bpy.ops.export_scene.fbx(filepath=os.path.abspath(out),object_types={'ARMATURE','MESH'},use_mesh_modifiers=False,mesh_smooth_type='OFF',use_tspace=False,add_leaf_bones=False,primary_bone_axis='Y',secondary_bone_axis='X',use_armature_deform_only=False,armature_nodetype='NULL',bake_anim=False,path_mode='STRIP',embed_textures=False,axis_forward='Y',axis_up='Z',global_scale=1.,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',colors_type='SRGB')
else:
    for i in img.values(): i.pack()
    w=bpy.data.worlds.new('World'); sc.world=w; w.use_nodes=True; g=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); g.inputs[0].default_value=(.95,.95,.97,1); g.inputs[1].default_value=.8; s=bpy.data.objects.new('Sun',bpy.data.lights.new('Sun','SUN')); s.data.energy=2.2; s.rotation_euler=(math.radians(50),0,math.radians(-28)); sc.collection.objects.link(s); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out),compress=True)
print(os.path.basename(out),round(os.path.getsize(out)/1e6,1),'MB')
