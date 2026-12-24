# Joins every section into the 140 s film at 1280x720, 30 fps, with titles. python3 cut.py out.mp4 [first last]
import cv2,json,os,sys,glob,subprocess,numpy as np
sys.path.insert(0,'/home/claude/repo/squidsat-showcase/film/scene');OUTF=sys.argv[1];rng=[int(x) for x in sys.argv[2:4]] or [0,4200];sys.argv=['x','--look=milky']
import titles as TT
F='/home/claude/full/';W,H=1280,720
sm=lambda x:(lambda x:x*x*(3-2*x))(min(max(x,0),1))
def up(i):
    i=cv2.resize(i,(W,H),interpolation=cv2.INTER_LANCZOS4);return cv2.addWeighted(i,1.18,cv2.GaussianBlur(i,(0,0),1.3),-.18,0)
last={}
def rd(p,k):
    i=cv2.imread(p) if os.path.exists(p) else None
    if i is None:miss.append(p);return last.get(k,np.zeros((H,W,3),np.uint8))
    last[k]=i if i.shape[:2]==(H,W) else up(i);return last[k]
miss=[];J={}
for f in sorted(glob.glob(F+'labels*.json'),key=os.path.getmtime):J.update(json.load(open(f)))
BO=dict(BATT=(5.0,7.6),EPS05=(10.4,12.6),OBC2=(15.4,17.6),CONN=(20.4,22.6),DANT=(25.4,27.6));TY={}
for nm,(b,e) in BO.items():
    v=[J[str(n)][2] for n in range(round((b+.3)*30),round((e-.4)*30)) if str(n) in J];TY[nm]=min(max(float(np.median(v))*720,120),524) if v else 300
SCI=dict(luminosity=('LUM',.655,.43,False,112),peec=('PEEC',.385,.46,True,None),ndant=('NDANT',.455,.46,True,None),next=('NEXT',.55,.46,True,None))
def reveal(img,ov,a,p):                     # fade by a, written on from the left by p
    if a<=0:return img
    x=np.arange(W,dtype=np.float32)/W;m=np.clip((p*1.15-x)/.12,0,1);m=(m*m*(3-2*m)*a)[None,:,None];return (img*(1-m)+ov*m).astype(np.uint8)
def sci(sh,n):
    I=rd(F+f's/{sh}_{n:05d}.jpg',sh)
    if sh in SCI:
        k,ex,cy,dim,ty=SCI[sh];t=n/30-dict(luminosity=87.5,peec=94.5,ndant=101,next=107)[sh];L=dict(luminosity=7,peec=6.5,ndant=6,next=6)[sh];a=sm((t-.5)/.4)*(1-sm((t-L+.7)/.45));p=sm((t-.5)/1.1)
        if a>0:I=reveal(I,TT.draw(I,k,ex,cy,ex,dim=dim,ty=ty),a,p)
    return I
CUTS=[('open',87.5),('luminosity',94.5),('peec',101.),('ndant',107.),('next',113.),('home',999.)]
def science(n):
    t=n/30
    for i,(sh,b) in enumerate(CUTS):
        if t<b-.25:return sci(sh,n)
        if t<b+.25:k=sm((t-b+.25)/.5);return cv2.addWeighted(sci(sh,n),1-k,sci(CUTS[i+1][0],n),k,0)
def frame(n):
    t=n/30
    if t<45.02:
        I=rd(F+f'a/{n:05d}.jpg','a');L=J.get(str(n))
        if L:
            nm,cx,cy,ex,on=L;b,e=BO[nm];a=on if t>b+.5 else sm((t-b+.1)/.35);p=sm((t-b)/1.0);I=reveal(I,TT.draw(I,nm,cx,cy,ex,ty=TY[nm]),a,p)
        return I
    if t<46.6:return np.zeros((H,W,3),np.uint8)
    if n<1816:
        I=rd(f'/home/claude/full/r/f{n-1398:04d}.jpg','r')
        return cv2.convertScaleAbs(I,alpha=sm((t-46.6)/.5)) if t<47.1 else I
    if t<82.6:return rd(F+f'e/{n:05d}.jpg','e')
    if t<83.8:k=sm((t-82.6)/1.2);return cv2.addWeighted(rd(F+f'e/{n:05d}.jpg','e'),1-k,science(n),k,0)
    if t<115.3:return science(n)
    if t<116.5:k=sm((t-115.3)/1.2);return cv2.addWeighted(science(n),1-k,rd(F+f'e/{n:05d}.jpg','e'),k,0)
    return rd(F+f'e/{n:05d}.jpg','e')
if __name__=='__main__':
    q=subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s {W}x{H} -r 30 -i - -c:v libx264 -crf 15 -preset veryfast -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart'.split()+[OUTF],stdin=subprocess.PIPE);pv=None;D=[]
    for n in range(*rng):
        I=frame(n);q.stdin.write(I.tobytes());s=cv2.resize(I,(160,90)).astype(int);D.append(0 if pv is None else float(np.abs(s-pv).mean()));pv=s
    q.stdin.close();q.wait();D=np.array(D);J_=np.abs(np.diff(D));o=np.argsort(-J_)[:12];print('missing',len(set(miss)),sorted(set(miss))[:4]);print('jumps',[(round((rng[0]+int(k)+1)/30,2),round(float(J_[k]),1)) for k in o])
