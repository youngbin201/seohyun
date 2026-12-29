"""outline of the slender figure as few points joined by one smooth curve each (cm, new height y). Ratios after sportswear dolls: waist .54, ribs .59, bust .71, shoulders .95 of the hips"""
import numpy as np
from scipy.interpolate import CubicSpline, make_smoothing_spline
OUT=[(10,8.35),(13,8.25),(18.5,8.7),(24,9.75),(30,11.0),(35,11.55),(38,11.6),(41,11.35),(44,10.85),(47,10.4),(50,10.25),(53,10.45),(56,10.95),(60,11.9),(64.5,13.1),(68,14.0),(72,14.95),(76,15.7),(80,16.1),(83,15.95),(86,15.3),(89,14.25),(92,12.95),(95,11.5),(98,10.1),(101,9.1),(103,8.75),(105.5,8.8),(109,9.25),(112,9.65),(115,9.95),(118,10.2),(121,10.35),(124,10.3),(128,9.8)]
INN=[(10,3.15),(13,3.5),(18.5,3.6),(24,3.4),(30,2.95),(35,2.65),(38,2.55),(41,2.4),(44,2.15),(47,1.9),(50,1.75),(53,1.7),(56,1.65),(60,1.45),(64.5,1.1),(68,.8),(72,.45),(76,.2),(80,.05)]
# side view: bowed forward in the thigh, knee in front, calf swung back, pelvis tilted, hollow back (heights and depths measured on the side view of the reference)
BAK=[(10,-5.85),(13,-5.95),(18.5,-6.75),(24,-7.75),(30,-8.45),(35,-8.6),(38,-8.35),(41,-7.7),(44,-6.7),(47,-5.55),(50,-4.6),(53,-4.2),(56,-4.25),(60,-4.75),(64.5,-5.55),(68,-6.25),(72,-7.2),(76,-8.35),(80,-9.65),(83,-10.5),(86,-10.85),(89,-10.4),(92,-9.1),(95,-7.35),(98,-5.7),(101,-4.5),(103.5,-3.95),(106,-4.0),(109,-4.6),(112,-5.45),(115,-6.3),(118,-6.95),(121,-7.25),(124,-7.2),(128,-6.6)]
FRO=[(10,.95),(13,.55),(18.5,.45),(24,.75),(30,1.25),(35,1.85),(38,2.35),(41,3.0),(44,3.85),(47,5.0),(50,5.95),(53,6.5),(56,6.85),(60,7.3),(64.5,7.9),(68,8.35),(72,8.75),(76,8.95),(80,8.85),(83,8.7),(86,8.6),(89,8.55),(92,8.5),(95,8.35),(98,8.1),(101,7.85),(103.5,7.8),(106,7.95),(109,8.2),(112,8.25),(115,7.9),(118,7.3),(121,6.5),(124,5.6),(128,4.6)]
def curve(tab,lam=1.2): t=np.array(tab,float); return make_smoothing_spline(t[:,0],t[:,1],lam=lam)
outer,inner,back,front=(curve(t) for t in (OUT,INN,BAK,FRO))
def turns(c,a,b,h=.25):
    """heights where the curve changes from hollow to round"""
    y=np.arange(a,b,h); k=c(y,2); return y[1:][np.sign(k[1:])!=np.sign(k[:-1])]
if __name__=='__main__':
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; d=np.load('../out/fg/outline.npz'); from bodyC import FY,PC; fy=PC(*np.array(FY).T); y=np.arange(10,128,.25); yb=fy(d['ys']); print('front outline changes between hollow and round at',turns(outer,14,126).round(1),'back',turns(back,14,126).round(1),'steepest step per cm',abs(np.diff(outer(y))/.25).max().round(2))
    con=np.array([(76,16.11,.24),(74,15.81,.24),(72,15.28,.35),(70,14.69,.53),(67.5,13.98,.89),(65,13.33,1.12),(62.5,12.63,1.24),(60,11.86,1.24),(57.5,11.27,1.24),(55,10.8,1.18),(52.5,10.38,1.),(50,10.21,1.),(48,10.62,1.36),(46,11.03,1.89),(44,11.56,2.36),(42,11.86,2.54),(40,11.98,2.65),(38,12.09,2.77),(36,12.04,2.89),(34,11.86,3.01),(32,11.5,3.13),(30,11.15,3.19),(27.5,10.56,3.36),(25,9.91,3.42),(22.5,9.32,3.54),(20,8.79,3.72)])
    f,a=plt.subplots(1,2,figsize=(11,13)); 
    for s in (1,-1):
        a[0].plot(s*d['old'][:,1],d['ys'],'0.7',lw=1.5,label='before' if s>0 else None); a[0].plot(s*con[:,1],con[:,0],'tab:orange',lw=1.5,label='drawing' if s>0 else None); a[0].plot(s*con[:,2],con[:,0],'tab:orange',lw=1.5); a[0].plot(s*outer(y),y,'k',lw=2,label='new' if s>0 else None); k=y<80; a[0].plot(s*inner(y[k]),y[k],'k',lw=2)
    a[1].plot(d['old'][:,2],d['ys'],'0.7'); a[1].plot(d['old'][:,3],d['ys'],'0.7'); a[1].plot(back(y),y,'k',lw=2); a[1].plot(front(y),y,'k',lw=2); a[0].legend()
    for q in a: q.set_aspect('equal'); q.grid(alpha=.3)
    plt.tight_layout(); plt.savefig('../out/fg/prof.png',dpi=62)
