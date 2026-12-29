# builds the character as clean Blender data (merged seams, quads, named bones, one action per motion) and writes the FBX and the .blend
#   python bl_build.py fbx | blend
import bpy,sys,os,math,pickle,time,numpy as np,bmesh
from mathutils import Matrix,Vector,Quaternion
what=sys.argv[1]; EX='../../export/'; M=pickle.load(open('../export/build/model.pkl','rb')); T0=time.time()
# FBX: centimetres with Y up, so that nothing has to be turned or scaled on the way into an engine; .blend: metres with Z up, facing -Y
if what=='fbx': C=np.eye(3); SC=100.
else: C=np.array([[1,0,0],[0,0,-1],[0,1,0]],float); SC=1.
P=lambda v:(np.asarray(v)@C.T)*SC
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.name='HanSeohyun'; sc.render.fps=30; sc.unit_settings.system='METRIC'; sc.unit_settings.scale_length=.01 if what=='fbx' else 1.
# ---- skeleton
ad=bpy.data.armatures.new('Armature'); arm=bpy.data.objects.new('Armature',ad); sc.collection.objects.link(arm); bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='EDIT'); B={b['name']:b for b in M['bones']}
for b in M['bones']:
    e=ad.edit_bones.new(b['name']); O=C@b['O']; L=float(np.linalg.norm(b['tail']-b['pos']))*SC; h=P(b['pos']); e.head=h; e.tail=h+O[:,1]*max(L,.006*SC); e.align_roll(Vector(O[:,2])); e.use_connect=False; e.use_deform=not b['end']
    if b['parent']: e.parent=ad.edit_bones[b['parent']]
bpy.ops.object.mode_set(mode='OBJECT'); err=max(np.abs(np.array(ad.bones[b['name']].matrix_local.to_3x3())-C@b['O']).max() for b in M['bones']); print('bones',len(ad.bones),'axes off by',round(float(err),6)); ad.display_type='STICK'; ad.relation_line_position='HEAD'
cols={}
for b in M['bones']:
    n=b['old']; k='머리카락·끈 (물리)' if n.startswith(('hair','string')) else '보조 뼈' if b['helper'] else '손가락' if n[:-2] in('thumb','index','middle','ring','pinky') else '몸'
    if k not in cols: cols[k]=ad.collections.new(k)
    cols[k].assign(ad.bones[b['name']])
for p in arm.pose.bones: p.rotation_mode='QUATERNION'
# ---- pictures and materials
TX=dict(Skin_Face='face',Skin_Body='body',Hoodie='hoodie',Shorts='inner',Underwear='inner',Hair='hair',Face_Parts='faceparts',Face_Lines='faceparts'); img={}
def pic(n,data=False):
    if n not in img: i=bpy.data.images.load(EX+'textures/'+n+'.png'); i.name=n; i.colorspace_settings.name='Non-Color' if data else 'sRGB'; img[n]=i
    return img[n]
def material(n):
    m=bpy.data.materials.new(n); m.use_nodes=True; t=m.node_tree; bs=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED'); k=TX[n]
    def tex(f,d,y): q=t.nodes.new('ShaderNodeTexImage'); q.image=pic(f,d); q.location=(-900,y); return q
    a=tex(k+'_albedo',False,300); t.links.new(a.outputs['Color'],bs.inputs['Base Color']); bs.inputs['Roughness'].default_value=.35 if n=='Face_Parts' else .9; bs.inputs['Metallic'].default_value=0
    if n=='Face_Lines': t.links.new(a.outputs['Alpha'],bs.inputs['Alpha']); m.surface_render_method='BLENDED'
    if k!='faceparts':
        nt=tex(k+'_normal',True,-300); nm=t.nodes.new('ShaderNodeNormalMap'); nm.location=(-560,-300); t.links.new(nt.outputs['Color'],nm.inputs['Color']); t.links.new(nm.outputs['Normal'],bs.inputs['Normal'])
        if what=='blend': o=tex(k+'_orm',True,0); s=t.nodes.new('ShaderNodeSeparateColor'); s.location=(-560,0); t.links.new(o.outputs['Color'],s.inputs['Color']); t.links.new(s.outputs['Green'],bs.inputs['Roughness']); t.links.new(s.outputs['Blue'],bs.inputs['Metallic'])
        else: bs.inputs['Roughness'].default_value=dict(face=.7,body=.7,hoodie=.86,inner=.85,hair=.58)[k]
    m.use_backface_culling=n.startswith('Skin'); return m
mats={n:material(n) for n in TX}
# ---- meshes
def build(obj,ps):
    names=list(ps[0]['morph']); V=[];N=[];UV=[];T=[];mi=[];J=[];W=[];D={k:[] for k in names}; o=0; ml=[]
    for p in ps:
        if p['mat'] not in ml: ml.append(p['mat'])
        V.append(p['V']); N.append(p['N']); J.append(p['J']); W.append(p['W']); T.append(p['T']+o); UV.append(p['uv']); mi+= [ml.index(p['mat'])]*len(p['T']); o+=len(p['V'])
        for k in names: D[k].append(p['morph'][k])
    V,N,J,W,UV,T,mi=np.concatenate(V),np.concatenate(N),np.concatenate(J),np.concatenate(W),np.concatenate(UV),np.concatenate(T),np.array(mi); D={k:np.concatenate(v) for k,v in D.items()}
    # points that only differ in their place on the sheet become one
    d=sum((v*(1.+.37*i) for i,v in enumerate(D.values())),np.zeros_like(V)); w=np.zeros((len(V),3)); w[:,0]=(J*W).sum(1); w[:,1]=(J**1.5*W).sum(1); w[:,2]=(W**2).sum(1); key=np.concatenate([np.round(V*2e4),np.round(N*60),np.round(d*1e4),np.round(w*20)],1).astype(np.int64); _,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); inv=inv.ravel()
    order=np.argsort(first); rank=np.empty(len(first),int); rank[order]=np.arange(len(first)); inv=rank[inv]; first=first[order]; t=inv[T]; ok=(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,2]!=t[:,0]); t,uvT,mi=t[ok],UV[T[ok]],mi[ok]
    me=bpy.data.meshes.new(obj); me.from_pydata(P(V[first]).tolist(),[],t.tolist()); me.polygons.foreach_set('material_index',mi.astype(np.int32)); me.polygons.foreach_set('use_smooth',np.ones(len(t),bool)); u=me.uv_layers.new(name='UVMap'); q=uvT.reshape(-1,2).copy(); q[:,1]=1-q[:,1]; u.data.foreach_set('uv',q.astype('f4').ravel())
    for n in ml: me.materials.append(mats[n])
    assert len(me.polygons)==len(t); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.join_triangles(bm,faces=bm.faces[:],cmp_seam=False,cmp_sharp=False,cmp_uvs=True,cmp_vcols=False,cmp_materials=True,angle_face_threshold=math.radians(50),angle_shape_threshold=math.radians(60)); bm.to_mesh(me); bm.free(); me.update(); Nn=(N[first]@C.T); me.normals_split_custom_set_from_vertices(Nn.tolist())
    ob=bpy.data.objects.new(obj,me); sc.collection.objects.link(ob); ob.parent=arm; md=ob.modifiers.new('Armature','ARMATURE'); md.object=arm
    names_=[b['name'] for b in M['bones']]; Jm,Wm=J[first],W[first]
    for b in np.unique(Jm[Wm>0]):
        g=ob.vertex_groups.new(name=names_[b])
        for c in range(Jm.shape[1]):
            for i in np.where((Jm[:,c]==b)&(Wm[:,c]>0))[0]: g.add([int(i)],float(Wm[i,c]),'ADD')
    if names:
        ob.shape_key_add(name='Basis',from_mix=False); base=P(V[first])
        for k in names: kb=ob.shape_key_add(name=k,from_mix=False); kb.data.foreach_set('co',(base+(D[k][first]@C.T)*SC).astype('f4').ravel()); kb.slider_min=0; kb.slider_max=1; kb.value=0
        me.shape_keys.name=obj+'_Shapes'
    n4=sum(len(p.vertices)==4 for p in me.polygons); print(f'  {obj}: points {len(V)} -> {len(first)}, faces {len(me.polygons)} ({n4} quads), groups {len(ob.vertex_groups)}, shapes {len(names)}',flush=True); return ob
OBJ=['Face','Hair','Body','Body_UnderHoodie','Body_UnderShorts','Hoodie','Shorts','Bra','Panty']; ob={o:build(o,[p for p in M['parts'] if p['obj']==o]) for o in OBJ}
# ---- motions
Rq={}
for b in M['bones']: p=B.get(b['parent']); Op=p['O'] if p else np.eye(3); Rq[b['name']]=(Op.T@b['O'],Op.T@(b['pos']-(p['pos'] if p else 0)))
def q_mul(a,b):   # xyzw
    x1,y1,z1,w1=a[...,0],a[...,1],a[...,2],a[...,3]; x2,y2,z2,w2=b[...,0],b[...,1],b[...,2],b[...,3]; return np.stack([w1*x2+x1*w2+y1*z2-z1*y2,w1*y2-x1*z2+y1*w2+z1*x2,w1*z2+x1*y2-y1*x2+z1*w2,w1*w2-x1*x2-y1*y2-z1*z2],-1)
def rq(R): q=Matrix(R.tolist()).to_quaternion(); return np.array([q.x,q.y,q.z,q.w])
arm.animation_data_create(); root=arm.pose.bones['root']; root['hem_L']=0.; root['hem_R']=0.
for S in 'LR':
    kb=ob['Hoodie'].data.shape_keys.key_blocks['HemUp_'+S]; d=kb.driver_add('value').driver; d.type='SUM'; v=d.variables.new(); v.name='v'; v.type='SINGLE_PROP'; v.targets[0].id=arm; v.targets[0].data_path=f'pose.bones["root"]["hem_{S}"]'
for a in M['anims']:
    act=bpy.data.actions.new(a['id']); act.use_fake_user=True; sl=act.slots.new(id_type='OBJECT',name='Armature'); st=act.layers.new('Layer').strips.new(type='KEYFRAME'); cb=st.channelbag(sl,ensure=True); fr=np.round(a['t']*30); n=len(fr)
    def curve(path,i,v,grp=None):
        fc=cb.fcurves.new(path,index=i); v=np.asarray(v,'f8'); f=fr
        if np.ptp(v)<1e-6: f,v=fr[[0,-1]],v[[0,-1]]
        fc.keyframe_points.add(len(f)); fc.keyframe_points.foreach_set('co',np.stack([f,v],1).astype('f4').ravel()); fc.keyframe_points.foreach_set('interpolation',np.full(len(f),1,np.int32)); fc.update()
    for b,q in a['rot'].items():
        R,_=Rq[b]; r=rq(R.T); x=q_mul(np.tile(r,(n,1)),q); s=np.sign(np.r_[1. if x[0,3]>=0 else -1.,np.cumprod(np.where((x[1:]*x[:-1]).sum(1)<0,-1,1))*(1. if x[0,3]>=0 else -1.)]); x=x*s[:,None]
        for i,c in enumerate((3,0,1,2)): curve(f'pose.bones["{b}"].rotation_quaternion',i,x[:,c])
    for b,v in a['loc'].items():
        R,t=Rq[b]; d=(v-t)@R*SC
        for i in range(3): curve(f'pose.bones["{b}"].location',i,d[:,i])
    for b,v in a['scale'].items():
        for i in range(3): curve(f'pose.bones["{b}"].scale',i,v[:,i])
    for i,S in enumerate('LR'): curve(f'pose.bones["root"]["hem_{S}"]',0,np.clip(a['hem'][:,i],0,1))
    act.use_frame_range=True; act.frame_start,act.frame_end=float(fr[0]),float(fr[-1]); act.use_cyclic=bool(a['loop']); act.asset_mark() if False else None
print('actions',len(bpy.data.actions),round(time.time()-T0,1),'s',flush=True)
def use(id): a=bpy.data.actions[id]; arm.animation_data.action=a; arm.animation_data.action_slot=a.slots[0]; sc.frame_start,sc.frame_end=int(a.frame_start),int(a.frame_end); sc.frame_set(0)
use('idle')
if what=='blend':
    # two switches on the armature: taking a piece off hides it and lets skin, underwear and hair come back to their free shape
    for k,t in(('wear_hoodie','1 = hoodie on, 0 = hoodie off'),('wear_shorts','1 = shorts on, 0 = shorts off')): arm[k]=1.; arm.id_properties_ui(k).update(min=0.,max=1.,soft_min=0.,soft_max=1.,description=t)
    def drive(own,path,key,ex): d=own.driver_add(path).driver; d.type='SCRIPTED'; v=d.variables.new(); v.name='v'; v.type='SINGLE_PROP'; v.targets[0].id=arm; v.targets[0].data_path=f'["{key}"]'; d.expression=ex
    for o in ob.values():
        for kb in (o.data.shape_keys.key_blocks if o.data.shape_keys else []):
            if kb.name in('HoodieOff','ShortsOff'): drive(kb,'value','wear_hoodie' if kb.name=='HoodieOff' else 'wear_shorts','1-v')
    for n,k in(('Hoodie','wear_hoodie'),('Shorts','wear_shorts')): drive(ob[n],'hide_viewport',k,'v<0.5'); drive(ob[n],'hide_render',k,'v<0.5')
    w=bpy.data.worlds.new('World'); sc.world=w; w.use_nodes=True; g=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); g.inputs[0].default_value=(.95,.95,.97,1); g.inputs[1].default_value=.8
    s=bpy.data.objects.new('Sun',bpy.data.lights.new('Sun','SUN')); s.data.energy=2.2; s.data.angle=.2; s.rotation_euler=(math.radians(50),0,math.radians(-28)); sc.collection.objects.link(s)
    c=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera')); c.location=(0,-4.6,.95); c.rotation_euler=(math.radians(88.6),0,0); c.data.lens=70; sc.collection.objects.link(c); sc.camera=c; sc.render.resolution_x,sc.render.resolution_y=1080,1620; sc.view_settings.view_transform='Standard'; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=EX+'HanSeohyun.blend',compress=True); print('blend',round(os.path.getsize(EX+'HanSeohyun.blend')/1e6,1),'MB',round(time.time()-T0,1),'s')
else:
    for o in ob.values(): o.modifiers[0].show_viewport=False   # not needed for reading bones, makes the export quick
    import io_scene_fbx.fbx_utils as fu, io_scene_fbx.export_fbx_bin as ex
    H=fu.RIGHT_HAND_AXES; H[('Z','Y')]=H[('Y','-Z')]   # the numbers already are Y up, facing +Z: the header has to say so
    old=ex.get_blenderID_name; ex.get_blenderID_name=lambda b:old(b[-1]) if isinstance(b,(tuple,list)) and len(b)==2 and isinstance(b[-1],bpy.types.Action) else old(b)   # takes are called by the name of the motion alone
    do=ex.fbx_animations_do   # only the hem of the hoodie moves by shapes: the motions must not hold the face still
    def only_hem(sd,*k,**kw): return do(sd._replace(data_deformers_shape={me:(a_,b_,{q:v for q,v in s_.items() if q.name.startswith('HemUp')}) for me,(a_,b_,s_) in sd.data_deformers_shape.items() if any(q.name.startswith('HemUp') for q in s_)}),*k,**kw)
    ex.fbx_animations_do=only_hem
    bpy.ops.export_scene.fbx(filepath=EX+'HanSeohyun.fbx',object_types={'ARMATURE','MESH'},use_mesh_modifiers=False,mesh_smooth_type='FACE',use_tspace=True,add_leaf_bones=False,primary_bone_axis='Y',secondary_bone_axis='X',use_armature_deform_only=False,armature_nodetype='NULL',bake_anim=True,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=True,bake_anim_force_startend_keying=True,bake_anim_step=1.,bake_anim_simplify_factor=.5,path_mode='RELATIVE',embed_textures=False,axis_forward='Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',global_scale=1.)
    print('fbx',round(os.path.getsize(EX+'HanSeohyun.fbx')/1e6,1),'MB',round(time.time()-T0,1),'s')
