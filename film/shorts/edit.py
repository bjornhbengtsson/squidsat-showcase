"""Finish a short: upscale the rendered frames to 1080x1920, draw titles or the radio signal, encode, add music.
    python3 edit.py NAME FRAMES_DIR OUT.mp4 [music.wav] [--still f1 f2 ...]"""
import sys,os,json,subprocess,numpy as np,cv2,cairocffi as cairo
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','scene'));import titles as T
A=sys.argv[1:];ST=[int(x) for x in A[A.index('--still')+1:]] if '--still' in A else None;A=A[:A.index('--still')] if ST else A
NM,D,OUT=A[:3];WAV=A[3] if len(A)>3 else None;W,H=1080,1920;GOLD=(1,.80,.58);ez=lambda u:(lambda v:v*v*(3-2*v))(min(1.,max(0.,u)))
J=json.load(open(D+'/events.json')) if os.path.exists(D+'/events.json') else {};HE=json.load(open(D+'/hero.json')) if os.path.exists(D+'/hero.json') else {}
N=dict(build=527,hello=294,letgo=508,xray=510,four=606,power=542,unbuild=414,flip=450).get(NM) or round(J['end']*30)
def load(i):
    im=cv2.imread(f'{D}/{i:05d}.jpg');im=cv2.resize(im,(W,H),interpolation=cv2.INTER_LANCZOS4).astype(np.float32);b=cv2.GaussianBlur(im,(0,0),1.5);return np.clip(im+.45*(im-b),0,255)
def layer(fn):                                                        # premultiplied BGRA overlay
    b=np.zeros((H,W,4),np.uint8);s=cairo.ImageSurface.create_for_data(memoryview(b).cast('B'),cairo.FORMAT_ARGB32,W,H);k=cairo.Context(s);fn(k);s.flush();return b.astype(np.float32)
def over(im,l):return im*(1-l[...,3:]/255)+l[...,:3]
def font(k,f,w,z):k.select_font_face(f,cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD if w else cairo.FONT_WEIGHT_NORMAL);k.set_font_size(z)
def text(k,x,y,s,f,w,z,rgb,a,u,mid=False):                            # written on from the left behind a soft edge
    font(k,f,w,z)
    if mid:x=(W-k.text_extents(s)[4])/2
    wd=k.text_extents(s)[4]+4;e=x+(wd+90)*u;g=cairo.LinearGradient(e-90,0,e,0);g.add_color_stop_rgba(0,*rgb,a);g.add_color_stop_rgba(1,*rgb,0);k.set_source(g);k.move_to(x,y);k.show_text(s)
X=72
def title(k,nm,u,a,hx,hy,full=True):                                  # u: seconds since it began; a: overall fade
    d=T.TXT[nm];st=lambda t0,d_=.6:ez((u-t0)/d_);y=330
    text(k,X-5,y,d[0],'Inter',1,132,(1,1,1),a,st(0,.8))
    L=[(d[1],78,46,1,'Inter',1,(1,1,1),.25)]
    if full:L+=[(d[2][0],138,34,.92,'Inter',0,(1,1,1),.45),(d[2][1],182,34,.92,'Inter',0,(1,1,1),.6),(d[3][0],240,27,.97,'DejaVu Sans Mono',0,GOLD,.8),(d[3][1],280,27,.97,'DejaVu Sans Mono',0,GOLD,.95)]
    ly=y+26;hx=min(W-60,max(X+60,hx*W));hy=max(ly+30,hy*H);yb=ly
    for s,dy,z,al,f,w,rgb,t0 in L:text(k,X,y+dy+18,s,f,w,z,rgb,a*al,st(t0))
    # the line: out under the name to the margin side of the hero part, then down to it
    drop=hy-ly;P=[(X,ly),(W-70,ly),(W-70,min(hy-abs(W-70-hx),hy)),(hx,hy)]
    if P[2][1]<ly+10:P[2]=(W-70,ly+10)
    seg=[np.hypot(P[i+1][0]-P[i][0],P[i+1][1]-P[i][1]) for i in range(len(P)-1)];rem=sum(seg)*st(.1,1.1);k.set_source_rgba(*GOLD,.9*a);k.set_line_width(2.4);k.set_line_join(cairo.LINE_JOIN_ROUND);k.move_to(*P[0])
    for i,l in enumerate(seg):
        if rem<=0:break
        v=min(1,rem/max(l,1e-6));k.line_to(P[i][0]+(P[i+1][0]-P[i][0])*v,P[i][1]+(P[i+1][1]-P[i][1])*v);rem-=l
    k.stroke();q=st(1.0,.3)
    if q>0:k.set_source_rgba(*GOLD,a*q);k.arc(hx,hy,6*q,0,7);k.fill()
def shade(im,a,full):                                                 # quiet the picture behind the words
    y=np.arange(H,dtype=np.float32);b=800 if full else 520;m=np.clip((b-y)/200,0,1);m=m*m*(3-2*m);return im*(1-(.76 if full else .62)*a*m)[:,None,None]
SG=json.load(open(D+'/signal.json')) if NM=='hello' else None
def hello(im,i):
    q=np.array(SG[str(i)],np.float32);q=np.stack([q[...,0]*W,(1-q[...,1])*H],-1)      # 9 strands x 61 points
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(q[0],axis=0).T))];s=d/d[-1];kk=np.linspace(0,1,160);S=np.stack([np.stack([np.interp(kk,s,c[:,j]) for j in(0,1)],-1) for c in q])
    lay=np.zeros((H//2,W//2,3),np.float32);t=i/30
    y=np.linspace(0,1,H,dtype=np.float32);m=np.clip((y-.50)/.22,0,1);m=m*m*(3-2*m);im=im/255;L=im.mean(2,keepdims=True)                    # dusk: the Earth falls quiet below the bright limb
    im=255*np.power(im,1+.55*m[:,None,None])*(1-.50*m[:,None,None])
    def strand(j,head,L,col,amp,wd):
        for n in range(0,159 if amp>0 else 0):
            u=(kk[n]+kk[n+1])/2;x=(head-u)/L
            if x<-.12 or x>4:continue
            g=(np.exp(-x*1.6) if x>0 else np.exp(-(x/.05)**2))*amp*(.35+.65*min(1,u*6))
            if g>.004:cv2.line(tmp,tuple(int(v*8) for v in S[j,n]*.5),tuple(int(v*8) for v in S[j,n+1]*.5),tuple(float(c*g) for c in col),wd,cv2.LINE_AA,3)
    def ring(at,age,col,sc):
        if 0<=age<1.6:
            v=age/1.6;r=(10+120*ez(v)**.8)*sc;g=(1-v)**1.5*.8;cv2.ellipse(tmp,tuple(int(z*4) for z in at*.5*2),(int(r*8*.5),int(r*8*.5*.42)),0,0,360,tuple(float(c*g) for c in col),2,cv2.LINE_AA,3)
    tmp=lay;a=(i-93)/57.                                              # down: about 1.9 s
    if 0<=a<=1.7:
        for j in range(9):
            w=j/8;col=np.array((90+70*w,140-20*w,255))*(1 if j==0 else .42);strand(j,ez(a)*1.0 if a<=1 else 1+(a-1)*1.2,.20,col,(1. if j==0 else .6)*min(1,a*8)*(1 if a<1 else max(0,1-(a-1)/.5)),4 if j==0 else 2)
    ring(S[0,-1],(i-150)/30,(120,170,255),1.);b=(i-183)/57.                                       # back: one thin violet to blue pulse
    if 0<=b<=1.5:
        S=S[:,::-1];col=np.array((255,150,150+60*(1-min(1,b))));strand(0,ez(b) if b<=1 else 1+(b-1)*1.2,.16,col,1.*min(1,b*8)*(1 if b<1 else max(0,1-(b-1)/.4)),3);S=S[:,::-1]
    ring(S[0,0],(i-240)/30,(255,170,170),.55)
    big=cv2.resize(lay,(W,H),interpolation=cv2.INTER_LINEAR);g1=cv2.GaussianBlur(lay,(0,0),4);g2=cv2.GaussianBlur(lay,(0,0),14);gl=cv2.resize(g1*2.4+g2*4.5,(W,H),interpolation=cv2.INTER_LINEAR)
    im=255-(255-im)*(1-np.clip(big/255*.95,0,1))*(1-np.clip(gl/255*.8,0,1))
    c=[('Hello, Earth.',100,168,GOLD),('Hello, SquidSat.',190,286,(.78,.76,1))]
    for s,i0,i1,rgb in c:
        v=ez((i-i0)/24)*ez((i1-i)/18)
        if v>0:im=over(im,layer(lambda k:text(k,0,330,s,'Inter',0,50,rgb,.92*v,ez((i-i0)/30),True)))
    f=ez(i/12)*ez((N-1-i)/14);return im*f
LG=cv2.imread(os.path.join(os.path.dirname(os.path.abspath(__file__)),'sdsl_logo.png'),0)[:790]    # traced from the battery board's own silkscreen
def logo(im,a,w=160,bottom=1650):                                     # above the strip where Instagram puts the caption
    if a<=0:return im
    h=round(LG.shape[0]*w/LG.shape[1]);x=(W-w)//2;m=cv2.resize(LG,(w,h),interpolation=cv2.INTER_AREA).astype(np.float32)[...,None]/255*a*.96;im=im.copy();q=im[bottom-h:bottom,x:x+w];im[bottom-h:bottom,x:x+w]=q*(1-m)+255*m;return im
def lift(im,e,z=.07,up=124,mir=True):                                                       # ease the satellite up and back so the logo has room; sky fills in around it
    if e<=0:return im
    s=1-z*e;y=((np.arange(H)-(580-up*e))/s+580).astype(np.float32);x=((np.arange(W)-W/2)/s+W/2).astype(np.float32);ok=((x>=0)&(x<=W-1)).astype(np.float32)[None,:,None] if not mir else 1.;x=np.abs(x);x=np.where(x>W-1,2*(W-1)-x,x);y=np.abs(y);y=np.where(y>H-1,np.abs(y-H+1-0.) %540,y).astype(np.float32)
    X_,Y_=np.meshgrid(x.astype(np.float32),y);return cv2.remap(im,X_,Y_,cv2.INTER_CUBIC).clip(0,255)*ok
def raw(p):return cv2.imread(p).astype(np.float32)
def sharp(p):
    im=cv2.resize(cv2.imread(p),(W,H),interpolation=cv2.INTER_LANCZOS4).astype(np.float32);b=cv2.GaussianBlur(im,(0,0),1.5);return np.clip(im+.45*(im-b),0,255)
def end(im,i,i0,i1,y=330,lb=1650,sh=.5):                              # the closing card: name, lab, mark
    a=ez((i-i0)/16)*ez((i1-i)/12)
    if a<=0:return im
    if sh:im=shade(im,sh*a,False)
    im=over(im,layer(lambda k:(text(k,0,y,'SquidSat','Inter',1,118,(1,1,1),a,ez((i-i0)/24),True),text(k,0,y+66,'Sun Devil Satellite Laboratory','Inter',0,42,GOLD,a,ez((i-i0-12)/24),True))));return logo(im,ez((i-i0-18)/20)*ez((i1-i)/12),bottom=lb)
SC=json.load(open(D+'/scan.json')) if os.path.exists(D+'/scan.json') else None
def xray(i):
    if i>=400:return sharp(f'{D}_hold/s{i:05d}.jpg')
    q=SC[str(i)];g,so=f'{D}/g{i:05d}.jpg',f'{D}/s{i:05d}.jpg'
    if not q['on']:return sharp(g if os.path.exists(g) and not os.path.exists(so) else so if i<100 or i>330 else g)
    P=np.array(q['ring'],np.float32)*[W,H];x=np.arange(W,dtype=np.float32);env=np.full(W,-1e9,np.float32);bk=np.full(W,1e9,np.float32)
    for a,b in zip(P,np.roll(P,-1,0)):
        if a[0]>b[0]:a,b=b,a
        m=(x>=a[0])&(x<=b[0]);y=a[1]+(b[1]-a[1])*(x-a[0])/max(b[0]-a[0],1e-3);env[m]=np.maximum(env[m],y[m]);bk[m]=np.minimum(bk[m],y[m])
    l,r=P[P[:,0].argmin()],P[P[:,0].argmax()];env[x<=l[0]+.5]=l[1];env[x>=r[0]-.5]=r[1]
    y=np.arange(H,dtype=np.float32)[:,None];m=np.clip((env[None]-y)/3+.5,0,1)[...,None];m=np.maximum(m,max(ez((i/30-4.35)/.42) if i<240 else 0,1-ez((i/30-11.23)/.42) if i>240 else 0));im=sharp(g)*m+sharp(so)*(1-m)                   # glass above the line, solid below
    t=i/30;f=ez((t-2.4)/.25)*ez((4.8-t)/.25) if t<8 else ez((t-11.2)/.25)*ez((12.8-t)/.25)
    body=np.exp(-np.maximum(0,np.maximum(l[0]-x,x-r[0]))/150)[None];d=np.abs(y-env[None]);core=np.exp(-(d/2.6)**2)*body;halo=np.exp(-d/26)*.42*body+np.exp(-d/90)*.12*body;up_=np.exp(-np.maximum(0,env[None]-y)/70)*(y<env[None])*.16*((x>l[0])&(x<r[0]))[None]
    L=(core[...,None]*np.array([215,238,255])+(halo+up_)[...,None]*np.array([96,166,255]))*f;return 255-(255-im)*(1-np.clip(L/255,0,1))
def unb(i):                                                            # one fixed reframing, so there is room under the satellite from start to finish
    im=sharp(f'{D}/{i:05d}.jpg' if i<330 else f'{D}_hold/{i:05d}.jpg');s=.93;return cv2.warpAffine(im,np.float32([[s,0,W/2*(1-s)],[0,s,482-580*s]]),(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT).clip(0,255)
OR=('luminosity','peec','ndant','next');TK=('LUM','PEEC','NDANT','NEXT')
def ptitle(k,nm,u,a,hx,hy):
    d=T.TXT[nm];sv=T.TXT[nm];T.TXT[nm]=(d[0],d[1],d[2],('',''));title(k,nm,u,a,hx,hy);T.TXT[nm]=sv
def four(i):
    j=min(4,i//128);x=i-128*j
    def shot(j,i):
        if j==4:
            v=min(382.99,316+(i-504)*.66);q=int(v);P=os.path.dirname(os.path.abspath(D))+'/xray/g%05d.jpg';return lift(sharp(P%q)*(1-v+q)+sharp(P%(q+1))*(v-q),1.,.17,60,False)
        im=sharp(f'{D}/{OR[j]}_{i:05d}.jpg');u=(i-128*j)/30-.42;a=ez((i-128*j-10)/14)*ez((128*(j+1)-6-i)/12)
        if u>0 and a>0:h=HE[f'{OR[j]}_{i}'];im=shade(im,a*.8,True);im=over(im,layer(lambda k:ptitle(k,TK[j],u*1.35,a,*h)))
        return im
    if x<8 and j>0:u=ez((x+8)/16);im=shot(j-1,i)*(1-u)+shot(j,i)*u
    elif x>=120 and j<4:u=ez((x-120)/16);im=shot(j,i)*(1-u)+shot(j+1,i)*u
    else:im=shot(j,i)
    return end(im,i,524,600,y=308,lb=1662)*ez((i+4)/12)*ez((605-i)/10)
_r=np.random.default_rng(12);SX,SY,SB,SS=_r.uniform(-60,W+60,620),_r.uniform(-20,H+20,620),_r.pareto(1.35,620).clip(0,9)/9*200+48,_r.uniform(.85,1.4,620);SCL=np.array([(255,238,225),(255,250,245),(225,238,255)],np.float32)[_r.integers(0,3,620)]
def stars(i):                                                         # still points of light, drifting very slowly, no twinkle
    im=np.zeros((H,W,3),np.float32);dx=(i-350)*.10
    for x,y,b,s,c in zip(SX+dx,SY-dx*.35,SB,SS,SCL):
        x0,y0=int(x),int(y)
        if not(5<x0<W-6 and 5<y0<H-6):continue
        g=np.arange(-5,6);k=np.exp(-((g[None]-(x-x0))**2+(g[:,None]-(y-y0))**2)/(2*(s*(1+.5*b/237))**2));im[y0-5:y0+6,x0-5:x0+6]+=k[...,None]*b*c/255
    return im.clip(0,255)
def letgo(i):
    im=np.zeros((H,W,3),np.float32)
    def foot(j):                                                      # j may be negative: the seconds of quiet before the opening
        f=raw(f'{D}/{45+j:05d}.jpg');h=f.shape[0];y=np.arange(h,dtype=np.float32);m=np.clip(y/110,0,1)*np.clip((h-1-y)/110,0,1);m=m*m*(3-2*m);o=np.zeros((H,W,3),np.float32);o[300:300+h]=f*m[:,None,None];return o
    if i<376:im=foot(i)
    if i>330:im=im+stars(i)*ez((i-335)/55)
    im=end(im,i,374,482,y=930,lb=1190,sh=0)
    if i>=472:u=ez((i-472)/36);im=im*(1-u)+foot(i-508)*u              # and the loop carries on from here
    return im
def flip(i):
    p=f'{D}/{i:05d}.jpg'
    if not os.path.exists(p):p=f'{D}/{i-i%2:05d}.jpg'                 # the rough cut has every other frame
    im=sharp(p)
    def line(i0,i1,L):
        nonlocal im;a=ez((i-i0)/14)*ez((i1-i)/12)
        if a>0:im=over(im,layer(lambda k:[text(k,0,y,s,'Inter',b,z,c,a*q,ez((i-i0-d)/22),True) for y,s,b,z,c,q,d in L]))
    line(8,104,[(236,'Nothing is touching',1,66,(1,1,1),1,0),(312,'this satellite.',1,66,(1,1,1),1,8)])
    line(306,432,[(236,'This is why satellites',1,62,(1,1,1),1,0),(308,'need attitude control.',1,62,(1,1,1),1,8)])
    line(122,290,[(268,'Simulated in zero gravity, two of four panels open',0,34,GOLD,.9,0)])
    return logo(im,ez((i-330)/20)*ez((432-i)/12),w=130,bottom=1752)
def frame(i):
    if NM=='flip':return flip(i)
    if NM=='letgo':return letgo(i)
    if NM=='xray':return end(lift(xray(i),ez((i-384)/44)*(1-ez((i-478)/32)),.17,60),i,398,494,y=308,lb=1662,sh=.3)
    if NM=='unbuild':return end(unb(i),i,322,408,y=310,lb=1668,sh=.3)
    if NM=='four':return four(i)
    if NM=='power':                                                    # slide the frame up a little for the logo, and quiet the rings where they pass behind the name
        im=sharp(f'{D}/{i:05d}.jpg');im=cv2.warpAffine(im,np.float32([[1,0,0],[0,1,-112*ez((i-372)/70)]]),(W,H),flags=cv2.INTER_CUBIC).clip(0,255);a=ez((i-406)/22)*ez((534-i)/14);y=np.arange(H,dtype=np.float32);m=np.clip((500-y)/120,0,1);m=m*m*(3-2*m);im=im*(1-.93*a*m)[:,None,None]
        return end(im,i,418,528,y=280,lb=1690,sh=0)*ez((542-i)/12)
    if NM=='build':
        im=lift(load(i),ez((i-384)/70));n=15;u=(i-(N-n)+1)/(n+1)       # the last half second dissolves into the opening frames, which the loop then continues from
        a=ez((i-395)/20)*ez((N-n-2-i)/12)
        if a>0:im=shade(im,.5*a,False);im=over(im,layer(lambda k:(text(k,0,330,'SquidSat','Inter',1,118,(1,1,1),a,ez((i-395)/26),True),text(k,0,396,'Sun Devil Satellite Laboratory','Inter',0,42,GOLD,a,ez((i-417)/24),True))))
        b=ez((i-426)/24)*ez((N-n-2-i)/12);return logo(im,b)*(1-ez(u))+load(i-(N-n))*ez(u) if u>0 else logo(im,b)
    if NM=='hello':return hello(load(i),i)
    im=load(i);t=i/30;h=HE.get(str(i),[.5,.5])
    if NM=='ALL':
        c=int(t//4)
        if c<5:
            u=t-(c*4+1.9);a=ez(u/.15)*ez((c*4+4.05-t)/.3)
            if u>0 and a>0:im=shade(im,.7*a,False);im=over(im,layer(lambda k:title(k,['BATT','EPS05','OBC2','CONN','DANT'][c],u*1.5,a,*h,full=False)))
        else:
            u=t-21.6;a=ez(u/.3)*ez((23.6-t)/.3)
            if a>0:im=shade(im,.6*a,False);im=over(im,layer(lambda k:(text(k,0,330,'SquidSat','Inter',1,118,(1,1,1),a,ez(u/.8),True),text(k,0,396,'Sun Devil Satellite Laboratory','Inter',0,42,GOLD,a,ez((u-.3)/.8),True))))
        return im
    u=t-J['go']-.05;a=ez((J['end']-.45-t)/.5)
    if u>0 and a>0:im=shade(im,a*ez(u/.8),True);im=over(im,layer(lambda k:title(k,NM,u,a,*h)))
    return im
if ST:
    R=[cv2.resize(np.clip(frame(i),0,255).astype(np.uint8),(432,768),interpolation=cv2.INTER_AREA) for i in ST];cv2.imwrite(OUT,np.hstack(R));sys.exit()
tmp=OUT[:-4]+'.part.mp4';c=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-']+(['-i',WAV] if WAV else [])+['-c:v','libx264','-crf','17','-preset','medium','-pix_fmt','yuv420p','-vf','scale=out_color_matrix=bt709:out_range=tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-maxrate','20M','-bufsize','40M']+(['-c:a','aac','-b:a','320k','-ar','48000'] if WAV else [])+['-movflags','+faststart',tmp]
p=subprocess.Popen(c,stdin=subprocess.PIPE);g=np.random.default_rng(3)
for i in range(15 if NM=='build' else 0,N):                              # build: the opening half second already played inside the closing dissolve
    f=frame(i);f=f+g.normal(0,1.1,(H,W,1)).astype(np.float32);p.stdin.write(np.clip(f+.5,0,255).astype(np.uint8).tobytes())    # a breath of grain keeps dark gradients from banding
p.stdin.close();assert p.wait()==0;os.replace(tmp,OUT);print('wrote',OUT,N)
