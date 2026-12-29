"""Landing times for the locked picture (film seconds). Writes work/locked_events.json.   python3 locked_events.py   (needs bpy)
The times are when the eye sees a piece arrive: the moves ease in, so that is a little before the last bit of motion."""
import sys,os,json,random
H=os.path.dirname(os.path.abspath(__file__));os.chdir(os.path.join(H,'..','scene'));sys.path.insert(0,os.getcwd());sys.argv=['film.py','--look','milky']
import film as M
from mathutils import Vector
F=M.Film();T=M.T;E=[]
def size(o,m):
    b=[m@Vector(c) for c in o.bound_box];d=[max(q[k] for q in b)-min(q[k] for q in b) for k in range(3)];c=sum(b,Vector((0,0,0)))/8;return d,c
for nm,a,b,e,*_ in M.BO:
    rnd=random.Random(nm)
    for c,m,bot,x in F.b[nm]['parts']:
        q=rnd.random();td=a+1.15+(b-a-1.35)*(.55*(x/10+.5)+.45*q);d,_=size(c,m);E.append(dict(t=round(td+.20,3),kind='part',board=nm,size_mm=round(10*max(d),1),pan=round(max(-1,min(1,x/6)),2),bottom=bool(bot)))
F.pose(55.);import bpy
for g,it in F.grp.items():
    for o,m,c in it:
        t0={'base':T['rails']-.7,'rails':T['rails'],'plates':T['rails']+.9,'payload':T['rails']+1.5 if c.z>5 else T['rails']+.6,'hinge':T['close']-.3,'panels':T['close']+.1,'dpanels':T['close']+1.4}[g]
        ax=0 if abs(c.x)>abs(c.y) else 1;j=(sum(map(ord,o.name))%7)*.04 if g=='plates' else .2*(ax*2+(c[ax]>0)) if g in('panels','dpanels','hinge') else 0
        d,_=size(o,m);k=2.1*(.8 if g in('base','hinge') else .83);E.append(dict(t=round(t0+j+k,3),kind=g,size_mm=round(10*max(d),1)))
G={}
for q in E:
    if q['kind']=='part':continue
    k=(q['kind'],round(q['t'],2));G[k]=max(G.get(k,0),q['size_mm'])
P=[q for q in E if q['kind']=='part'];S=[dict(t=t,kind=k,size_mm=v) for (k,t),v in G.items()]
W=[(round(a,2),round(b,2)) for o,cu,a,b in F.wires]
J=dict(fps=30,frames=5184,boards={nm:dict(parts_from=a,title=b,current_off=e-.3) for nm,a,b,e,*_ in M.BO},structure=sorted(S,key=lambda q:q['t']),wires=dict(first=min(w[0] for w in W),last=max(w[1] for w in W),count=len(W)),parts=sorted(P,key=lambda q:q['t']))
open(os.path.join(H,'work','locked_events.json'),'w').write(json.dumps(J,separators=(',',':')))
print({k:round(v,2) for k,v in T.items()});print(len(P),J['boards'],J['wires']);[print(q) for q in J['structure']]
