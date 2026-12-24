import sys,os;D='/home/claude/repo/squidsat-showcase/film/scene';os.chdir(D);sys.path.insert(0,D);sys.argv=['x']
import science as X,bpy
S=X.Science();sc=S.sc;cy=sc.cycles;cy.samples=10;cy.use_denoising=True;sc.render.resolution_percentage=80;sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=96;sc.render.use_persistent_data=True;O='/home/claude/full/s/'
for sh,a,b in(('open',82.5,87.8),('luminosity',87.2,94.8),('peec',94.2,101.3),('ndant',100.7,107.3),('next',106.7,113.3),('home',112.7,116.6)):
    for n in range(round(a*30),round(b*30)+1):
        p=O+f'{sh}_{n:05d}.jpg'
        if os.path.exists(p):continue
        S.pose(n/30-12,sh);sc.render.filepath=p+'.tmp.jpg';bpy.ops.render.render(write_still=True);os.replace(p+'.tmp.jpg',p)
print('ALLDONE')
