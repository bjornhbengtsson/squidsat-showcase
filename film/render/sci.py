import sys,os;D='/home/claude/repo/squidsat-showcase/film/scene';os.chdir(D);sys.path.insert(0,D);sys.argv=['x']
import science as X,bpy
S=X.Science();sc=S.sc;cy=sc.cycles;cy.samples=8;cy.use_denoising=True;sc.render.resolution_percentage=70;sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=96;sc.render.use_persistent_data=True;O='/home/claude/v2/s/'
for sh,a,b in(('open',70.5,76.8),('luminosity',75.8,85.1),('peec',84.1,92.9),('ndant',91.9,100.4),('next',99.4,107.9),('home',106.9,111.0)):
    for n in range(round(a*30),round(b*30)+1):
        p=O+f'{sh}_{n:05d}.jpg'
        if os.path.exists(p):continue
        S.pose(n/30,sh);sc.render.filepath=p+'.tmp.jpg';bpy.ops.render.render(write_still=True);os.replace(p+'.tmp.jpg',p)
print('ALLDONE')
