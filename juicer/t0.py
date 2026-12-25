import sys, os; sys.path.insert(0, "/home/user/Ossama/juicer")
from kit import *
import sys
which=sys.argv[-1]; setup=__import__('film').setup; setup(540,20); sc.render.resolution_y=960
studio(); cards(); sc.cycles.transparent_max_bounces=40; sc.view_settings.look='AgX - High Contrast'
if which=='a':
    tray(loc=(0,.0,0),rz=.12); r,u=bottle(loc=(0,0,.0088),rz=.18,digits='P2')
    rr=random.Random(4)
    for k in range(9): inst('m',mango(k%4),Matrix.Translation((rr.uniform(-.015,.015),rr.uniform(-.02,.01),.10+k*.007))@Matrix.Rotation(rr.uniform(0,6),4,(1,rr.random(),1)))
    for k in range(6): inst('s',strawberry(k%3,k%2==0),Matrix.Translation((rr.uniform(-.015,.015),rr.uniform(-.018,.0),.163+k*.006))@Matrix.Rotation(rr.uniform(0,6),4,(1,rr.random(),1)))
    scatter([('straw',-.075,-.10,1),('half',.06,-.12,1.1),('blue',.02,-.115,1),('blue',-.03,-.13,1),('orange',-.12,.02,1),('mango',.095,-.07,1.2),('blue',.085,-.12,1)])
    look((.0,-.80,.24),(0,0,.125),62,None,8)
else:
    bottle(col=GREEN,loc=(-.07,.02,0),lid=False,rz=0); r,u=bottle(col=PURPLE,loc=(.05,-.02,0),op=2.0,digits='30'); r,_=bottle(loc=(0,-.16,0),body=False,loose=True,tag='x',digits='53'); scatter([('straw',.08,-.16,1),('half',-.08,-.17,1.1),('blue',.06,-.2,1)]); look((.0,-.62,.36),(0,-.04,.11),46,None,11)
sc.view_settings.exposure=-.2; sc.render.filepath=f'/tmp/claude-0/s/086959425754/scratchpad/ju/k_{which}.png'; bpy.ops.render.render(write_still=True)
