# Physics of the deployment, integrated instead of hand-animated. Writes deploy.npz for ending.py.   python3 deploy_physics.py
# From the team's documents: antennas are 17.3 cm nitinol wires held by burn wire; panels have dual torsion springs (1.26 N m at release), hardstops at
# 157 deg with a silicone stopper, and a wrap-spring clutch that stops them swinging back. Assumed: 1 mm wire, panel mass, damping, a few ms between releases.
import numpy as np
from scipy.integrate import solve_ivp
SLOWA,SLOW=2.,3.                                                      # antennas play at half speed and panels at a third, or they would be over in a few frames
# ---- antenna: chain of links with bending stiffness, clamped at the board, released from its coil
L,d,E,rho=.173,.001,60e9,6450.;n=22;h=L/n;EI=E*np.pi*d**4/64;m=rho*np.pi*d*d/4*h
f1=3.516/2/np.pi*np.sqrt(EI/(rho*np.pi*d*d/4))/L**2;zeta=.03;print(f'antenna: first bending mode {f1:.1f} Hz, mass {1e3*m*n:.2f} g')
ii=np.arange(n);Mx=np.minimum.outer(n-ii,n-ii).astype(float);Mx=(n-np.maximum.outer(ii,ii)).astype(float)-.5*np.eye(n)*0
K=np.zeros((n,n))
for i in range(n):
    k=EI/h*(2 if i==0 else 1);K[i,i]+=k
    if i:K[i-1,i-1]+=k;K[i,i-1]-=k;K[i-1,i]-=k
beta=2*zeta/(2*np.pi*f1)                                              # stiffness-proportional damping
def fa(t,y):
    th,w=y[:n],y[n:];D=th[:,None]-th[None];A=m*h*h*Mx*np.cos(D)+np.eye(n)*m*h*h*.08;b=-m*h*h*(Mx*np.sin(D))@(w*w)-K@th-beta*(K@w)-2e-7*w
    return np.r_[w,np.linalg.solve(A,b)]
turn=2*np.pi*1.55                                                     # about a turn and a half in the stowed coil
th0=turn*(np.arange(n)+.5)/n;TE=5.;ta=np.arange(0,TE,1/480)
s=solve_ivp(fa,(0,TE),np.r_[th0,np.zeros(n)],method='BDF',t_eval=ta,rtol=1e-4,atol=1e-5);th=s.y[:n].T;tip=np.array([[np.cos(t_).sum(),np.sin(t_).sum()] for t_ in th])*h;ang=np.degrees(np.arctan2(tip[:,1],tip[:,0]))
i0=np.argmax(tip[:,0]>.95*L);print('antenna straight after',round(ta[i0],3),'s; tip angle peaks after',[round(float(abs(ang[(ta>a)&(ta<a+.15)]).max()),1) for a in(.1,.3,.6,1,2,3,4.5)])
# ---- panel hinge: spring torque easing off as it unwinds, viscous drag from the dampener, soft stop
mp,Lp,wid=.125,.32,.083;Ih=mp*Lp**2/3;qe=np.radians(157);q0=0.
def hinge(delay):
    f=lambda t,y:[y[1],0 if t<delay else (1.26*(1-.35*y[0]/qe)-.019*y[1])/Ih]
    e=lambda t,y:y[0]-qe
    e.terminal=True;r=solve_ivp(f,(0,3),[0,0],events=e,max_step=.001,dense_output=True);tc,vc=r.t[-1],r.y[1,-1]
    fp=.1615*.0016/Lp**2*np.sqrt(22e9/2600.);w=2*np.pi*fp;A=min(np.radians(3.2),vc/w*.12)                  # clutch holds the hinge: what is left is the board flexing
    q=lambda t:np.where(t<tc,r.sol(np.minimum(t,tc))[0],qe+A*np.exp(-.045*w*(t-tc))*np.sin(w*(t-tc)));return q,tc,vc,fp
dl=[0,.012,.005,.019];H=[hinge(x) for x in dl];print('panels: hit the stop after',[round(float(x[1]),3) for x in H],'s, flex mode',round(float(H[0][3]),1),'Hz')
# ---- body: no outside forces, so total momentum stays what it was. Solve the body's velocity from the panels' motion at each step
mb=4.0;c_=.05;Ib=np.diag([mb*(.1**2+.34**2)/12]*2+[mb*(.1**2+.1**2)/12]);dirs=[np.array([1.,0,0]),np.array([0,1.,0]),np.array([-1.,0,0]),np.array([0,-1.,0])]
hz=-.165;Ip0=mp*Lp**2/12;sk=lambda v:np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]])
def parts(t):
    P=[]
    for o,(q,*_) in zip(dirs,H):
        a=float(q(np.array(t)));b=float(q(np.array(t+1e-5)));dq=(b-a)/1e-5;ax=np.cross([0,0,1.],o);u=np.cos(a)*np.array([0,0,1.])+np.sin(a)*o;r=o*.052+np.array([0,0,hz])+u*Lp/2
        du=dq*(-np.sin(a)*np.array([0,0,1.])+np.cos(a)*o);n_=np.cross(ax,u);J=mp*Lp**2/12*(np.eye(3)-np.outer(u,u))+mp*wid**2/12*(np.eye(3)-np.outer(ax,ax));P.append((r,du*Lp/2,J,ax*dq))
    return P
def body(t,Hb):                                                      # body frame: angular velocity, and offset of the body from the common centre of mass
    P=parts(t);M=mb+4*mp;c=sum(mp*r for r,*_ in P)/M;vc=sum(mp*v for _,v,*_ in P)/M;I=Ib+mb*(c@c*np.eye(3)-np.outer(c,c));h_=np.cross(-c,-vc)*mb
    for r,v,J,w in P:q=r-c;I=I+J+mp*(q@q*np.eye(3)-np.outer(q,q));h_=h_+mp*np.cross(q,v-vc)+J@w
    return np.linalg.solve(I,Hb-h_),-c,I
from scipy.spatial.transform import Rotation as R
t0,w0=8.,np.radians(4.)*np.array([.80,.50,.33])                       # tumble left over from the release, rad/s, before the panels go
Hb=body(0.,np.zeros(3))[2]@w0
def run(T,dt,Rm,Hw,start,rate):                                       # attitude by small steps; Hw is fixed in space
    out=[]
    for k in range(int(T/dt)):
        t=start+k*dt*rate;w,c,_=body(t,Rm.inv().apply(Hw));out.append((k*dt,*Rm.as_quat(),*c));Rm=Rm*R.from_rotvec(w*dt)
    return np.array(out),Rm
fine=2.4;Rm=R.identity();Hw=Rm.apply(Hb)
back,_=run(20,.02,Rm,-Hw,0,0)                                          # the time before, run backwards
# half speed only for the release itself: momentum per film second stays right for the slow tumble because the panels' own rates are scaled too
def run2(T,dt,Rm):
    out=[]
    for k in range(int(T/dt)):
        t=k*dt/SLOW;w1,c,_=body(t,np.zeros(3));I=body(t,np.zeros(3))[2];w=np.linalg.solve(I,Rm.inv().apply(Hw))+w1/SLOW;out.append((k*dt,*Rm.as_quat(),*c));Rm=Rm*R.from_rotvec(w*dt)
    return np.array(out)
fwd=run2(80,.005,Rm);back[:,0]*=-1;A=np.r_[back[:0:-1],fwd]
w_=lambda a,b:np.degrees((R.from_quat(A[b,1:5])*R.from_quat(A[a,1:5]).inv()).magnitude()/(A[b,0]-A[a,0]))
i=np.searchsorted(A[:,0],[-2,-1.8,3,3.2]);print('tumble before',round(w_(i[0],i[1]),2),'after',round(w_(i[2],i[3]),2),'deg/s; body kicks',np.round(100*(A[np.searchsorted(A[:,0],3),5:]-A[np.searchsorted(A[:,0],-1),5:]),2),'cm')
q=np.array([[float(x[0](np.array(max(0,t)/SLOW))) for x in H] for t in np.arange(0,8,.005)])/qe
np.savez_compressed('deploy.npz',att=A.astype(np.float32),panel=q.astype(np.float32),ant=th[::2].astype(np.float32),slow=np.array([SLOWA,SLOW]))
