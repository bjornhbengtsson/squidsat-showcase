import numpy as np
FPS=30;W,H=1280,720
def ss(a,b,x):
    x=np.clip((x-a)/(b-a),0,1);return x*x*x*(x*(6*x-15)+10)
_t=np.arange(0,20,1/FPS)
_r=8-5.4*ss(3.0,6.2,_t)          # source frames per second: real speed easing into slow motion
_s=43+np.concatenate([[0],np.cumsum(_r)[:-1]/FPS])
def src(t): return np.interp(t,_t,_s)
def tsrc(s): return float(np.interp(s,_s,_t))
Z0=W/700
def zoom(t): return Z0*np.exp(np.log(6.6/Z0)*ss(2.0,8.6,t))
