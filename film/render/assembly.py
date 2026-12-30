# Assembly, film 0:00 to 1:11.2. blender -b -P assembly.py   (settings: see settings.py). Finished frames are skipped, so it can stop and resume.
import sys,os,json;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import settings as S
os.chdir(S.SCENE);sys.path.insert(0,S.SCENE);sys.argv=['film.py','--look','milky']
import film as M,bpy
from bpy_extras.object_utils import world_to_camera_view as w2c
from mathutils import Vector
F=M.Film();sc=F.sc;cy=sc.cycles;sc.render.engine='CYCLES';sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';S.setup(sc)
cy.denoising_quality='FAST';cy.max_bounces=4;cy.diffuse_bounces=2;cy.glossy_bounces=3;cy.transparent_max_bounces=8;cy.sample_clamp_indirect=4;cy.use_adaptive_sampling=True;cy.adaptive_threshold=.05
O=S.OUT+'a/';J={};N=2136*S.K+1
for i in range(N):
    if not S.wanted(i):continue
    t=i/S.FPS;cur=F.pose(t)
    if cur:
        nm=cur[0];b=F.b[nm];W=b['root'].matrix_world;v=w2c(sc,F.cam,W@b['hero']);e=min(w2c(sc,F.cam,W@(b['hero']+Vector((x*b['half'],y*b['half'],0)))).x for x in(-1,1) for y in(-1,1));J[i]=[nm,v.x,1-v.y,e,cur[1]]
    p=O+f'{i:05d}.jpg'
    if os.path.exists(p):continue
    S.render(sc,p)
    if i%50==0:json.dump(J,open(S.OUT+'labels_part.json','w'))
if not S.ONLY:json.dump(J,open(S.OUT+'labels.json','w'))
else:json.dump(J,open(S.OUT+'labels_only_%d.json'%S.ONLY[0][0],'w'))
print('ALLDONE')
