import sys,os;D='/home/claude/repo/squidsat-showcase/film/scene';os.chdir(D);sys.path.insert(0,D);sys.argv=['x']
import ending as G,bpy
E=G.Ending();sc=E.sc;cy=sc.cycles;cy.samples=10;cy.use_denoising=True;sc.render.resolution_percentage=80;sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=96;sc.render.use_persistent_data=True;O='/home/claude/full/e/'
R=list(range(1812,2520))+list(range(3455,4200))
for n in R:
    p=O+f'{n:05d}.jpg'
    if os.path.exists(p):continue
    E.pose(n/30-G.SHIFT);sc.render.filepath=p+'.tmp.jpg';bpy.ops.render.render(write_still=True);os.replace(p+'.tmp.jpg',p)
print('ALLDONE')
