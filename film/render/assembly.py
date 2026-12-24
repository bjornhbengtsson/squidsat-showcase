import sys,os,json;D='/home/claude/repo/squidsat-showcase/film/scene';os.chdir(D);sys.path.insert(0,D);sys.argv=['film.py','--look','milky']
import film as M,bpy
from bpy_extras.object_utils import world_to_camera_view as w2c
from mathutils import Vector
F=M.Film();sc=F.sc;cy=sc.cycles;sc.render.engine='CYCLES';sc.render.use_persistent_data=True;sc.render.resolution_x,sc.render.resolution_y=1280,720;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=96
cy.use_denoising=True;cy.denoising_quality='FAST';cy.samples=10;cy.max_bounces=4;cy.diffuse_bounces=2;cy.glossy_bounces=3;cy.transparent_max_bounces=8;cy.sample_clamp_indirect=4;cy.use_adaptive_sampling=True;cy.adaptive_threshold=.05;sc.render.resolution_percentage=80
O='/home/claude/full/a/';J={}
for i in range(1352):
    t=i/30;cur=F.pose(t)
    if cur:
        nm=cur[0];b=F.b[nm];W=b['root'].matrix_world;v=w2c(sc,F.cam,W@b['hero']);e=min(w2c(sc,F.cam,W@(b['hero']+Vector((x*b['half'],y*b['half'],0)))).x for x in(-1,1) for y in(-1,1));J[i]=[nm,v.x,1-v.y,e,cur[1]]
    if i%50==0 or i>1348:json.dump(J,open('/home/claude/full/labels_%d.json'%(i//50),'w'))
    p=O+f'{i:05d}.jpg'
    if os.path.exists(p):continue
    sc.render.filepath=p+'.tmp.jpg';bpy.ops.render.render(write_still=True);os.replace(p+'.tmp.jpg',p)
json.dump(J,open('/home/claude/full/labels.json','w'));print('ALLDONE')
