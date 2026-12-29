"""paints the skin, cloth and underwear pictures once more for the export: full size, lossless, metal channel clean. Run from model: python ../export/tex.py skin|inner|hoodie"""
import sys,os,re,cv2,numpy as np
sys.path.insert(0,'.'); sys.path.insert(0,'../lib'); OUT='../export/tex/'; what=sys.argv[1]; sys.argv=[sys.argv[0]]
import texlib
def save(p,a,q=90,full=False):
    a=np.asarray(a); a8=np.clip(np.round(a*255 if a.dtype.kind=='f' else a),0,255).astype(np.uint8); f=OUT+os.path.basename(p).rsplit('.',1)[0]+'.png'; cv2.imwrite(f,a8[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,6]); print(f,a8.shape,os.path.getsize(f)//1024,'KB',flush=True)
texlib.save=save; src=open({'skin':'tex_skin.py','inner':'tex_inner.py','hoodie':'tex_hoodie.py'}[what]).read(); n=0
def sub(a,b,s,k=1):
    assert s.count(a)>=1,a; return s.replace(a,b)
if what=='skin': src=sub("(('face',1024),('body',2048))","(('face',2048),('body',2048))",src); src=sub("half_=lambda a,s:cv2.resize(a,(s,s),interpolation=cv2.INTER_AREA)","half_=lambda a,s:a",src); src=re.sub(r"print\(nm,\[os\.path\.getsize.*?'KB'\)","pass",src)
if what=='inner': src=sub("paint();","paint(2048);",src); src=sub("cv2.resize(o,(512,512),interpolation=cv2.INTER_AREA)","o",src); src=re.sub(r"; print\(\{f:os\.path\.getsize.*","",src)
if what=='hoodie': src=sub("half=lambda a:cv2.resize(a,(1024,1024),interpolation=cv2.INTER_AREA)","half=lambda a:a",src); src=re.sub(r"\n    for f in \('albedo','normal','orm'\): print.*","",src)
src=re.sub(r"\n    cv2\.imwrite\(S\+'t[si0h]+\.png'.*","",src)
exec(compile(src,what,'exec'),{'__name__':'__main__','__file__':what})
