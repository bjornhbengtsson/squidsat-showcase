# Procedural deep-space sky (equirectangular): faint Milky Way band, dust lanes, coloured stars. Original, not a photo.
import numpy as np,cv2
rng=np.random.default_rng(7);W,H=12288,6144;w,h=4096,2048
def sph(w,h):
    lo=(np.arange(w)+.5)/w*2*np.pi-np.pi;la=np.pi/2-(np.arange(h)+.5)/h*np.pi;lo,la=np.meshgrid(lo,la);return np.stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)],-1).astype(np.float32)
G=rng.random((64,64,64)).astype(np.float32)
def vn(P):
    i=np.floor(P).astype(int);f=P-i;f=f*f*(3-2*f);o=0
    for a in(0,1):
        for b in(0,1):
            for c in(0,1):o=o+G[(i[...,0]+a)&63,(i[...,1]+b)&63,(i[...,2]+c)&63]*(f[...,0] if a else 1-f[...,0])*(f[...,1] if b else 1-f[...,1])*(f[...,2] if c else 1-f[...,2])
    return o
def fbm(P,o=6):
    s=0;a=.5
    for k in range(o):s=s+a*vn(P*2**k+17.3*k);a*=.52
    return s
D=sph(w,h);core=np.array([.80,-.52,-.13]);core/=np.linalg.norm(core);z=np.array([0,0,1.]);u=z-(z@core)*core;u/=np.linalg.norm(u);sd=np.cross(core,z);sd/=np.linalg.norm(sd);n=.77*u+.64*sd
warp=(fbm(D*3+5)-.5)*.35;d=D@n+warp*.5;c=np.clip(D@core,0,1)
band=np.exp(-(d/(.13+.09*c**3))**2);rid=1-np.abs(2*fbm(D*9+31+.6*warp[...,None],8)-1);dust=np.clip(np.clip((fbm(D*6+31,8)-.47)*6,0,1)+np.clip((rid-.80)*4,0,.7),0,1)*np.exp(-((d-.012)/.085)**2);cl=np.clip(fbm(D*14+3,8)*2.0-.5,0,1.4)
lum=band*(.22+.95*c**4)*cl*(1-.88*dust);warm=np.clip(c**2*1.1*np.exp(-(d/.11)**2)+.15,0,1)[...,None]
col=(1-warm)*np.array([.46,.46,.78])+warm*np.array([1.,.66,.42]);img=lum[...,None]*col+(band*dust*.05)[...,None]*np.array([.55,.24,.30])
img+=np.clip(fbm(D*2+60)-.42,0,1)[...,None]*np.array([.05,.035,.12])+np.array([.0010,.0010,.0022])*8
big=cv2.resize((img*.045).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC);big=np.clip(big,0,4)
N=330000;v=rng.normal(size=(N,3));v/=np.linalg.norm(v,axis=1)[:,None];dd=np.abs(v@n);keep=rng.random(N)<.30+.70*np.exp(-(dd/.22)**2);v=v[keep]
m=rng.pareto(1.5,len(v))*.0075+.0045;m=np.minimum(m,.55);hue=rng.random(len(v));C=np.where(hue[:,None]<.45,[.66,.76,1.],np.where(hue[:,None]<.8,[1,1,1],[1,.80,.60]))
lo=np.arctan2(v[:,1],v[:,0]);la=np.arcsin(v[:,2]);x=((lo+np.pi)/(2*np.pi)*W).astype(int)%W;y=((np.pi/2-la)/np.pi*H).astype(int).clip(3,H-4);st=1/np.maximum(np.cos(la),.12)
for i in range(len(v)):
    r=.42+.95*min(m[i],1)**.7;R=int(np.ceil(r*2));Rx=int(np.ceil(R*st[i]));xs=np.arange(-Rx,Rx+1);ys=np.arange(-R,R+1);g=np.exp(-((xs/st[i])**2+ys[:,None]**2)/(r*r))*min(m[i]*1.5,1.6)
    yy=(y[i]+ys).clip(0,H-1);big[np.ix_(yy,(x[i]+xs)%W)]+=g[...,None]*C[i]
big=np.clip(big,0,1);s=np.where(big<=.0031308,big*12.92,1.055*big**(1/2.4)-.055);s=s[:,::-1]  # MIRROR: Blender's equirect longitude runs the other way
cv2.imwrite('sky.png',(s[...,::-1]*255+.5).astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,3])
