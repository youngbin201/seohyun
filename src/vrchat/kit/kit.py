"""Everything in one zip for a coding agent on the owner's computer.   python kit.py <picture folder> <zip folder with the three zips> <reference folder> <out.zip>"""
import os,re,sys,json,zipfile
H=os.path.dirname(os.path.abspath(__file__)); V=os.path.dirname(H); PIC,ZIP,REF,OUT=[os.path.abspath(a) for a in sys.argv[1:5]]; N='HanSeohyun_Kit/'
rd=lambda p:open(p,'rb').read(); bom=lambda p:b'\xef\xbb\xbf'+rd(p).decode('utf-8-sig').replace('\r\n','\n').replace('\n','\r\n').encode()
t=open(V+'/booth/text/product.txt',encoding='utf-8').read(); g=lambda k:re.search(r'\['+k+r'\]\n(.*?)\n\n',t,re.S)[1].split('\n')
P=dict(title=g('상품명')[0],category=g('카테고리')[0],tags=g('태그'),price_jpy=int(g('가격')[0]),age='all ages (全年齢)',type='download',description=t.split('='*56+'\n',1)[1].rstrip('\n'),pictures=sorted(os.listdir(PIC)),files=['HanSeohyun_VRChat.zip','HanSeohyun_Model.zip','HanSeohyun_Terms.zip'])
F=[('먼저_읽기.txt',bom(H+'/start.txt')),('AGENTS.md',rd(H+'/AGENTS.md')),('CLAUDE.md',rd(H+'/CLAUDE.md')),('run.ps1',rd(H+'/run.ps1').replace(b'\n',b'\r\n')),('HanSeohyun_Setup.unitypackage',rd(V+'/out/HanSeohyun_Setup.unitypackage')),('unity/HanSeohyunCheck.cs',rd(V+'/unity/Editor/HanSeohyunCheck.cs')),
 ('booth/product.json',json.dumps(P,ensure_ascii=False,indent=1).encode()),('booth/product.txt',bom(V+'/booth/text/product.txt'))]
F+=[('booth/pictures/'+f,rd(f'{PIC}/{f}')) for f in P['pictures']]+[('reference/'+f,rd(f'{REF}/{f}')) for f in sorted(os.listdir(REF))]+[('upload/'+f,rd(f'{ZIP}/{f}')) for f in P['files'][1:]]
z=zipfile.ZipFile(f'{ZIP}/HanSeohyun_VRChat.zip'); F+=[('vrchat_zip/'+i.filename,z.read(i)) for i in z.infolist() if '/UnityPackage/' not in i.filename]
with zipfile.ZipFile(OUT,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as o:
    for n,b in F: o.writestr(zipfile.ZipInfo(N+n,(2026,12,30,0,0,0)),b,zipfile.ZIP_STORED if n.endswith(('.zip','.unitypackage','.png','.jpg')) else zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(OUT) as o: assert o.testzip() is None; print(os.path.basename(OUT),len(o.namelist()),'files',round(os.path.getsize(OUT)/1e6,1),'MB')
