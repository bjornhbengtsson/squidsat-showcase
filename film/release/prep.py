import cv2,numpy as np,os
from common import *
from tracks import lead,foll
os.makedirs('plate',exist_ok=True)
fr={f:cv2.imread(f'w/f{f:03d}.png') for f in range(43,95)}
yy,xx=np.mgrid[0:467,0:700].astype(np.float32)
def m(c,r,s=1.2): return np.clip((r-np.hypot(xx-c[0],yy-c[1]))/s+.5,0,1).astype(np.float32)
bg={}
for f,i in fr.items():
    if f in lead:
        k=((m(lead[f],10.5)+m(foll[f],10.5))>0).astype(np.uint8)*255
        i=cv2.inpaint(i,k,4,cv2.INPAINT_TELEA)
    bg[f]=i
orb=cv2.SIFT_create(3000)
def msk(f):
    if f in(44,45,46,47,48):
        o=np.zeros((467,700),np.uint8);tip=np.array([315.6,299.])+(f-49)*np.array([6.5,-7.]);b=tip-np.array([.62,-.78])*32
        cv2.line(o,tuple(np.int32(tip)),tuple(np.int32(b)),255,21);return o
    return ((m(lead[f],12)+m(foll[f],12))>0).astype(np.uint8)*255 if f in lead else np.zeros((467,700),np.uint8)
ft={f:orb.detectAndCompute(cv2.cvtColor(fr[f],cv2.COLOR_BGR2GRAY),255-msk(f)) for f in range(43,93)}
for f in range(44,93):
    left=msk(f);out=fr[f].copy()
    for g in sorted(range(max(43,f-14),min(92,f+14)+1),key=lambda g:abs(abs(g-f)-7)):
        if abs(g-f)<(3 if f<52 else 4) or not left.any():continue
        ma=cv2.BFMatcher().knnMatch(ft[f][1],ft[g][1],k=2);ma=[a for a,b in ma if a.distance<.7*b.distance]
        P=np.float32([ft[f][0][a.queryIdx].pt for a in ma]);Q=np.float32([ft[g][0][a.trainIdx].pt for a in ma])
        w=np.hypot(*(P-(lead[f] if f in lead else np.array([285.,325.]))).T)<170
        if w.sum()<25:continue
        Hm,_=cv2.findHomography(Q[w],P[w],cv2.RANSAC,1.5)
        if Hm is None:continue
        wi=cv2.warpPerspective(fr[g],Hm,(700,467),flags=cv2.INTER_CUBIC);bad=cv2.warpPerspective(msk(g),Hm,(700,467),borderValue=255)
        ok=((left>0)&(bad<10)).astype(np.uint8)
        ring=((cv2.dilate(msk(f),np.ones((9,9)))>0)&(msk(f)==0)&(bad<10))
        if ring.any():wi=np.clip(wi+(out[ring].astype(float)-wi[ring]).mean(0),0,255).astype(np.uint8)
        out[ok>0]=wi[ok>0];left[ok>0]=0
    if left.any():out=cv2.inpaint(out,left,3,cv2.INPAINT_TELEA)
    al=cv2.GaussianBlur(msk(f),(0,0),1.2)[...,None]/255.;bg[f]=(fr[f]*(1-al)+out*al).astype(np.uint8)
dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);G={f:cv2.cvtColor(i,cv2.COLOR_BGR2GRAY) for f,i in bg.items()}
fl={}
for f in range(43,94): fl[f]=(dis.calc(G[f],G[f+1],None),dis.calc(G[f+1],G[f],None))
def interp(f,a):
    if a<1e-3:return bg[f].copy()
    A,B=fl[f]
    p=cv2.remap(bg[f],xx-np.float32(a)*A[...,0],yy-np.float32(a)*A[...,1],1,borderMode=cv2.BORDER_REPLICATE)
    q=cv2.remap(bg[f+1],xx-np.float32(1-a)*B[...,0],yy-np.float32(1-a)*B[...,1],1,borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(p,1-a,q,a,0)
def paste(o,tr,f,a,fade):
    g=min(f+1,92)
    if f<49 or fade<=0:return o
    f=min(f,92);c=tr[f]*(1-a)+tr[g]*a
    P=[cv2.warpAffine(fr[k],np.float32([[1,0,c[0]-tr[k][0]],[0,1,c[1]-tr[k][1]]]),(700,467)) for k in(f,g)]
    w=ss(.25,.75,a);p=cv2.addWeighted(P[0],1-w,P[1],w,0)
    al=(m(c,9.6,2.0)*fade)[...,None];return (o*(1-al)+p*al).astype(np.uint8)
T1=tsrc(91.6);n=int(T1*FPS)
from scipy.ndimage import gaussian_filter1d as gf
ks=np.arange(49,93);L=np.array([lead[k] for k in ks],float);Ls=gf(L,1.6,axis=0,mode='nearest')
def cam(s): return np.array([np.interp(s,ks,Ls[:,j]) for j in(0,1)])
t88=tsrc(88.6);t90=tsrc(90.0);print('cube handoff',t88,t90,'plate end src',src(T1))

# 3U centre track: slides out of the deployer, then settles onto the lead satellite's real path
FL=np.array([foll[k] for k in ks],float);bb=.05+.95*ss(50,78,ks)
Ct=FL*(1-bb)[:,None]+L*bb[:,None];Ct=gf(Ct,1.3,axis=0,mode='nearest')
def center(s):
    if s<49:return Ct[0]+(s-49)*np.array([6.5,-7.])
    return np.array([np.interp(s,ks,Ct[:,j]) for j in(0,1)])
info=[];geom=[]
for i in range(n):
    t=i/FPS;s=min(src(t),92.0);f=int(s);a=s-f;z=zoom(t)
    clean=interp(f,a)
    c=cam(max(s,49));k=ss(2.0,5.2,t);cen=np.array([350,233.5])*(1-k)+c*k
    hw,hh=W/2/z,H/2/z;cen=np.array([np.clip(cen[0],hw,700-hw),np.clip(cen[1],hh,467-hh)])
    M=np.float32([[z,0,W/2-z*cen[0]],[0,z,H/2-z*cen[1]]]);sg=max(0,(z-2.2))*.42
    r=cv2.warpAffine(clean,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    if sg>.3:r=cv2.GaussianBlur(r,(0,0),sg)
    cv2.imwrite(f'plate/q{i+1:04d}.jpg',r,[1,95])
    info.append(((center(s)-cen)*z).tolist()+[float(z),float(s)]);geom.append(cen.tolist())
import json;json.dump(info,open('info.json','w'));json.dump(geom,open('geom.json','w'));print(n)
