"""python scene3d.py N out.png [percent] [samples] - the object of slide N, rendered with Cycles. Needs bpy 4.5."""
import bpy,sys,math,random
from math import radians as rad,sin,cos,pi
from pathlib import Path
from mathutils import Vector
N=int(sys.argv[1]);OUT=sys.argv[2];PCT=int(sys.argv[3]) if len(sys.argv)>3 else 50;SPP=int(sys.argv[4]) if len(sys.argv)>4 else 32
HERE=Path(__file__).resolve().parent;TMP=Path(OUT).resolve().parent
DARK=N in(1,3,5,7)
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in(1,3,5)];return[x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in c]+[1]
def mat(c,rough=.28,metal=0,coat=.5,emit=0,trans=0,ior=1.45):
    m=bpy.data.materials.new('m');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];i=b.inputs;c=lin(c)
    i['Base Color'].default_value=c;i['Roughness'].default_value=rough;i['Metallic'].default_value=metal;i['Coat Weight'].default_value=coat;i['Coat Roughness'].default_value=.08
    i['Transmission Weight'].default_value=trans;i['IOR'].default_value=ior
    if emit:i['Emission Color'].default_value=c;i['Emission Strength'].default_value=emit
    return m
P=mat('#8428e6');PL=mat('#a98df7');W=mat('#f4f0ff',.35);DK=mat('#1c0a42',.3);CH=mat('#d9d4ea',.16,1,0);GL=mat('#ffffff',0,0,0,0,1,1.45);SP=mat('#ecd9ff',.5,0,0,5);ROPE=mat('#e9dcc8',.85,0,0)
def fin(o,m,bev=0,smooth=True):
    o.data.materials.clear();o.data.materials.append(m)
    if bev:
        b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=6;b.limit_method='ANGLE'
    if smooth and o.type=='MESH':
        for p in o.data.polygons:p.use_smooth=True
        n=o.modifiers.new('n','WEIGHTED_NORMAL') if bev else None
    return o
A=lambda:bpy.context.object
def box(s,l,m,r=(0,0,0),bev=.08):
    bpy.ops.mesh.primitive_cube_add(size=1,location=l,rotation=r);o=A();o.scale=s;bpy.ops.object.transform_apply(location=False,rotation=False);return fin(o,m,bev)
def cyl(r,h,l,m,rot=(0,0,0),bev=.04,r2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=128,radius1=r,radius2=r if r2 is None else r2,depth=h,location=l,rotation=rot);return fin(A(),m,bev)
def sph(r,l,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=48,radius=r,location=l);return fin(A(),m)
def tor(R,r,l,m,rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R,minor_radius=r,major_segments=128,minor_segments=32,location=l,rotation=rot);return fin(A(),m)
def tube(pts,r,m,closed=False):
    c=bpy.data.curves.new('t','CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=8;c.use_fill_caps=True;s=c.splines.new('NURBS');s.points.add(len(pts)-1)
    for p,q in zip(s.points,pts):p.co=(*q,1)
    s.use_endpoint_u=True;s.order_u=4;s.resolution_u=16;o=bpy.data.objects.new('t',c);sc.collection.objects.link(o);c.materials.append(m);return o
def shape(polys,depth,bev,m,l=(0,0,0),rot=(pi/2,0,0),rnd=.1):
    """flat outlines with round corners, pulled into depth; a wide bevel makes them look inflated"""
    c=bpy.data.curves.new('s','CURVE');c.dimensions='2D';c.fill_mode='BOTH';c.extrude=depth;c.bevel_depth=bev;c.bevel_resolution=10
    for pts in polys:
        out=[]
        for i,p in enumerate(pts):
            p=Vector(p);a=Vector(pts[i-1])-p;b=Vector(pts[(i+1)%len(pts)])-p;a=p+a.normalized()*rnd;b=p+b.normalized()*rnd
            out+=[((1-t)**2*a+2*t*(1-t)*p+t*t*b) for t in[k/8 for k in range(9)]]
        s=c.splines.new('POLY');s.points.add(len(out)-1);s.use_cyclic_u=True
        for q,v in zip(s.points,out):q.co=(v.x,v.y,0,1)
    o=bpy.data.objects.new('s',c);sc.collection.objects.link(o);o.location=l;o.rotation_euler=rot;c.materials.append(m);return o
def logo(k,l,m,depth=.12,bev=.07,rot=(pi/2,0,0),m2=None,rnd=.09):
    q=lambda x,y:((x-540)/436*k,(490-y)/436*k);i=bev*.6
    a=shape([[q(470,54),q(610,54),q(770,490),q(632,490),q(540,228),q(448,490),q(310,490)]],depth,bev,m,l,rot,rnd)
    b=shape([[q(506,345),q(590,396),q(506,447)]],depth,bev*.8,m2 or m,l,rot,rnd*.7);return a,b
def font(name):
    f=TMP/f'{name}.ttf'
    if not f.exists():
        from fontTools.ttLib import TTFont
        src={'mont':'montserrat/latin-900','alm':'almarai/arabic-800','key':'almarai/latin-800'}[name];t=TTFont(HERE/f'../../../MOTIONFORGE-STUDIO/shared-assets/fonts/{src}.woff2');t.flavor=None;t.save(f)
    return bpy.data.fonts.load(str(f))
def text(s,size,l,m,rot=(pi/2,0,0),f='mont',ex=.05,bev=.02):
    c=bpy.data.curves.new('x','FONT');c.body=s;c.size=size;c.font=font(f);c.extrude=ex;c.bevel_depth=bev;c.bevel_resolution=5;c.align_x='CENTER';c.align_y='CENTER';o=bpy.data.objects.new('x',c);sc.collection.objects.link(o);o.location=l;o.rotation_euler=rot;c.materials.append(m);return o
def decal(png,w,h,parent,l):
    bpy.ops.mesh.primitive_plane_add(size=1,location=l,rotation=(pi/2,0,0));o=A();o.scale=(w,h,1)
    m=bpy.data.materials.new('d');m.use_nodes=True;n=m.node_tree;t=n.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(TMP/png));b=n.nodes['Principled BSDF'];n.links.new(t.outputs[0],b.inputs['Base Color']);n.links.new(t.outputs[1],b.inputs['Alpha']);b.inputs['Roughness'].default_value=.5
    o.data.materials.append(m);o.parent=parent;return o
def group(l=(0,0,0),r=(0,0,0)):
    e=bpy.data.objects.new('g',None);sc.collection.objects.link(e);e.location=l;e.rotation_euler=r;return e
def into(g,fn):
    old=set(sc.objects);fn()
    for o in set(sc.objects)-old:
        if o.parent is None:o.parent=g
# ---------- stage
floor=mat('#1a0636' if DARK else '#efe9ff',.22 if DARK else .4,0,.3);wall=mat('#1a0636' if DARK else '#f3eeff',.9,0,0)
bpy.ops.mesh.primitive_plane_add(size=80,location=(0,0,-.62));fin(A(),floor)
bpy.ops.mesh.primitive_plane_add(size=80,location=(0,7,0),rotation=(pi/2,0,0));fin(A(),wall)
cyl(2.05,.36,(0,0,-.44),DK if DARK else W,bev=.06);cyl(1.72,.28,(0,0,-.14),DK if DARK else W,bev=.06)
if DARK:tor(1.74,.022,(0,0,-.25),mat('#9a5cff',.5,0,0,9))
def area(l,t,e,s,c='#ffffff'):
    d=bpy.data.lights.new('a','AREA');d.energy=e;d.size=s;d.color=lin(c)[:3];o=bpy.data.objects.new('a',d);sc.collection.objects.link(o);o.location=l;o.rotation_euler=(Vector(t)-Vector(l)).to_track_quat('-Z','Y').to_euler();return o
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=lin('#45178a' if DARK else '#efe8ff');w.node_tree.nodes['Background'].inputs[1].default_value=.35 if DARK else .62
if DARK:
    area((-4,-6,6),(0,0,1.3),1000,2.5);area((4.5,2.5,3.2),(0,0,1.4),800,2,'#a266ff');area((-4.5,2.5,2),(0,0,1.2),600,2,'#7b3aec');area((0,4.5,1.2),(0,7,1.4),300,2.5,'#7b3aec')
else:
    area((-4,-6,7),(0,0,1.2),420,2.5);area((5,-3,4),(0,0,1.2),140,4,'#e6dbff');area((0,3,7),(0,7,2),160,5)
def point(l,e,c,r=.1):
    d=bpy.data.lights.new('p','POINT');d.energy=e;d.color=lin(c)[:3];d.shadow_soft_size=r;o=bpy.data.objects.new('p',d);sc.collection.objects.link(o);o.location=l;o.visible_camera=o.visible_transmission=o.visible_glossy=False
random.seed(4)
def sparks(c,n,r,m,s=.02):
    for _ in range(n):
        d=Vector((random.gauss(0,1),random.gauss(0,.5),random.gauss(.3,1))).normalized();a=r*random.uniform(.25,1);L=random.uniform(.03,.22);p=Vector(c)+d*a;tube([p,p+d*L*.5,p+d*L*.8,p+d*L],s*random.uniform(.35,1),m)
# ---------- objects
if N==1: # a small edit is a bomb
    g=group((.1,0,1.22),(0,rad(-16),0))
    def f():
        sph(1.24,(0,0,0),P);cyl(.42,.34,(0,0,1.26),CH,bev=.06);cyl(.3,.1,(0,0,1.45),DK)
        shape([[(-.36,.5),(.52,0),(-.36,-.5)]],.05,.07,W,(.02,-1.2,0),(pi/2,0,0),.12)
        tube([(0,0,1.4),(0,0,1.75),(-.2,0,2.0),(-.5,0,2.05),(-.75,0,1.9),(-.95,0,1.85),(-1.1,0,2.05)],.055,ROPE)
    into(g,f);bpy.context.view_layer.update();t=g.matrix_world@Vector((-1.1,0,2.07))
    sph(.09,t,mat('#ffffff',.5,0,0,30));sparks(t,80,.62,SP,.013);point(t,60,'#c9a0ff')
if N==2: # an alarm clock that rings
    g=group((-.1,0,1.38),(0,rad(-9),rad(-10)))
    def f():
        R=(pi/2,0,0)
        cyl(1.2,.62,(0,.1,0),P,R,.1);tor(1.14,.13,(0,-.24,0),P,R);cyl(1.04,.06,(0,-.24,0),W,R,.01)
        for i in range(12):
            a=i*pi/6;big=i%3==0;box((.075 if big else .045,.05,.24 if big else .13),(.86*sin(a),-.29,.86*cos(a)),DK if big else PL,(0,a,0),.015)
        for a,L,w,m in((0,.66,.1,DK),(rad(118),.46,.12,P)):box((w,.05,L),(L/2*sin(a),-.34,L/2*cos(a)),m,(0,a,0),.03)
        sph(.11,(0,-.36,0),P)
        for s in(-1,1):
            a=s*rad(33);c=Vector((1.52*sin(a),.1,1.52*cos(a)))
            bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=48,radius=.5,location=c,rotation=(0,a,0));o=A();o.scale=(1,1,.72)
            import bmesh
            b=bmesh.new();b.from_mesh(o.data);bmesh.ops.delete(b,geom=[v for v in b.verts if v.co.z<-.001],context='VERTS');b.to_mesh(o.data);q=o.modifiers.new('s','SOLIDIFY');q.thickness=.05;fin(o,CH)
            sph(.08,(1.93*sin(a),.1,1.93*cos(a)),DK);b=s*rad(150);cyl(.1,.62,(1.3*sin(b),.1,1.3*cos(b)),CH,(0,b,0),.03);sph(.13,(1.58*sin(b),.1,1.58*cos(b)),DK)
        cyl(.05,.4,(0,.1,1.4),CH);cyl(.13,.24,(0,.1,1.68),DK,(0,pi/2,0))
    into(g,f)
    for s in(-1,1):
        for k in range(3):
            a=s*rad(50+k*13)-rad(9);v=Vector((sin(a),0,cos(a)));c=Vector((-.1,0,1.38));tube([c+v*1.88,c+v*1.98,c+v*2.1,c+v*(2.26 if k==1 else 2.18)],.04,P)
if N==3: # reading the client's mind: a crystal ball
    c=(0,0,1.72);o=sph(1.2,c,GL);q=o.modifiers.new('s','SOLIDIFY');q.thickness=.02;em=mat('#ffffff',.3,0,.3,.35);qg=group((0,.05,1.76));into(qg,lambda:(tube([(a*cos(x),0,.3+a*sin(x)) for a,x in[(.42,rad(-10+i*12)) for i in range(19)]]+[(-.2,0,-.02),(-.02,0,-.18),(0,0,-.42)],.125,em),sph(.155,(0,0,-.74),em)))
    cyl(.98,.3,(0,0,.16),P,bev=.08,r2=.82);cyl(.66,.26,(0,0,.42),CH,bev=.05);tor(.7,.09,(0,0,.58),P);tor(.9,.05,(0,0,.3),CH)
    sparks(c,16,1.0,mat('#c9a8ff',.5,0,0,4),.01);point((0,.35,1.2),45,'#9a5cff',.4)
    for i in range(9):
        a=random.uniform(0,2*pi);r=random.uniform(1.45,2.1);sph(random.uniform(.02,.05),(r*cos(a),.3,1.9+1.1*sin(a)),mat('#cdb2ff',.5,0,0,10))
if N==4: # the logo covers the whole video
    g=group((0,.35,1.44),(rad(-4),rad(5),rad(-6)))
    def f():
        box((1.72,.16,2.86),(0,0,0),DK,bev=.07);box((1.56,.02,2.68),(0,-.085,0),mat('#b79bff',.2,0,.6,.25),bev=.008)
        box((1.3,.03,.07),(0,-.1,-1.17),W,bev=.01);box((.5,.04,.07),(-.4,-.11,-1.17),P,bev=.01);sph(.07,(-.15,-.12,-1.17),P)
    into(g,f);logo(2.6,(-.05,-.5,.2),P,.2,.1,(pi/2,rad(-5),0),W,.12)
if N==5: # Ctrl + Z
    def key(s,t,l,m,mt,r,size):
        g=group(l,r)
        def f():
            bpy.ops.mesh.primitive_cube_add(size=1);o=A();o.scale=(s[0],s[1],.72);bpy.ops.object.transform_apply()
            for v in o.data.vertices:
                if v.co.z>0:v.co.x-=math.copysign(.17,v.co.x);v.co.y-=math.copysign(.14,v.co.y)
            fin(o,m,.13);text(t,size,(0,0,.38),mt,(0,0,0),f='key',ex=.03,bev=0)
        into(g,f)
    key((1.75,1.35),'Ctrl',(-.86,.25,.7),P,W,(rad(58),rad(4),rad(8)),.5)
    key((1.55,1.55),'Z',(.78,-.35,.76),W,P,(rad(56),rad(-3),rad(-9)),.95)
    pts=[(1.02*cos(a),.5,1.98+.62*sin(a)) for a in[rad(-28+i*10) for i in range(18)]];tube(pts,.13,W)
    shape([[(-.36,.12),(.36,.12),(0,-.44)]],.06,.07,W,(-.82,.5,2.34),(pi/2,rad(44),0),.07)
if N==6: # the tower of final versions
    x=[0,-.14,.12,-.1,.2];z=0
    for i,m in enumerate((P,DK,PL,P,DK)):
        h=.47;W0=2.5-i*.06;r=(0,rad([0,1,-1.5,1.5,-7][i]),rad([4,-7,6,-4,12][i]));g=group((x[i],0,z+h/2+(.1 if i==4 else 0)),r);z+=h+.012
        def f():
            box((W0,1.5,.07),(0,0,h/2-.035),m,bev=.03);box((W0,1.5,.07),(0,0,-h/2+.035),m,bev=.03);box((W0-.16,1.36,h-.1),(0,0,0),W,bev=.01)
            box((W0-.5,.05,h-.03),(0,-.745,0),m,bev=.02)
        into(g,f);bpy.context.view_layer.update();decal(f'lab{i}.png',1.72,.344,g,(0,-.778,0))
    for i in range(3):box((.72,.95,.012),([-1.5,1.55,1.2][i],[-.75,-.55,-1.0][i],.02+.014*i),W,(0,0,rad([20,-28,12][i])),.003)
if N==7: # the mark, and the video on its way
    logo(2.05,(0,0,.16),W,.16,.1,(pi/2,0,0),P);sparks((0,.6,1.0),110,2.5,mat('#b98cff',.5,0,0,14),.014);point((0,1.0,.7),160,'#8a3cff',.5)
def save():
    c=bpy.data.cameras.new('c');c.sensor_fit='HORIZONTAL';c.lens=36*14/6.05;c.shift_x=0 if N==7 else .07;o=bpy.data.objects.new('c',c);sc.collection.objects.link(o);o.location=(0,-14,2.7);o.rotation_euler=(Vector((0,0,1.9))-o.location).to_track_quat('-Z','Y').to_euler();sc.camera=o
    r=sc.render;r.engine='CYCLES';r.resolution_x=1080;r.resolution_y=1350;r.resolution_percentage=PCT;r.filepath=OUT;y=sc.cycles;y.samples=SPP;y.use_denoising=True;y.max_bounces=10;y.sample_clamp_indirect=6;sc.view_settings.view_transform='Standard';bpy.ops.render.render(write_still=True)
save()
