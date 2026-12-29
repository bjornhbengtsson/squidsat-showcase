# Release shot, footage half. The original GIF at its own framing and speed: no digital zoom. SquidSat replaces the two cubes.
# The station's window frame, which slides in at the end of the real pan, carries on across the lens and hides the change to 3D.
#   python3 release.py frames        writes fNNNN.jpg, 30 fps, ending on black
import cv2,json,os,sys,re,numpy as np
OUT='/home/claude/shorts/letgo/';W,H,FPS=1080,1290,30;Z=2.8;MX=132;ZF=2.84;Y0=(467-H/ZF)*.56          # crop of the 3:2 frame to 16:9, with a few pixels spare to steady the camera
START=46.6;TB=60.6                                                 # film seconds (the cut adds the longer assembly in front)
def smooth(x):x=np.clip(x,0,1);return x*x*x*(x*(6*x-15)+10)
_tt=np.arange(0,16,1/240);_ss=10+_tt*8.3333                          # the footage plays at its real speed throughout
_q=np.clip((_ss-88.)/7.8,0,1);_ss=np.where(_ss<88,_ss,88+7.8*(_q-_q**2/2));SRC=lambda t:float(min(np.interp(t-START,_tt,_ss),91.9))      # last real frame, reached without a jolt: the pan below takes over
SAT=lambda t:10+(t-START)*8.3333                                     # SquidSat's own clock never eases off
DIR=np.array([-.665,.747]);T1=START+(80-10)/8.3333                   # the real pan: the view climbs up and to the right on this line
def hand(t):                                                         # a held camera is never perfectly still: slow sway plus a little tremor, footage px and degrees
    g=.35+.65*float(smooth((t-51.2)/1.6));S=lambda *k:sum(a*np.sin(2*np.pi*f*t+p) for a,f,p in k)
    return g*np.array([S((1.5,.37,.4),(.8,.83,2.1),(.35,1.9,.9),(.14,3.7,4.)),S((1.7,.31,1.7),(.9,.94,.2),(.4,2.2,3.3),(.16,4.1,1.1))]),g*S((.10,.29,1.),(.06,.77,2.6),(.02,2.6,.5))
if __name__=='__main__':
    code=open('prep.py').read();i=code.index("def interp(");j=code.index("def paste(");INTERP=code[i:j]
    exec(code[:code.index("dis=cv2.DISOptical")].replace("os.makedirs('plate',exist_ok=True)",""));W,H=1080,1290      # bg[43..93]: original frames with the two cubes removed
    for f in range(8,43):bg[f]=cv2.imread(f'w/f{f:03d}.png')
    # the pod door catches the light while the satellites pass (source frames 44 to 48): keep the real pixels inside the bay, below the slot
    for f in range(44,49):
        po=np.float32([(277.6,328.6),(291.6,339.8),(289.6,345.2),(276.6,335.6)])+np.float32([0,.32*(f-44)]);mk=np.zeros((467,700),np.float32);cv2.fillPoly(mk,[np.int32(np.round(po*16))],1.,cv2.LINE_AA,4);mk=cv2.GaussianBlur(mk,(0,0),.7)[...,None]
        bg[f]=(bg[f]*(1-mk)+fr[f]*mk).astype(np.uint8)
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
    from scipy.interpolate import CubicSpline
    # steady the hand-held pan: follow the smoothed path of the solar arrays instead of the real one
    fs=np.arange(8,94);mv=np.array([np.median(fl[f][0][60:400,20:430].reshape(-1,2),0) for f in fs[:-1]]);path=np.r_[[[0,0]],np.cumsum(mv,0)];ph=lambda s:np.array([np.interp(s,fs,path[:,k]) for k in(0,1)]);dl=np.clip(gf(path,2.6,axis=0,mode='nearest')-path,-MX+3.6,MX-3.6);steady=lambda s:np.array([np.interp(s,fs,dl[:,k]) for k in(0,1)])
    # one pan: follow the real camera's smoothed path, then keep its line and build speed gently. ext(t) is what the still last frame has to add
    psm=gf(np.r_[path,path[-1]+np.arange(1,40)[:,None]*(path[-1]-path[-9])/8],2.6,axis=0);tq=np.arange(START,TB+.5,1/240);_cs=CubicSpline(np.arange(8,8+len(psm)),psm);pt=lambda q:_cs(q)
    steady=lambda q:np.clip(pt(q)-ph(q),-8.,8.)                         # put each real frame on the smooth path, so the pan eases in instead of starting with a jolt
    v=np.gradient(pt(10+(tq-START)*8.3333),1/240,axis=0);sp=84+46*smooth((tq-T1)/3.6);w_=smooth((tq-T1)/1.6)[:,None];v=v*(1-w_)+sp[:,None]*DIR*w_
    P_=pt(10.)+np.cumsum(v,0)/240;P_+=(pt(10+(T1-START)*8.3333)-np.array([np.interp(T1,tq,P_[:,k]) for k in(0,1)]));P_[tq<T1]=pt(10+(tq[tq<T1]-START)*8.3333)
    ex_=P_-pt(np.array([SRC(x) for x in tq]));ext=lambda t:np.array([np.interp(t,tq,ex_[:,k]) for k in(0,1)])
    BEAM=.47;UP,RT=560,520                                             # slope of the window beam; how far past the last frame the view can climb
    def widen(im):                                                      # carry the window frame on past the edges of the picture: the beam along its own line, the rest into the dark cabin
        im=im.astype(np.float32);yy_=np.arange(467);edge=cv2.GaussianBlur(im[:,-26:],(0,0),12)[:,-1:];d=np.arange(RT)[None,:,None];g=np.exp(-d/30.);R_=(cv2.GaussianBlur(im[:,-3:],(0,0),1.5)[:,-1:]*g+edge*(1-g))*np.exp(-d/150.)+np.float32([4,3,3])*(1-np.exp(-d/150.))
        a=np.concatenate([im,R_],1);W_=a.shape[1];top=cv2.GaussianBlur(a[:4].mean(0,keepdims=True).astype(np.float32),(0,0),.8);h=np.arange(UP,0,-1,dtype=np.float32)[:,None];X=np.arange(W_,dtype=np.float32)[None]+h/BEAM
        t=cv2.remap(top,X,np.zeros_like(X),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        for k_,(a_,b_) in enumerate(((0,60),(60,200),(200,UP))):          # further along it falls further out of focus
            if k_:q0,q1=UP-b_,UP-a_;t[q0:q1]=cv2.GaussianBlur(t,(0,0),4*k_)[q0:q1]
        return np.concatenate([t*np.exp(-h[...,None]/420.),a],0)
    from common import src as src0,zoom as zoom0;W,H=1080,1290
    ks=np.arange(49,93);L=np.array([lead[k] for k in ks],float);FL=np.array([foll[k] for k in ks],float);bb=.05+.95*ss(50,78,ks);Ct=gf(FL*(1-bb)[:,None]+L*bb[:,None],1.3,axis=0,mode='nearest')
    center=lambda s:Ct[0]+(s-49)*np.array([6.5,-7.]) if s<49 else np.array([np.interp(s,ks,Ct[:,j_]) for j_ in(0,1)])
    # SquidSat against the station: its track minus the camera pan, then straight on at the same speed
    qs=np.arange(80,92);vs=np.polyfit(qs,np.array([center(q)-ph(q) for q in qs]),1)[0];world=lambda q:center(q)-ph(q) if q<=91 else center(91)-ph(91)+vs*(q-91)
    OPEN=np.float32([(-60,-20),(100,40),(150,58),(200,76),(250,95),(300,115),(350,132),(400,152),(450,172),(490,190),(510,205),(522,230),(528,260),(527,300),(517,330),(510,380),(508,520),(-60,520)])      # clear part of the window in frame 92
    pass
    want=[int(a) for a in sys.argv[2].split(',')] if len(sys.argv)>2 else range(int((TB-START)*FPS)+1)
    for n in want:
        t=START+n/FPS;s=SRC(t);f=int(s);im=interp(min(f,92),min(s-f,1) if f<93 else 1.).astype(np.float32)
        e=ext(t);hd,ro=hand(t);sx,sy=steady(s)+e+hd;ox_,oy_=(sx-MX)*ZF,(sy-Y0)*ZF
        far=abs(e).max()>.02;cv_=widen(im) if far else im;up_=UP if far else 0
        big=cv2.warpAffine(cv_,np.float32([[ZF,0,ox_],[0,ZF,oy_-up_*ZF]]),(W,H),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE);big=np.clip(big+.55*(big-cv2.GaussianBlur(big,(0,0),1.6)),0,255)
        if SAT(t)>43.4:
            # nearest rendered attitude, resized from the old zoom to this one
            q=SAT(t);c=world(q)+ph(s) if q>49 else center(q);X,Y=c[0]*ZF+ox_,c[1]*ZF+oy_;A=np.zeros((H,W,4),np.float32);fn=f'spin/{n:04d}.png'
            if os.path.exists(fn):
                S=cv2.imread(fn,-1).astype(np.float32)/255;PX=S.shape[0];S[...,:3]*=S[...,3:];r=ZF/6.;S=cv2.GaussianBlur(S,(0,0),.45/r);A=cv2.warpAffine(S,np.float32([[r,0,X-r*PX/2],[0,r,Y-r*PX/2]]),(W,H),flags=cv2.INTER_LINEAR)
            if s<49.6:                                              # the slot in the pod hides what has not come out yet
                yb,xb=np.mgrid[0:H,0:W].astype(np.float32);d=(((xb-ox_)/ZF-274.5)*25-((yb-oy_)/ZF-313)*20)/np.hypot(25,20);A*=np.clip((d+6.)/1.2+.5,0,1)[...,None]
            if q>88:                                                # it passes behind the window frame, which is close to the lens and out of focus
                po=(OPEN+np.float32([ph(s)-ph(92)]))*ZF+np.float32([[ox_,oy_]]);mk=np.zeros((H,W),np.float32);cv2.fillPoly(mk,[np.int32(po*16)],1.,cv2.LINE_AA,4);A*=cv2.GaussianBlur(mk,(0,0),7)[...,None]
            A=cv2.GaussianBlur(A,(0,0),.62);lift=np.float32([.085,.070,.062])*255;big=big*(1-A[...,3:])+A[...,:3]*255*(1-lift/255)+lift*A[...,3:]
        v=(ext(t+.5/FPS)-ext(t-.5/FPS))*ZF;L_=float(np.hypot(*v))*.5
        if L_>1.2:                                                  # half-shutter blur along the pan
            m=int(L_)+3|1;K=np.zeros((m,m),np.float32);u_=v/np.hypot(*v)*L_/2;cv2.line(K,tuple(int(round((m//2+a_)*16)) for a_ in -u_),tuple(int(round((m//2+a_)*16)) for a_ in u_),1,1,cv2.LINE_AA,4);big=cv2.filter2D(big,-1,K/K.sum())
        big=cv2.warpAffine(big,cv2.getRotationMatrix2D((W/2,H/2),ro,1.004),(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        big=big*(1-float(smooth((t-59.5)/1.1)))                     # the dark cabin sinks to black
        cv2.imwrite(OUT+f'{n:05d}.jpg',np.clip(big+np.random.default_rng(n).triangular(-1.4,0,1.4,(H,W,1))+.5*(big>.5),0,255).astype(np.uint8),[1,96])
    print('frames',len(want),'last source frame',SRC(TB),'steadying px',np.abs(dl).max(0))
