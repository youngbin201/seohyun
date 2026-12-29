"""check: build/look_fit.glb, the fitting body in some motions. Run from ../model after fitting.py"""
import sys; sys.argv=sys.argv[:1]; sys.path[:0]=['.','../export','../vrchat']
import pickle,shutil,numpy as np, look, glb
F=pickle.load(open('../vrchat/build/fitting.pkl','rb')); idx={b['name']:i for i,b in enumerate(look.B)}; p=dict(F['parts'][0]); p['J']=np.vectorize(lambda j:idx[F['bones'][j]['name']])(p['J'])
glb.TX='../vrchat/build/fit/'; print(round(look.build('../vrchat/build/look_fit.glb',[p],clips=['tpose','stand','cheer','sit'],TXN=dict(Fitting='fitting'))/1e6,1),'MB')
