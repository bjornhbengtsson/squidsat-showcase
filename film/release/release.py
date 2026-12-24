# Release shot, footage half. The original GIF at its own framing and speed: no digital zoom. SquidSat replaces the two cubes.
# The station's window frame, which slides in at the end of the real pan, carries on across the lens and hides the change to 3D.
#   python3 release.py frames        writes fNNNN.jpg, 30 fps, ending on black
import cv2,json,os,sys,re,numpy as np
OUT='/tmp/rl/';W,H,FPS=1280,720,30;Z=W/700;MX=9;ZF=W/(700-2*MX);Y0=(467-H/ZF)*.56          # crop of the 3:2 frame to 16:9, with a few pixels spare to steady the camera
START=46.6;TA,TB=57.1,60.6                       # film seconds; the pan carries on until the window frame has covered everything
def smooth(x):x=np.clip(x,0,1);return x*x*x*(x*(6*x-15)+10)
_tt=np.arange(0,16,1/240);_rr=8.333-2.3*smooth((_tt-4.9)/2.5);_rr=_rr*(1-smooth((_tt-10.3)/2.6));_ss=10+np.r_[0,np.cumsum(_rr)[:-1]/240]      # 4.7 s of waiting, then release at real speed easing a little slower
SRC=lambda t:float(min(np.interp(t-START,_tt,_ss),91.9))
def E(t):                                                          # extra pan, source px: eases up to a steady 285 px/s and never slows while anything is visible
    x=max(0.,t-TA);a=1.6;return 285.*(x*x*x/a**2-x**4/(2*a**3) if x<a else x-a/2)
_rs=8.333-2.3*smooth((_tt-4.9)/2.5);_sat=10+np.r_[0,np.cumsum(_rs)[:-1]/240];SAT=lambda t:float(np.interp(t-START,_tt,_sat))      # SquidSat's own clock: it never eases off
if __name__=='__main__':
    code=open('prep.py').read();i=code.index("def interp(");j=code.index("def paste(");INTERP=code[i:j]
    exec(code[:code.index("dis=cv2.DISOptical")].replace("os.makedirs('plate',exist_ok=True)",""))      # bg[43..93]: original frames with the two cubes removed
    for f in range(8,43):bg[f]=cv2.imread(f'w/f{f:03d}.png')
    dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);G={f:cv2.cvtColor(i_,cv2.COLOR_BGR2GRAY) for f,i_ in bg.items()}
    # the GIF's dither is noise that changes every frame: averaging motion-aligned neighbours removes it and gives back real detail
    cl={}
    for f in bg:
        num=bg[f].astype(np.float32)*1.;den=np.ones((467,700,1),np.float32);R_=4 if f<50 else 2
        for g in range(f-R_,f+R_+1):
            if g==f or g not in bg:continue
            fl_=dis.calc(G[f],G[g],None);q=cv2.remap(bg[g],xx+fl_[...,0],yy+fl_[...,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
            d=cv2.GaussianBlur(np.abs(q-bg[f]).mean(2),(0,0),1.5);w=np.exp(-(d/7)**2)[...,None];num+=q*w;den+=w
        cl[f]=np.clip(num/den,0,255).astype(np.uint8)
    bg=cl;G={f:cv2.cvtColor(i_,cv2.COLOR_BGR2GRAY) for f,i_ in bg.items()};fl={f:(dis.calc(G[f],G[f+1],None),dis.calc(G[f+1],G[f],None)) for f in range(8,93)};exec(INTERP)
    from scipy.ndimage import gaussian_filter1d as gf
    # steady the hand-held pan: follow the smoothed path of the solar arrays instead of the real one
    fs=np.arange(8,94);mv=np.array([np.median(fl[f][0][60:400,20:430].reshape(-1,2),0) for f in fs[:-1]]);path=np.r_[[[0,0]],np.cumsum(mv,0)];ph=lambda s:np.array([np.interp(s,fs,path[:,k]) for k in(0,1)]);dl=np.clip(gf(path,2.6,axis=0,mode='nearest')-path,-MX,MX);steady=lambda s:np.array([np.interp(s,fs,dl[:,k]) for k in(0,1)])
    from common import src as src0,zoom as zoom0
    ks=np.arange(49,93);L=np.array([lead[k] for k in ks],float);FL=np.array([foll[k] for k in ks],float);bb=.05+.95*ss(50,78,ks);Ct=gf(FL*(1-bb)[:,None]+L*bb[:,None],1.3,axis=0,mode='nearest')
    center=lambda s:Ct[0]+(s-49)*np.array([6.5,-7.]) if s<49 else np.array([np.interp(s,ks,Ct[:,j_]) for j_ in(0,1)])
    # SquidSat against the station: its track minus the camera pan, then straight on at the same speed
    qs=np.arange(80,92);vs=np.polyfit(qs,np.array([center(q)-ph(q) for q in qs]),1)[0];world=lambda q:center(q)-ph(q) if q<=91 else center(91)-ph(91)+vs*(q-91)
    OPEN=np.float32([(-60,-20),(100,40),(150,58),(200,76),(250,95),(300,115),(350,132),(400,152),(450,172),(490,190),(510,205),(522,230),(528,260),(527,300),(517,330),(510,380),(508,520),(-60,520)])      # clear part of the window in frame 92
    nsat=len(os.listdir('satp'));old=np.array(json.load(open('info.json')))                      # the rendered SquidSat pass: offset, zoom and source frame of each picture
    want=[int(a) for a in sys.argv[2].split(',')] if len(sys.argv)>2 else range(int((TB-START)*FPS)+1)
    for n in want:
        t=START+n/FPS;s=SRC(t);f=int(s);im=interp(min(f,92),min(s-f,1) if f<93 else 1.).astype(np.float32)
        sx,sy=steady(s);ox_,oy_=(sx-MX)*ZF,(sy-Y0)*ZF;big=cv2.warpAffine(im,np.float32([[ZF,0,ox_],[0,ZF,oy_]]),(W,H),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE);big=np.clip(big+.55*(big-cv2.GaussianBlur(big,(0,0),1.6)),0,255)
        if s>46.5:
            # nearest rendered attitude, resized from the old zoom to this one
            q=SAT(t);k=min(float(np.interp(q,old[:,3],np.arange(len(old)))),nsat-1.001);k0=int(k);p=[f'satp/s{q+1:04d}.png' for q in(k0,min(k0+1,len(old)-1))]
            c=world(q)+ph(s) if s>49 else center(q);X,Y=c[0]*ZF+ox_,c[1]*ZF+oy_;A=np.zeros((H,W,4),np.float32)
            for q,wt in((k0,1-(k-k0)),(min(k0+1,len(old)-1),k-k0)):
                fn=f'satp/s{q+1:04d}.png'
                if wt<=0 or not os.path.exists(fn):continue
                S=cv2.imread(fn,-1).astype(np.float32)/255;S[...,:3]*=S[...,3:];r=ZF/old[q,2];S=cv2.GaussianBlur(S,(0,0),max(.01,.45/r)) if r<.95 else S
                A+=wt*cv2.warpAffine(S,np.float32([[r,0,X-r*(W/2+old[q,0])],[0,r,Y-r*(H/2+old[q,1])]]),(W,H),flags=cv2.INTER_LINEAR)
            if s<49.6:                                              # the deployer's door hides what has not come out yet
                yb,xb=np.mgrid[0:H,0:W].astype(np.float32);d=(((xb-ox_)/ZF-274.5)*25-((yb-oy_)/ZF-313)*20)/np.hypot(25,20);A*=np.clip(d/1.2+.5,0,1)[...,None]
            if q>88:                                                # it passes behind the window frame, which is close to the lens and out of focus
                po=(OPEN+np.float32([ph(s)-ph(92)]))*ZF+np.float32([[ox_,oy_]]);mk=np.zeros((H,W),np.float32);cv2.fillPoly(mk,[np.int32(po*16)],1.,cv2.LINE_AA,4);A*=cv2.GaussianBlur(mk,(0,0),7)[...,None]
            A=cv2.GaussianBlur(A,(0,0),.62);lift=np.float32([.085,.070,.062])*255;big=big*(1-A[...,3:])+A[...,:3]*255*(1-lift/255)+lift*A[...,3:]
        # carry the window frame on across the lens
        e=E(t)*Z;v=(E(t+.5/FPS)-E(t-.5/FPS))*Z
        if e>.05:
            xb=np.arange(W,dtype=np.float32)+e;yb=np.arange(H,dtype=np.float32)
            edge=cv2.GaussianBlur(big[:,-6:].mean(1,keepdims=True),(1,0),0,sigmaX=.01,sigmaY=40) if 0 else cv2.GaussianBlur(big[:,-40:],(0,0),18)[:,-1:]
            ext=edge*np.exp(-np.clip(np.arange(W)-0,0,None)/170.)[None,:,None]+np.float32([5,4,4]);g_=np.exp(-np.arange(W)/45.)[None,:,None];ext=ext*(1-g_)+cv2.GaussianBlur(big[:,-3:].mean(1,keepdims=True).astype(np.float32).repeat(3,1),(0,0),3)[:,1:2]*g_;wide=np.concatenate([big,ext],1)
            big=cv2.remap(wide,np.repeat(np.clip(xb,0,2*W-1)[None],H,0),np.repeat(yb[:,None],W,1),cv2.INTER_LINEAR)
            if v>2:big=cv2.blur(big,(int(v*.5)|1,1))                # half-shutter blur along the pan
            big=big*(1-float(smooth((t-59.7)/.9)))             # the last of the frame's grey sinks to black
        cv2.imwrite(OUT+f'f{n:04d}.jpg',np.clip(big,0,255).astype(np.uint8),[1,95])
    print('frames',len(want),'last source frame',SRC(TB),'steadying px',np.abs(dl).max(0))
