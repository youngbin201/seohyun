"""chin: the profile fell back too far from the lower lip and ended in a round ball. The chin comes forward and gets a tighter corner, measured against the side views of game models; the front outline stays
as it is (only depth changes); works on skin3.pkl after lidfix.py"""
import pickle,sys,numpy as np; from scipy.interpolate import PchipInterpolator as PC; from sculpt import st
AY=PC([133.8,134.9,135.3,135.6,136.0,136.5,137.0,137.4,137.9,138.4],[0,.40,.60,.60,.50,.36,.21,.09,.02,0]); GX=PC([0,.7,1.5,2.3,3.2,4.2,5.4],[1,.97,.82,.56,.29,.09,0])
AS=PC([133.8,134.9,135.3,135.6,136.0,136.5,137.0,137.4,137.9,138.4,139.4],[0,.40,.57,.57,.48,.38,.30,.235,.15,.08,0])      # beside the mouth it fades out slowly, so that the three-quarter outline has no dent
def shift(X):
    x,y,z=np.asarray(X).T; x=abs(x); s=st(.7,2.2,x); return (AY(np.clip(y,133.8,138.4))*(1-s)+AS(np.clip(y,133.8,139.4))*s)*GX(np.clip(x,0,5.4))*st(3.0,6.6,z)
if __name__=='__main__':
    G=pickle.load(open('skin3.pkl','rb')); assert 'chin' not in G,'already done'
    X=G['X']; d=shift(X); G['X']=X+np.c_[0*d,0*d,d]; G['chin']=True; print('points moved',(d>.01).sum(),'largest',d.max().round(3)); pickle.dump(G,open('skin3.pkl','wb'))
