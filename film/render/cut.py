# Joins every section into the film, with titles.   python cut.py out.mp4 [ranges a,b in film frames]
# Size and frame rate come from settings.py (SQUID_W, SQUID_FPS); frames are read from SQUID_OUT. Timing is the locked cut's:
# every boundary below is the same number of seconds as in the first release, whatever the frame rate.
import cv2,json,os,sys,glob,subprocess,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import settings as S
sys.path.insert(0,S.SCENE);OUTF=sys.argv[1];RG=[tuple(map(int,x.split(','))) for x in sys.argv[2:]] or [(0,S.LENGTH)];sys.argv=['x','--look=milky']
import titles as TT
F=S.OUT;FPS=S.FPS;X=26.2;SH=X+12                # X: how much longer the assembly is than the first cut. film time = scene clock + SH
W,H=S.W,S.H
sm=lambda x:(lambda x:x*x*(3-2*x))(min(max(x,0),1))
def up(i):
    i=cv2.resize(i,(W,H),interpolation=cv2.INTER_LANCZOS4);return cv2.addWeighted(i,1.18,cv2.GaussianBlur(i,(0,0),1.3*W/1280),-.18,0)
last={}
def rd(p,k):
    i=cv2.imread(p) if os.path.exists(p) else None
    if i is None:miss.append(p);return last.get(k,np.zeros((H,W,3),np.uint8))
    last[k]=i if i.shape[:2]==(H,W) else up(i);return last[k]
miss=[];J={}
for f in sorted(glob.glob(F+'labels*.json'),key=os.path.getmtime):J.update(json.load(open(f)))
BO={k:(5.0+8.8*i,11.0+8.8*i) for i,k in enumerate(('BATT','EPS05','OBC2','CONN','DANT'))};TY={}
for nm,(b,e) in BO.items():
    v=[J[str(n)][2] for n in range(round((b+.3)*FPS),round((e-.4)*FPS)) if str(n) in J];TY[nm]=min(max(float(np.median(v))*720,120),524) if v else 300
SCI=dict(luminosity=('LUM',.655,.43,False,112),peec=('PEEC',.385,.46,True,None),ndant=('NDANT',.455,.46,True,None),next=('NEXT',.55,.46,True,None))
def reveal(img,ov,a,p):                     # fade by a, written on from the left by p
    if a<=0:return img
    x=np.arange(W,dtype=np.float32)/W;m=np.clip((p*1.15-x)/.12,0,1);m=(m*m*(3-2*m)*a)[None,:,None];return (img*(1-m)+ov*m).astype(np.uint8)
ST=dict(open=71.0,luminosity=76.3,peec=84.6,ndant=92.4,next=99.9,home=107.4,end=999)
def sci(sh,m):                              # m: frame on the scene clock
    I=rd(F+f's/{sh}_{m:05d}.jpg',sh)
    if sh in SCI:
        k,ex,cy,dim,ty=SCI[sh];o=list(ST);t=m/FPS-ST[sh];L=ST[o[o.index(sh)+1]]-ST[sh];a=sm((t-.55)/.35)*(1-sm((t-L+1.15)/.45));p=sm((t-.55)/.9)
        if a>0:I=reveal(I,TT.draw(I,k,ex,cy,ex,dim=dim,ty=ty),a,p)
    return I
def science(m):
    t=m/FPS;o=list(ST)
    for i,sh in enumerate(o[:-1]):
        b=ST[o[i+1]]
        if t<b-.42:return sci(sh,m)
        if t<b+.42:k=sm((t-b+.42)/.84);return cv2.addWeighted(sci(sh,m),1-k,sci(o[i+1],m),k,0)
REL_FROM_FILM=os.path.exists(F+'r/from_film.txt')       # release frames lifted from the first release (release_from_film.py): their fade-in is already in them
def frame(n):
    t=n/FPS
    if t<45+X:
        I=rd(F+f'a/{n:05d}.jpg','a');L=J.get(str(n))
        if L:
            nm,cx,cy,ex,on=L;b,e=BO[nm];a=on if t>b+.5 else sm((t-b+.1)/.3);p=sm((t-b)/.8);I=reveal(I,TT.draw(I,nm,cx,cy,ex,ty=TY[nm]),a,p)
        return I
    if t<46.6+X:return np.zeros((H,W,3),np.uint8)
    q=n-round((46.6+X)*FPS)
    if q<420*S.K:
        I=rd(F+f'r/f{q//S.K:04d}.jpg','r');k=q/FPS          # the release is footage at 30 fps: at 60 each frame shows twice
        return cv2.convertScaleAbs(I,alpha=sm(k/.5)) if k<.5 and not REL_FROM_FILM else I
    m=n-round(SH*FPS);t=m/FPS;E=lambda:rd(F+f'e/{m:05d}.jpg','e')
    if t<70.6:return E()
    if t<71.8:k=sm((t-70.6)/1.2);return cv2.addWeighted(E(),1-k,science(m),k,0)
    if t<109.7:return science(m)
    if t<110.9:k=sm((t-109.7)/1.2);return cv2.addWeighted(science(m),1-k,E(),k,0)
    return E()
if __name__=='__main__':
    try:import imageio_ffmpeg;FF=imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:FF='ffmpeg'
    if OUTF.endswith(('.png','.jpg')):          # stills: python cut.py name_%05d.png a,b ...
        for n in (n for g in RG for n in range(*g)):cv2.imwrite(OUTF%n,frame(n))
        print('missing',len(set(miss)),sorted(set(miss))[:4]);sys.exit()
    q=subprocess.Popen([FF]+f'-v error -y -f rawvideo -pix_fmt bgr24 -s {W}x{H} -r {FPS} -i - -c:v libx264 -crf 15 -preset veryfast -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart'.split()+[OUTF],stdin=subprocess.PIPE);pv=None;D=[]
    for n in (n for g in RG for n in range(*g)):
        I=frame(n);q.stdin.write(I.tobytes());s=cv2.resize(I,(160,90)).astype(int);D.append(0 if pv is None else float(np.abs(s-pv).mean()));pv=s
    q.stdin.close();q.wait();D=np.array(D);J_=np.abs(np.diff(D));o=np.argsort(-J_)[:12];print('missing',len(set(miss)),sorted(set(miss))[:4]);print('jumps',[(round((RG[0][0]+int(k)+1)/FPS,2),round(float(J_[k]),1)) for k in o])
