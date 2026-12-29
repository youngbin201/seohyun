"""BOOTH, last step: everything for the product page.   python pack.py <picture folder> <psd folder> <zip folder>
   ../../../booth/  what is kept in the repository;  <zip folder>/HanSeohyun_{VRChat,Model,Terms}.zip  the downloads"""
import os,sys,glob,shutil,zipfile
H=os.path.dirname(os.path.abspath(__file__)); R=os.path.abspath(H+'/../../..'); PIC,PSD,ZIP=[os.path.abspath(a) for a in sys.argv[1:4]]; E=R+'/export/'; O=H+'/../out/'; B=R+'/booth/'
txt=lambda p:b'\xef\xbb\xbf'+open(p,'rb').read().decode('utf-8-sig').replace('\r\n','\n').replace('\n','\r\n').encode()
def put(dst,data): os.makedirs(os.path.dirname(dst),exist_ok=True); open(dst,'wb').write(data) if isinstance(data,bytes) else shutil.copyfile(data,dst)
for l in('ja','en'): put(f'{E}TERMS_{l}.txt',txt(f'{H}/../../license/text/TERMS_{l}.txt')); put(f'{E}TERMS_summary_{l}.png',f'{O}TERMS_summary_{l}.png'); put(f'{E}README_{l}.txt',txt(f'{H}/text/MODEL_README_{l}.txt'))
terms=[p for p in sorted(os.listdir(E)) if p.startswith('TERMS')]; assert len(terms)==6
# booth/
for f in sorted(glob.glob(PIC+'/0*.jpg')): put(B+'사진/'+os.path.basename(f),f)
for i,l in enumerate(('','_ja','_en')): put(f'{B}사진/{6+i:02d}_terms{l or "_ko"}.png',f'{E}TERMS_summary{l}.png')
put(B+'상품글.txt',txt(H+'/text/product.txt')); put(B+'올리는_순서.txt',txt(H+'/text/upload_guide.txt')); put(B+'HanSeohyun_Setup.unitypackage',O+'HanSeohyun_Setup.unitypackage')
for l in('ko','ja','en'): put(f'{B}VRChat/README_{l}.txt',txt(f'{H}/text/README_{l}.txt'))
for x in('fbx','blend'): put(f'{B}VRChat/FittingBody/HanSeohyun_FittingBody.{x}',f'{O}HanSeohyun_FittingBody.{x}')
# zips
os.makedirs(ZIP,exist_ok=True)
def pack(name,files):
    p=f'{ZIP}/{name}.zip'
    with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for n,s in files: z.writestr(f'{name}/{n}',s) if isinstance(s,bytes) else z.write(s,f'{name}/{n}')
    with zipfile.ZipFile(p) as z: assert z.testzip() is None; print(name,len(z.namelist()),'files',round(os.path.getsize(p)/1e6,1),'MB')
T=[(t,E+t) for t in terms]+[('LICENSES.txt',E+'LICENSES.txt')]; tree=lambda d,pre='':[(pre+os.path.relpath(f,d).replace(os.sep,'/'),f) for f in sorted(glob.glob(d+'/**',recursive=True)) if os.path.isfile(f)]
note='Unity 메뉴 HanSeohyun > 2. 배포용 패키지 내보내기 로 만든\r\nHanSeohyun_v1.0.unitypackage 를 이 폴더에 넣고, 이 메모는 지울 것.\r\n(자세한 순서는 올리는_순서.txt)\r\n'
pack('HanSeohyun_VRChat',[('UnityPackage/여기에_unitypackage_넣기.txt',b'\xef\xbb\xbf'+note.encode())]+tree(B+'VRChat')+tree(PSD,'PSD/')+T)
pack('HanSeohyun_Model',tree(E)); pack('HanSeohyun_Terms',T[:6])
