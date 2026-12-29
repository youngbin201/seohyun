from tools import *
def bgmask():
    con,_=concept(); g=con.min(2); w=(g>246).astype(np.uint8); h,W=w.shape; m=np.zeros((h+2,W+2),np.uint8); im=(w*255).copy()
    for y in range(0,h,8):
        for x in (0,W-1):
            if im[y,x]==255: cv2.floodFill(im,m,(x,y),128)
    for x in range(0,W,8):
        for y in (0,h-1):
            if im[y,x]==255: cv2.floodFill(im,m,(x,y),128)
    # the gap between the legs
    for y in range(730,1370,6):
        for x in range(345,362):
            if im[y,x]==255: cv2.floodFill(im,m,(x,y),128)
    return con,(im!=128)
if __name__=='__main__':
    con,A=bgmask(); K=.121; GY=1350.; CX=354.6
    cv2.imwrite(S+'mask.png',(A*255).astype(np.uint8))
    for y in range(700,1395,15):
        xs=np.where(A[y])[0]; r=np.split(xs,np.where(np.diff(xs)>1)[0]+1); r=[(a[0],a[-1]) for a in r if len(a)>12]
        print(y,round((GY-y)*K,1),' '.join(f'({(a-.5-CX)*K:6.2f},{(b+.5-CX)*K:6.2f})' for a,b in r))
