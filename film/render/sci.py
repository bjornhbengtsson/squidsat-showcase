# Science shots, film 1:48.7 to 2:29.2. blender -b -P sci.py
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import settings as S
os.chdir(S.SCENE);sys.path.insert(0,S.SCENE);sys.argv=['x']
import science as X,bpy
Sc=X.Science();sc=Sc.sc;S.setup(sc);O=S.OUT+'s/';OFF=1146*S.K
for sh,a,b in(('open',70.5,76.8),('luminosity',75.8,85.1),('peec',84.1,92.9),('ndant',91.9,100.4),('next',99.4,107.9),('home',106.9,111.0)):
    for n in range(round(a*S.FPS),round(b*S.FPS)+1):
        p=O+f'{sh}_{n:05d}.jpg'
        if os.path.exists(p) or not S.wanted(n+OFF):continue
        Sc.pose(n/S.FPS,sh);S.render(sc,p)
print('ALLDONE')
