"""front silhouette of the face against the concept's outline, chin and under-eye heights"""
from sculpt import *; import numpy as np
F=None
def half(V,yy,F,ok=None):
    s=V[:,1]-yy; o=0
    for a,c in ((0,1),(1,2),(2,0)):
        p,q=F[:,a],F[:,c]; k=(s[p]*s[q]<=0)&(s[p]!=s[q]); k&=(V[p,2]>(3.2 if yy<136.6 else -1.0)) ; 
        if ok is not None: k&=ok[p]&ok[q]
        t=s[p[k]]/(s[p[k]]-s[q[k]]); x=V[p[k],0]+(V[q[k],0]-V[p[k],0])*t; o=max(o,x.max()) if len(x) else o
    return o
if __name__=='__main__':
    import pickle; from headB import *; d=pickle.load(open('h2.pkl','rb')); H,X2=d['H'],d['X2']; F=H.F
    e2=H.M2@H.eard; ok=e2<.12
    for y,h in HALF: print(y,'target',h,'now',round(half(X2,y,F,ok),2),'base',round(half(H.X0,y,F,ok),2))
    print('lowest chin',X2[(X2[:,2]>4.5)][:,1].min().round(2))
