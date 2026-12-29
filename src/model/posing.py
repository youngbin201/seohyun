"""linear blend skinning in Python for previews and tests"""
import pickle,numpy as np, helpers
from body import BONES
from retarget import J0
def skin(V,W,R,P,f,cache=None):
    X=helpers.split(W) if W.shape[1]==len(BONES) else W; B=BONES+helpers.HALF; out=np.zeros_like(V)
    if helpers.HALF[0] not in R: helpers.rotations(R)
    J=lambda b:J0[helpers.HPOS.get(b,b)]; Q=lambda b:P[helpers.HPOS.get(b,b)]
    for j,b in enumerate(B):
        w=X[:,j]; i=np.where(w>1e-4)[0]
        if len(i): out[i]+=w[i,None]*((V[i]-J(b))@R[b][f].T+Q(b)[f])
    return out

def skin_sleeve(V,W,R,P,f):
    """hoodie: loose sleeves follow the arms as tubes (helpers.SLEEVE)"""
    import helpers as h
    if h.HALF[0] not in R: h.rotations(R)
    r={k:v[f:f+1] for k,v in R.items()}; p={k:v[f:f+1] for k,v in P.items()}; h.sleeves(r,p); X=h.sleeve_split(h.split(W)); B=BONES+h.HALF+h.SLEEVE; out=np.zeros_like(V); pos={**h.HPOS,**h.SPOS}
    for j,b in enumerate(B):
        w=X[:,j]; i=np.where(w>1e-4)[0]
        if len(i): out[i]+=w[i,None]*((V[i]-J0[pos.get(b,b)])@r[b][0].T+p[pos.get(b,b)][0])
    return out
