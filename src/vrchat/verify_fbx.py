"""check of an FBX with Blender's own reader: units, axes, root level, shapes, skin weights.   python verify_fbx.py <file.fbx>"""
import bpy,sys,numpy as np; bpy.ops.preferences.addon_enable(module='io_scene_fbx') if 'io_scene_fbx' not in bpy.context.preferences.addons else None
import io_scene_fbx.parse_fbx as pf
root,v=pf.parse(sys.argv[1]); get=lambda e,n:[x for x in e.elems if x and x.id==n]; G=get(get(root,b'GlobalSettings')[0],b'Properties70')[0]; g={x.props[0].decode():x.props[4:] for x in G.elems}; print('version',v,{k:g[k] for k in('UpAxis','FrontAxis','CoordAxis','UnitScaleFactor')})
O=get(root,b'Objects')[0]; name=lambda e:e.props[1].split(b'\0')[0].decode(); M={e.props[0]:e for e in O.elems if e.id==b'Model'}; C=[(c.props[1],c.props[2]) for c in get(root,b'Connections')[0].elems if c.props[0]==b'OO']; par={a:b for a,b in C if a in M}
print('root level',[f'{name(e)} ({e.props[2].decode()})' for i,e in M.items() if par.get(i)==0]); bad=[]
for i,e in M.items():
    p={x.props[0].decode():x.props[4:] for x in get(e,b'Properties70')[0].elems}
    if e.props[2] in(b'Mesh',b'Null'):
        for k,d in(('Lcl Rotation',0),('Lcl Translation',0),('Lcl Scaling',1)):
            if k in p and max(abs(float(q)-d) for q in p[k][:3])>1e-3: bad.append((name(e),k,p[k][:3]))
    if name(e) in('Hips','Head','Hand_L'): print(' ',name(e),'local',[round(float(q),2) for q in p['Lcl Translation'][:3]],'scale',p.get('Lcl Scaling'))
print('turned or scaled nodes',bad,'| shapes',sum(e.id==b'Geometry' and e.props[2]==b'Shape' for e in O.elems),'| skins',sum(e.id==b'Deformer' and e.props[2]==b'Skin' for e in O.elems),'| materials',[name(e) for e in O.elems if e.id==b'Material'])
for e in O.elems:
    if e.id==b'Geometry' and e.props[2]==b'Mesh': x=np.array(get(e,b'Vertices')[0].props[0]).reshape(-1,3); print('  mesh',name(e),len(x),'points, box',x.min(0).round(1),x.max(0).round(1),'colours',bool(get(e,b'LayerElementColor')))
