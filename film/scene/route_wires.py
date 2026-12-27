# Routes the harness through free space in the real CAD, so no wire passes through metal. Writes wires.json (satellite cm).
#   python3 route_wires.py        needs bpy, numpy, scipy, scikit-image
import sys,os,json,math,heapq;D=os.path.dirname(os.path.abspath(__file__));os.chdir(D);sys.path.insert(0,D);sys.argv=['film.py','--look','milky']
import numpy as np,bpy,film as M
from scipy import ndimage as nd
V=.125;LO=np.array([-5.6,-5.6,-16.]);N=(90,90,280)                                 # voxel grid
F=M.Film();F.pose(M.T['black']-1)
def pts(o):
    m=o.data;m.calc_loop_triangles();n=len(m.vertices)
    if o.type!='MESH' or not n:return np.zeros((0,3))
    c=np.empty(n*3,np.float32);m.vertices.foreach_get('co',c);c=c.reshape(-1,3);W=np.array(o.matrix_world);c=c@W[:3,:3].T+W[:3,3]
    t=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get('vertices',t);t=c[t.reshape(-1,3)]
    k=np.ceil(np.maximum.reduce([np.linalg.norm(t[:,1]-t[:,0],axis=1),np.linalg.norm(t[:,2]-t[:,0],axis=1),np.linalg.norm(t[:,2]-t[:,1],axis=1)])/(V*.6)).astype(int).clip(1,400);R=[c]
    for q in np.unique(k):
        a,b=np.meshgrid(np.arange(q+1),np.arange(q+1));s=a+b<=q;a=a[s]/q;b=b[s]/q;T=t[k==q]
        for i in range(0,len(T),20000):u=T[i:i+20000];R.append((u[:,None,0]*(1-a-b)[None,:,None]+u[:,None,1]*a[None,:,None]+u[:,None,2]*b[None,:,None]).reshape(-1,3).astype(np.float32))
    return np.concatenate(R)
def grid(objs):
    G=np.zeros(N,bool)
    for o in objs:
        if o.type!='MESH':continue
        i=np.round((pts(o)-LO)/V).astype(int);i=i[((i>=0)&(i<N)).all(1)];G[i[:,0],i[:,1],i[:,2]]=True
    return G
S={k:grid([o for o,_,_ in v]) for k,v in F.grp.items()}
S['boards']=grid([o for nm in F.b if nm!='DANT' for o in F.b[nm]['root'].children_recursive]);S['dant']=grid(F.b['DANT']['root'].children_recursive)
from skimage.graph import MCP_Geometric
V=.125;LO=np.array([-5.6,-5.6,-16.])
z=lambda m:(m-906.5777)/10
O=np.zeros(S['base'].shape,bool)
for k in S:O|=S[k]
E,I=nd.distance_transform_edt(~O,return_indices=True);E=E*V-.06
mov=S['plates']|S['payload'];sw=np.maximum.accumulate(mov,axis=2)              # columns a part passes through on its way down
Es=nd.distance_transform_edt(~sw)*V
g=lambda p:np.round((np.array(p)-LO)/V).astype(int)
R=[('DANT',6,(-1.76,4.41,z(832)),(-.25,3.6,15.5)),('LUM',5,(1.52,4.40,z(832)),(2.2,3.0,5.55)),('MID_A',5,(1.52,-4.39,z(832)),(2.8,-2.65,3.4)),('LUM_TOP',5,(-1.75,-4.39,z(832)),(-2.8,-3.4,13.6)),('MID_B',4,(4.13,.08,z(832)),(3.2,1.45,3.4)),
('SOL1',3,(3.9,4.4,z(766)),(2.09,4.24,z(816))),('SOL2',3,(-4.4,3.9,z(766)),(-.15,4.24,z(816))),('SW1',2,(4.4,-4.3,z(766)),(.85,-4.24,z(814))),('SW2',2,(-4.3,-4.4,z(766)),(.16,-4.24,z(814)))]
xs=[LO[i]+np.arange(O.shape[i])*V for i in range(3)];X,Y,Z=np.meshgrid(*xs,indexing='ij');out=[]
used=np.zeros_like(O)
for nm,n,a,b in R:
    ring=.045/np.sin(np.pi/n)*1.02;r=ring+.045
    pass
    D=np.minimum(E,nd.distance_transform_edt(~used)*V if used.any() else 9)
    need=r+.025;ok=(D>=need)&(abs(X)<4.95)&(abs(Y)<4.95)
    lab,_=nd.label(ok,np.ones((3,3,3)))
    def near(p,L=None):
        q=ok if L is None else lab==L;i=np.argwhere(q);d=((i*V+LO-np.array(p))**2).sum(1);k=d.argmin();return tuple(i[k]),d[k]**.5
    big=np.bincount(lab.ravel())[1:].argsort()[::-1][:6]+1
    best=min(((near(a,L)[1]+near(b,L)[1],L) for L in big))
    s,ds=near(a,best[1]);e,de=near(b,best[1])
    c=np.where(ok,1+.5*np.clip((need+.18-D)/.18,0,1)+3*(Es<need)*(Z>-7),-1)
    m=MCP_Geometric(c);cost,_=m.find_costs([s],[e]);p=np.array(m.traceback(e))*V+LO
    q=p.copy()                                             # smooth, keeping clearance
    d3=lambda P:nd.map_coordinates(D,((P-LO)/V).T,order=1)
    for it in range(400):
        t=q.copy();t[1:-1]=.5*q[1:-1]+.25*(q[:-2]+q[2:]);bad=d3(t)<need;t[bad]=q[bad];q=t
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];k=np.linspace(0,L[-1],max(6,int(L[-1]/.45)));q=np.stack([np.interp(k,L,q[:,i]) for i in range(3)],1)
    print(f'{nm:8s} start gap {ds:.2f} end gap {de:.2f} len {L[-1]:.1f} min clr {d3(q).min():.2f} need {need:.2f} mono {np.mean(np.diff(q[:,2])>-.02):.2f}');print('   ',[tuple(v.round(1)) for v in q[::6]])
    out.append(dict(name=nm,n=n,r=ring,a=a,b=b,p=q.round(3).tolist()))
    f=np.concatenate([np.linspace(u,v,8) for u,v in zip(q[:-1],q[1:])]);i=g(f)if 0 else np.round((f-LO)/V).astype(int);u=np.zeros_like(O);u[i[:,0],i[:,1],i[:,2]]=1;used|=nd.distance_transform_edt(~u)*V<r
json.dump(out,open('wires.json','w'))
