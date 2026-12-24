# Luminosity payload motion, on the real CAD (rail version, 9 Nov 2026, the one sent out to be made).
# The transmit/receive board rides a carriage on a 7 mm rail. Two extension springs run from the front posts to the back of
# the carriage: 1 in relaxed, 3.69 in at full stretch. Stowed they are stretched to about 92 mm; released, they pull the board out.
# Assumed: the hook points and the end of travel, taken as the sleeve bearing reaching the end of its rail.
# Units: 1 = 100 mm, in SquidSat's own frame. +y is the open face of the top unit.
import bpy,math,numpy as np
from mathutils import Matrix,Vector
TRAVEL=.67;BOARD_Y=.385                                             # board face when stowed
def setup(sat):
    S=sat.matrix_world.copy();I=S.inverted();P=dict(S=S,move=[],spring=[],meta=None)
    for o in sat.children_recursive:
        if o.type!='MESH':continue
        n=o.name;M=I@o.matrix_world;b=np.array([M@Vector(v) for v in o.bound_box]);c=(b.min(0)+b.max(0))/2
        if not .5<c[2]<1.53:continue
        if n.startswith('Metasurface_rail'):P['meta']=np.array([M@v.co for v in o.data.vertices])
        if n.startswith('SPRING'):
            V=np.array([M@v.co for v in o.data.vertices]);m=V.mean(0);w,E=np.linalg.eigh(np.cov((V-m).T));ax=E[:,2]*(1 if E[1,2]>0 else -1);p=(V-m)@ax;P['spring'].append((o,M.copy(),Vector(m+ax*p.min()),Vector(m+ax*p.max()),1 if c[0]>0 else -1))
        elif n.startswith(('Straight Back','RX-TX','Rail Carr','BEARING')) or(n.startswith(('PHS','NUT_STD','STANDOFF','WASHER')) and c[2]>.6 and abs(c[0])<.34 and(c[1]>.3 or c[1]<-.28)):P['move'].append((o,M.copy()))
    return P
def surface(P):                                                    # centre, outward normal and up direction of the metasurface's front face
    V=P['meta'];w,E=np.linalg.eigh(np.cov((V-V.mean(0)).T));n=E[:,0];n=n if n[1]>0 else -n;up=np.array([0,-n[2],n[1]]);d=((V-V.mean(0))@n).max();q=(V-V.mean(0))@up;return V.mean(0)+n*d+up*(q.max()+q.min())/2-np.array([V[:,0].mean(),0,0]),n,up
def extend(P,u):                                                   # u: 0 stowed, 1 fully out
    S=P['S'];d=TRAVEL*u
    for o,M in P['move']:o.matrix_world=S@Matrix.Translation((0,d,0))@M
    for o,M,a,b,sx in P['spring']:
        A=Vector((sx*.13,-.43+d,.705));B=Vector((sx*.385,.415,.705));v,w=b-a,B-A;R=v.rotation_difference(w).to_matrix().to_4x4();ax=v.normalized()
        o.matrix_world=S@Matrix.Translation(A)@R@Matrix.Scale(w.length/v.length,4,ax)@Matrix.Translation(-a)@M
