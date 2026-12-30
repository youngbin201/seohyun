"""VRChat, step 6: out/HanSeohyun_Setup.unitypackage (model, textures, icons, the setup script). Run from ../model"""
import os,io,sys,glob,tarfile,hashlib
R='Assets/HanSeohyun'; V='../vrchat/'; E='../../export/'; items={}
def put(dst,src): items[f'{R}/{dst}']=open(src,'rb').read() if isinstance(src,str) else src
put('Model/HanSeohyun.fbx',V+'out/HanSeohyun.fbx')
for n in('face','body','hair','hoodie','inner','faceparts'):
    for k in('albedo','normal'):
        if os.path.exists(f'{E}textures/{n}_{k}.png'): put(f'Textures/{n}_{k}.png',f'{E}textures/{n}_{k}.png')
for f in sorted(glob.glob(V+'unity/Icons/*.png')): put('Menu/Icons/'+os.path.basename(f),f)
for f in('HanSeohyunSetup.cs','HanSeohyunCheck.cs','setup.json'): put('Editor/'+f,V+'unity/Editor/'+f)
for f in('LICENSES.txt','TERMS.txt','TERMS_ja.txt','TERMS_en.txt'): put(f,E+f)
guid=lambda p:hashlib.md5(('HanSeohyun:'+p).encode()).hexdigest(); dirs=sorted({'/'.join(p.split('/')[:i]) for p in items for i in range(2,len(p.split('/')))})
out=V+'out/HanSeohyun_Setup.unitypackage'
with tarfile.open(out,'w:gz',compresslevel=6,format=tarfile.GNU_FORMAT) as t:
    def add(n,b): i=tarfile.TarInfo(n); i.size=len(b); i.mode=0o644; i.mtime=1767225600; t.addfile(i,io.BytesIO(b))
    for d in dirs: g=guid(d); add(g+'/asset.meta',f'fileFormatVersion: 2\nguid: {g}\nfolderAsset: yes\nDefaultImporter:\n  externalObjects: {{}}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n'.encode()); add(g+'/pathname',d.encode())
    for p,b in items.items(): g=guid(p); add(g+'/asset',b); add(g+'/asset.meta',f'fileFormatVersion: 2\nguid: {g}\n'.encode()); add(g+'/pathname',p.encode())
print(os.path.basename(out),len(items),'files',round(os.path.getsize(out)/1e6,1),'MB')
