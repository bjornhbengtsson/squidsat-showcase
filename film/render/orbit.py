# Orbit shots: after the release (film 1:26.8 to 1:50) and the closing orbit (2:27.9 to the end). blender -b -P orbit.py
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import settings as S
os.chdir(S.SCENE);sys.path.insert(0,S.SCENE);sys.argv=['x']
import ending as G,bpy
E=G.Ending();sc=E.sc;S.setup(sc);O=S.OUT+'e/';K=S.K;OFF=1146*K
R=list(range(1457*K,2156*K))+list(range(3290*K,4039*K))       # frames on the scene clock: film frame minus 1146 (at 30 fps)
for n in R:
    p=O+f'{n:05d}.jpg'
    if os.path.exists(p) or not S.wanted(n+OFF):continue
    E.pose(n/S.FPS);S.render(sc,p)
print('ALLDONE')
