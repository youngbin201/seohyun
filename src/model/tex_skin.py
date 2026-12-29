"""paints the skin sheets (face, body): colour, normal, ORM. everything is a function of the place on the body, so seams cannot show"""
from skinmesh import *; from full import CO; import paint,ao,legpaint; from sculpt import st; from texlib import uvraster,pad,height_to_normal,save
from body import BONES
B0=np.array([253,222,204.]); RED=np.array([250,186,168.]); RED2=np.array([244,170,154.]); LINEC=np.array([222,150,134.]); NAIL=np.array([255,206,198.]); NAILW=np.array([255,236,230.])
u_=lambda v:np.asarray(v,float)/np.linalg.norm(v)
def nails(X,W,J):
    """tip, direction, back side, length and width of the nails (left hand and foot)"""
    n_=u_([.72,.68,.12]); o=[]; fd=u_([.62,-.78,.05])
    for f,hl,hw in (('thumb',.62,.46),('index',.56,.38),('middle',.58,.39),('ring',.55,.37),('pinky',.46,.30)):
        a,b=J[f+'2L'],J[f+'3L']; d=u_(b-a); k=np.where(W[:,BONES.index(f+'3L')]>.5)[0]; tip=X[k][np.argsort(-(X[k]@d))[:4]].mean(0); d=u_(tip-b); n=n_
        if f=='thumb': q=u_(fd-(fd@d)*d); n=.82*n_-.57*q
        n=u_(n-(n@d)*d); o.append(('hand',tip,d,n,hl,hw))
    k=np.where((X[:,0]>0)&(X[:,1]<3.2)&(X[:,2]>9.))[0]; P=X[k]; order=np.argsort(-P[:,2]); tips=[]
    for i in order:
        if all(abs(P[i,0]-t[0])>.75 for t in tips): 
            nb=(abs(P[:,0]-P[i,0])<.22); 
            if P[i,2]>=P[nb][:,2].max()-1e-6 and all(P[i,0]>t[0] for t in tips[1:]): tips.append(P[i])
        if len(tips)==5: break
    tips=sorted(tips,key=lambda t:t[0]); 
    for i,t in enumerate(tips): o.append(('foot',t,u_([.02+.05*i,-.10,1.]),u_([0,.96,.28]),(.62,.42,.40,.36,.30)[i],(.62,.38,.36,.33,.28)[i]))
    return o
def nailmask(P,N,L):
    m=np.zeros(len(P)); e=np.zeros(len(P)); lun=np.zeros(len(P))
    for kind,t,d,n,hl,hw in L:
        r=P-t; near=np.linalg.norm(r,axis=1)<2.6
        if not near.any(): continue
        c=u_(np.cross(d,n)); a=(r[near]@d+hl*(1.02 if kind=='hand' else 1.12))/hl; b=(r[near]@c)/hw; q=(np.abs(a)**2.8+np.abs(b)**2.6)**(1/2.7); f=(N[near]@n>.18); k=st(1.06,.97,q)*f; m[near]=np.maximum(m[near],k); e[near]=np.maximum(e[near],np.exp(-((q-1.03)/.07)**2)*f); lun[near]=np.maximum(lun[near],k*st(.62,.80,a))
    return m,e,lun
def seg(P,pts,w,taper=True):
    """soft line through 3-D or 2-D points: strength 0..1 and position along it"""
    pts=np.array(pts,float); k=pts.shape[1]; p=P[:,:k]; best=np.full(len(P),1e9); s=np.zeros(len(P)); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    for i in range(len(pts)-1): a,b=pts[i],pts[i+1]; t=np.clip((p-a)@(b-a)/((b-a)@(b-a)),0,1); d=np.linalg.norm(p-(a+(b-a)*t[:,None]),axis=1); c=d<best; best[c]=d[c]; s[c]=((L[i]+t*(L[i+1]-L[i]))/L[-1])[c]
    ww=w*(st(-.02,.25,s)*st(1.02,.7,s)*.8+.2 if taper else 1.); return np.exp(-(best/ww)**2),s
def blob(P,c,r): return np.exp(-((P-np.asarray(c,float))**2/np.asarray(r,float)**2).sum(1))
def bodypaint(P,N,J,L):
    a=np.abs(P[:,0]); Q=np.c_[a,P[:,1:]]; x,y,z=Q.T; n=N*np.c_[np.where(P[:,0]<0,-1,1),np.ones(len(P)),np.ones(len(P))]; C=np.tile(B0,(len(P),1)); mix=lambda C,c,w:C+(np.asarray(c,float)-C)*np.clip(w,0,1)[:,None]; h=np.zeros(len(P))
    knee=J['calfL']; el=J['lowerArmL']; h_=J['handL']
    C=legpaint.legs(Q,n,SH,C); leg_=st(76.,69.,y)
    C=mix(C,RED,.38*blob(Q,[knee[0],knee[1]-1.,-5],[3.4,3.,2.5]))
    C=mix(C,RED,.52*blob(Q,el+[1.2,.6,-3.2],[2.6,2.8,2.6])); C=mix(C,RED,.16*blob(Q,[13.8,124.0,0],[3.4,3.,4.]))
    C=mix(C,RED,.30*blob(Q,[7.,1.2,-6.5],[3.6,3.4,3.])); C=mix(C,RED,.30*blob(Q,[7.2,1.,13.],[5.,2.0,1.8])); C=mix(C,np.array([128,58,54.]),.85*legpaint.toe_lines(Q,n)); C=mix(C,RED,.20*blob(Q,[7.,9.,-3.],[4.5,2.4,4.5]))
    for f in ('thumb','index','middle','ring','pinky'):
        for k,am in (('1',.30),('2',.26),('3',.22)): 
            if f=='thumb' and k=='1': continue
            C=mix(C,RED,am*blob(Q,J[f+k+'L'],[.95]*3))
    for kind,t,d,nn,hl,hw in L: C=mix(C,RED,.44*blob(Q,t-d*.25,[1.05]*3))
    C=mix(C,RED,.10*blob(Q,[7.5,80,7.5],[6,7,5])) # inner front of the thighs, very light
    # collar bones, neck, knees
    q=COL.paint(P,N); C=mix(C,np.array([246,190,171.]),.42*q['hollow']); C=mix(C,np.array([247,197,180.]),.50*q['under']); C=mix(C,np.array([255,236,223.]),.60*q['crest']); C=mix(C,LINEC,.84*q['line']); C=mix(C,LINEC,.62*q['tendon']); h-=.02*q['line']+.012*q['tendon']     # one course with the sculpted bone (relief.py)
    # navel, spine, shoulder blades
    l=np.exp(-((x/.20)**2+((y-NAVEL)/.55)**2))*st(.5,.9,n[:,2]); C=mix(C,np.array([204,132,116.]),.62*l); h-=.06*l
    b=st(-.2,-.8,n[:,2]); l=np.exp(-(x/.55)**2)*st(96,101,y)*st(127,119,y); C=mix(C,np.array([242,190,172.]),.38*l*b); h-=.03*l*b
    # finger creases
    for fg in ('thumb','index','middle','ring','pinky'):
        for k in '23':
            if fg=='thumb' and k=='2': continue
            j,j0=J[fg+k+'L'],J[fg+str(int(k)-1)+'L']; d=u_(j-j0); r=Q-j; q=np.linalg.norm(r,axis=1)<1.1; s=r@d; l=np.exp(-(s/.05)**2)*q; C=mix(C,LINEC,.22*l); h-=.012*l
    m,e,lu=nailmask(Q,n,L); C=mix(C,NAIL,.92*m); C=mix(C,NAILW,.55*lu); C=mix(C,np.array([226,146,132.]),.55*e*(1-m*.6)); h+=.03*m-.02*e
    return C,h,m
NAVEL=99.0; COL=None
def colours(P,N,J,L):
    """body colour, running over into the face colour along the neck"""
    C,h,m=bodypaint(P,N,J,L); F=paint.skin(P); F=F+(paint.HATCH-F)*(.62*paint.hatch(P))[:,None]; w=st(133.,137.5,P[:,1])[:,None]; return C+(F-C)*w,h*(1-w[:,0]),m*(1-w[:,0])
def sm(p,n=40):
    from scipy.interpolate import CubicSpline; p=np.array(p,float); t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; return CubicSpline(t,p)(np.linspace(0,t[-1],n))
def earpaint(P,C):
    """the bowl of the ear and its drawn line; coordinates of the ear from the side: s towards the back, y up"""
    a=np.abs(P[:,0]); y=P[:,1]; s=-P[:,2]; k=(a>7.0)&(y>140.6)&(y<146.4)&(s>.2)&(s<3.4); Q=np.c_[s,y]; mix=lambda C,c,w:C+(np.asarray(c,float)-C)*np.clip(w,0,1)[:,None]
    b=st(1.12,.72,np.hypot((s-1.42)/.92,(y-144.15)/1.42))*k; C=mix(C,[251,202,183],.70*b); d=st(1.1,.5,np.hypot((s-1.10)/.50,(y-143.65)/.55))*k; C=mix(C,[238,150,134],.45*d)
    l,_=seg(Q,sm([(.72,145.05),(1.15,145.42),(1.72,145.50),(2.18,145.10),(2.42,144.40),(2.36,143.60),(2.02,142.85),(1.52,142.45)]),.075); C=mix(C,[190,96,86],.62*l*k); l,_=seg(Q,sm([(1.28,144.95),(1.72,144.55),(1.80,143.95),(1.50,143.35),(1.05,143.10),(.72,143.30)]),.065); C=mix(C,[200,104,92],.45*l*k); return C
def sheet_(m,A,px):
    at=np.c_[m['V'],m['N'],A]; im,mask=uvraster(m['uv'],m['T'],at,px,px); return im,mask
if __name__=='__main__':
    import os; o,S_=build(); COL=S_.collar; W=pickle.load(open('rig2.pkl','rb'))['W']; J=pickle.load(open('rig2.pkl','rb'))['joints']; V,N=S_.V,S_.N; _,Q=cc(S_.n,S_.Q); EM=np.asarray(S_.op@pickle.load(open('skin3.pkl','rb'))['em']); assert len(EM)==len(V); L=nails(V[:S_.n],W,J); print('nails',[(k,t.round(1).tolist()) for k,t,*_ in L]); D='../../viewer/assets/'; F=tris(V,Q); SH=legpaint.shape(V,F); r=[ao.Rays([dict(V=V,F=F)])]; A=ao.occl(V,N,r,n=80,eps=.12,tau=5.)[:,0]; A=ao.smooth(V,F,A,3); print('ao',np.percentile(A,[1,20,50,90]).round(2))
    for nm,px in (('face',1024),('body',2048)):
        m=o[nm]; half=len(m['V'])//1; k=m['V'][m['T']][:,:,0].mean(1)>=0; m=dict(m,T=m['T'][k]); im,mask=sheet_(m,np.c_[A,EM][m['src']],px); P=im[mask][:,:3]; n=im[mask][:,3:6]; n/=np.linalg.norm(n,axis=1,keepdims=True); a=im[mask][:,6]; C,h,nl=colours(P,n,J,L); amb=np.clip(a/.80,0,1)
        face_=st(131,134,P[:,1]) if nm=='face' else np.zeros(len(P)); from hairD import scalp; sp_=scalp(P)*(P[:,1]>134)*(nm=='face')
        occ=1-(1-amb)*(.55*(1-face_)+.0*face_); C=C*(1-(1-occ)[:,None]*np.array([.30,.62,.66])); C=earpaint(P-im[mask][:,7:10],C) if nm=='face' else C; I=np.zeros((px,px,3)); I[mask]=C/255; H=np.zeros((px,px)); H[mask]=h; R=np.full((px,px,3),.5); R[mask]=np.stack([.4+.6*amb,np.where(nl>.5,.30,.52),sp_],1); pc=px/m['cm']; nn=height_to_normal(H,pc,pc,mask)*.5+.5; pd=max(6,int(px/170)); I=bleed(I,mask,pd,B0/255); nn=bleed(nn,mask,pd,[.5,.5,1]); R=bleed(R,mask,pd,[1,.52,0])
        half_=lambda a,s:cv2.resize(a,(s,s),interpolation=cv2.INTER_AREA); save(D+nm+'_albedo.jpg',I,90); s=px//2; save(D+nm+'_normal.jpg',half_(nn,s),88,True); save(D+nm+'_orm.jpg',half_(R,s),84); print(nm,[os.path.getsize(D+f'{nm}_{t}.jpg')//1024 for t in ('albedo','normal','orm')],'KB')
    cv2.imwrite(S+'ts.png',np.hstack([cv2.resize(cv2.imread(D+f),(1000,1000),interpolation=cv2.INTER_AREA) for f in ('face_albedo.jpg','body_albedo.jpg')]))
