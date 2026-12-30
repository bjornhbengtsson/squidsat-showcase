"""Torque-free tumble of SquidSat with two opposite panels open and two still stowed. Writes flip.npz for flip.py.   python3 flip_physics.py
Euler's equations, no forces, no torques. From the team's documents: 4.80 kg (the mass limit in the design review), 10 x 10 x 34 cm body, hinge stop
at 157 deg. Assumed: 125 g per panel and mass spread evenly through the body.
The spin starts about the middle axis with a slight wobble. Its size and the spin rate are chosen so that the attitude after two flips is exactly the
starting attitude: the motion then repeats for ever, and so does the video."""
import numpy as np
from scipy.spatial.transform import Rotation as R
from scipy.optimize import brentq
import os
HERE_=os.path.dirname(os.path.abspath(__file__))
LOOP=15.
mp,Lp,wid=.125,.32,.083;mb=4.80-4*mp;hz=-.153;P=[];q=np.radians(157)
for o,a in(((1,0,0),q),((-1,0,0),q),((0,1,0),0.),((0,-1,0),0.)):
    o=np.array(o,float);u=np.cos(a)*np.array([0,0,1.])+np.sin(a)*o;w=np.cross([0,0,1.],o)
    for s in(np.arange(60)+.5)/60*Lp:
        for v in(np.arange(15)+.5)/15*wid-wid/2:P.append(o*.052+np.array([0,0,hz])+u*s+w*v)
P=np.array(P);m=4*mp/len(P);c=P.sum(0)*m/(mb+4*mp);Q=P-c;I=np.diag([mb*(.1**2+.34**2)/12]*2+[mb*(.1**2+.1**2)/12])+mb*(c@c*np.eye(3)-np.outer(c,c))+m*((Q**2).sum()*np.eye(3)-Q.T@Q);J=np.diag(I);o=np.argsort(J)
print('centre of mass',c.round(4),'moments of inertia, kg m2',J.round(4),'least/middle/most:',''.join('xyz'[k] for k in o))
def deriv(w):return np.array([(J[1]-J[2])*w[1]*w[2],(J[2]-J[0])*w[2]*w[0],(J[0]-J[1])*w[0]*w[1]])/J
def step(w,A,h):
    k1=deriv(w);k2=deriv(w+h/2*k1);k3=deriv(w+h/2*k2);k4=deriv(w+h*k3);wm=w+h/2*k2;w2=w+h/6*(k1+2*k2+2*k3+k4);return w2,A*R.from_rotvec((w+4*wm+w2)/6*h)
def cycle(e,h=.0008):                                                # unit momentum. One full cycle is two flips; returns its length and the turn left over about the momentum
    w=np.zeros(3);w[o[1]]=1.;w[o[2]]=e;w/=np.linalg.norm(J*w);A=R.identity();L=J*w;t=0.;n=0;W=[w];AA=[A.as_quat()]
    while True:
        w1,A1=step(w,A,h);t+=h
        if w[o[0]]*w1[o[0]]<0 and t>50*h:                            # the wobble passes through zero once per flip
            n+=1
            if n==2:
                f=w[o[0]]/(w[o[0]]-w1[o[0]]);w2,A2=step(w,A,f*h);p=np.cross(L,[.3,.5,.8]);r=A2.apply(p);return t-h+f*h,np.arctan2(np.cross(p,r)@L,p@r),np.array(W),np.array(AA),A2
        w,A=w1,A1;W.append(w);AA.append(A.as_quat())
if __name__=='__main__':
    es=np.geomspace(.006,.03,14);v=np.array([cycle(e,.002)[1] for e in es]);k=[i for i in range(len(es)-1) if v[i]*v[i+1]<0 and abs(v[i]-v[i+1])<np.pi];print('closing candidates',[round(float(es[i]),4) for i in k])
    i=k[-1] if len(k)==1 else min(k,key=lambda i:abs(np.log(es[i]/.0125)));e=brentq(lambda e:cycle(e)[1],es[i],es[i+1],xtol=1e-10);T,a,W,AA,Af=cycle(e);sc=T/LOOP
    N=int(LOOP*240);t=np.arange(N)/240*sc;from scipy.spatial.transform import Slerp
    g=np.arange(len(AA))*.0008;g2=np.r_[g,T];Q_=R.from_quat(np.r_[AA,[Af.as_quat()]]);att=Slerp(g2,Q_)(t);w=np.array([np.interp(t,g,W[:,j]) for j in range(3)]).T*sc
    H=att.apply(w*J);E=.5*(w*w*J).sum(1);print('wobble',e,'closing error deg',np.degrees(Af.magnitude()),'momentum drift',np.abs(H-H[0]).max()/np.linalg.norm(H[0]),'energy drift',np.ptp(E)/E.mean(),'spin',np.degrees(np.linalg.norm(w[0])),'deg/s, one turn',2*np.pi/np.linalg.norm(w[0]),'s')
    m_=w[:,o[1]];x=np.where(np.diff(np.sign(m_)))[0]/240;print('flips at',x);np.savez(HERE_+'/flip.npz',quat=att.as_quat(),L=H[0]/np.linalg.norm(H[0]),com=c,J=J,flips=x,fps=240,w=w)
