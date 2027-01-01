"""stage.py resolved.json still|anim SCENE OUTDIR PERCENT SAMPLES [frame ...]
Builds one scene on the lit stage and renders it with Cycles. Run by make.py; needs bpy 4.5 (setup.sh).
Helpers that objects may use: mat box cyl sph tor tube shape text decal group into made clear area point sparks mark,
colours P (main) PL (soft) W (white) DK (dark) CH (chrome) GL (glass), easing ph out back bounce, R3 rad sin cos pi Vector random."""
import bpy,sys,math,random,json,os
from math import radians as rad,sin,cos,pi
from pathlib import Path
from mathutils import Vector
PLAN=json.loads(Path(sys.argv[1]).read_text());MODE=sys.argv[2];N=int(sys.argv[3]);OUTD=Path(sys.argv[4]).resolve();PCT=int(sys.argv[5]);SPP=int(sys.argv[6]);ONLY=[int(x) for x in sys.argv[7:]]
STILL=MODE=='still';HERE=Path(__file__).resolve().parent;WORK=Path(sys.argv[1]).resolve().parent;OUTD.mkdir(parents=True,exist_ok=True)
SC=PLAN['scenes'][N-1];ARGS=SC.get('args',{});DARK=SC['dark'];C=PLAN['brand']['colors'];B=60/PLAN['bpm']
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in(1,3,5)];return[x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in c]+[1]
def mix(a,b,k):
    return'#'+''.join('%02x'%round(int(a[i:i+2],16)*(1-k)+int(b[i:i+2],16)*k) for i in(1,3,5))
def mat(c,rough=.28,metal=0,coat=.5,emit=0,trans=0,ior=1.45):
    m=bpy.data.materials.new('m');m.use_nodes=True;i=m.node_tree.nodes['Principled BSDF'].inputs;c=lin(c)
    for k,v in(('Base Color',c),('Roughness',rough),('Metallic',metal),('Coat Weight',coat),('Coat Roughness',.08),('Transmission Weight',trans),('IOR',ior)):i[k].default_value=v
    if emit:i['Emission Color'].default_value=c;i['Emission Strength'].default_value=emit
    return m
P=mat(C['main3d']);PL=mat(C['soft']);W=mat(mix('#ffffff',C['main'],.07),.35);DK=mat(C['ink'],.3);CH=mat(mix('#dcdce4',C['main'],.06),.16,1,0);GL=mat('#ffffff',0,0,0,0,1);SP=mat(mix(C['soft'],'#ffffff',.72),.5,0,0,5);HOT=mat('#ffffff',.5,0,0,30);ROPE=mat('#e9dcc8',.85,0,0);GLOW=mat(mix(C['soft'],'#ffffff',.3),.5,0,0,12)
A=lambda:bpy.context.object
def fin(o,m,bev=0):
    o.data.materials.clear();o.data.materials.append(m)
    if bev:b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=6;b.limit_method='ANGLE'
    for p in o.data.polygons:p.use_smooth=True
    if bev:o.modifiers.new('n','WEIGHTED_NORMAL')
    return o
def box(s,l,m,r=(0,0,0),bev=.08):
    bpy.ops.mesh.primitive_cube_add(size=1,location=l,rotation=r);o=A();o.scale=s;bpy.ops.object.transform_apply(location=False,rotation=False);return fin(o,m,bev)
def cyl(r,h,l,m,rot=(0,0,0),bev=.04,r2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=128,radius1=r,radius2=r if r2 is None else r2,depth=h,location=l,rotation=rot);return fin(A(),m,bev)
def sph(r,l,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=48,radius=r,location=l);return fin(A(),m)
def bowl(r,l,m,rot=(0,0,0),flat=.72):
    import bmesh
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=r,location=l,rotation=rot);o=A();o.scale=(1,1,flat);b=bmesh.new();b.from_mesh(o.data);bmesh.ops.delete(b,geom=[v for v in b.verts if v.co.z<-.001],context='VERTS');b.to_mesh(o.data);q=o.modifiers.new('s','SOLIDIFY');q.thickness=.05;return fin(o,m)
def tor(R,r,l,m,rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R,minor_radius=r,major_segments=128,minor_segments=32,location=l,rotation=rot);return fin(A(),m)
def link(o):sc.collection.objects.link(o);return o
def tube(pts,r,m):
    c=bpy.data.curves.new('t','CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=8;c.use_fill_caps=True;s=c.splines.new('NURBS');s.points.add(len(pts)-1)
    for p,q in zip(s.points,pts):p.co=(*q,1)
    s.use_endpoint_u=True;s.order_u=4;s.resolution_u=16;c.materials.append(m);return link(bpy.data.objects.new('t',c))
def shape(polys,depth,bev,m,l=(0,0,0),rot=(pi/2,0,0),rnd=.1):
    "flat outlines (x, z) with round corners, pulled into depth; a wide bevel looks inflated"
    c=bpy.data.curves.new('s','CURVE');c.dimensions='2D';c.fill_mode='BOTH';c.extrude=depth;c.bevel_depth=bev;c.bevel_resolution=10
    for pts in polys:
        q=[]
        for i,p in enumerate(pts):
            p=Vector(p);a=Vector(pts[i-1])-p;b=Vector(pts[(i+1)%len(pts)])-p;a=p+a.normalized()*min(rnd,a.length*.48);b=p+b.normalized()*min(rnd,b.length*.48);q+=[(1-t)**2*a+2*t*(1-t)*p+t*t*b for t in[k/8 for k in range(9)]]
        s=c.splines.new('POLY');s.points.add(len(q)-1);s.use_cyclic_u=True
        for e,v in zip(s.points,q):e.co=(v.x,v.y,0,1)
    o=link(bpy.data.objects.new('s',c));o.location=l;o.rotation_euler=rot;c.materials.append(m);return o
def font(name):
    f=WORK/f'{name}.ttf'
    if not f.exists():
        from fontTools.ttLib import TTFont
        t=TTFont(HERE.parent/'assets/fonts'/f'{name}.woff2');t.flavor=None;t.save(f)
    return bpy.data.fonts.load(str(f))
def text(s,size,l,m,rot=(pi/2,0,0),ex=.03,bev=0,f='almarai-latin-800'):
    "Latin letters and single signs only: Blender does not join Arabic letters. Arabic words: decal()"
    c=bpy.data.curves.new('x','FONT');c.body=s;c.size=size;c.font=font(f);c.extrude=ex;c.bevel_depth=bev;c.align_x='CENTER';c.align_y='CENTER';o=link(bpy.data.objects.new('x',c));o.location=l;o.rotation_euler=rot;c.materials.append(m);return o
def decal(img,w,h,l,rot=(pi/2,0,0)):
    "a picture on a plane; the words of args.labels are at WORK/lab/<scene>_<i>.png, 1000x200"
    bpy.ops.mesh.primitive_plane_add(size=1,location=l,rotation=rot);o=A();o.scale=(w,h,1);m=bpy.data.materials.new('d');m.use_nodes=True;n=m.node_tree;t=n.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(img));b=n.nodes['Principled BSDF'];n.links.new(t.outputs[0],b.inputs['Base Color']);n.links.new(t.outputs[1],b.inputs['Alpha']);b.inputs['Roughness'].default_value=.5;o.data.materials.append(m);return o
def label(i,w,l,rot=(pi/2,0,0)):return decal(WORK/f'lab/{N}_{i}.png',w,w*.2,l,rot)
def group(l=(0,0,0),r=(0,0,0),parent=None):
    e=link(bpy.data.objects.new('g',None));e.location=l;e.rotation_euler=r;e.parent=parent;return e
def made(fn):
    old=set(sc.objects);fn();return list(set(sc.objects)-old)
def into(g,fn):
    bpy.context.view_layer.update()
    for o in made(fn):
        if o.parent is None:o.parent=g
def clear(col):
    for o in col:bpy.data.objects.remove(o,do_unlink=True)
def R3(a,b,c):return(rad(a),rad(b),rad(c))
cl=lambda x,a=0,b=1:max(a,min(b,x));ph=lambda t,a,d:cl((t-a)/d);out=lambda x:1-(1-x)**3
def back(x,s=1.9):x-=1;return x*x*((s+1)*x+s)+1
def bounce(x):
    for a,b,c in((1/2.75,0,0),(2/2.75,1.5/2.75,.75),(2.5/2.75,2.25/2.75,.9375),(9,2.625/2.75,.984375)):
        if x<a:return 7.5625*(x-b)**2+c
def area(l,t,e,s,c='#ffffff'):
    d=bpy.data.lights.new('a','AREA');d.energy=e;d.size=s;d.color=lin(c)[:3];o=link(bpy.data.objects.new('a',d));o.location=l;o.rotation_euler=(Vector(t)-Vector(l)).to_track_quat('-Z','Y').to_euler();return o
def point(l,e,c=None,r=.1):
    d=bpy.data.lights.new('p','POINT');d.energy=e;d.color=lin(c or C['soft'])[:3];d.shadow_soft_size=r;o=link(bpy.data.objects.new('p',d));o.location=l;o.visible_camera=o.visible_transmission=o.visible_glossy=False;return o
def sparks(c,n,r,m,s=.02):
    for _ in range(n):
        d=Vector((random.gauss(0,1),random.gauss(0,.5),random.gauss(.3,1))).normalized();p=Vector(c)+d*r*random.uniform(.25,1);L=random.uniform(.03,.22);tube([p,p+d*L*.5,p+d*L*.8,p+d*L],s*random.uniform(.35,1),m)
def mark(k,m,m2,depth=.16,bev=.1):
    """the brand's sign, k high, standing on z=0 -> (group, group of the accent or None). From brand.mark (outlines),
    else from brand.logo (picture on a plate), else the name on a plate"""
    g=group();b=PLAN['brand'];mk=b.get('mark');acc=None
    if mk:
        pts=[p for o in mk['outlines'] for p in o];x0,x1=min(p[0] for p in pts),max(p[0] for p in pts);y0,y1=min(p[1] for p in pts),max(p[1] for p in pts);s=k/(y1-y0);q=lambda p:((p[0]-(x0+x1)/2)*s,(y1-p[1])*s);ac=mk.get('accent',[]);O=[[q(p) for p in o] for o in mk['outlines']]
        into(g,lambda:shape([o for i,o in enumerate(O) if i not in ac],depth,bev,m,rnd=.045*k))
        if ac:
            pp=[p for i in ac for p in O[i]];cx,cz=sum(p[0] for p in pp)/len(pp),sum(p[1] for p in pp)/len(pp);acc=group((cx,-.12,cz),parent=g);into(acc,lambda:shape([[(x-cx,z-cz) for x,z in O[i]] for i in ac],depth,bev*.8,m2,rnd=.033*k))
    elif b.get('logo_png'):
        im=bpy.data.images.load(b['logo_png']);a=im.size[0]/im.size[1];w=min(k*1.25,k*a);h=w/a
        into(g,lambda:(box((w+.35,.34,k),(0,0,k/2),W,bev=.15),decal(b['logo_png'],w*.86,h*.86,(0,-.175,k/2))))
    else:
        h=k*.62;into(g,lambda:(box((3.3,.4,h),(0,0,h/2+.1),m,bev=.16),decal(WORK/('lab/name_light.png' if m is P else 'lab/name_dark.png'),2.9,2.9*.3,(0,-.205,h/2+.1))))
    return g,acc
# ---------- the stage
deep=C['deep'] if DARK else mix('#ffffff',C['main'],.09)
bpy.ops.mesh.primitive_plane_add(size=80,location=(0,0,-.62));fin(A(),mat(deep,.22 if DARK else .4,0,.3))
bpy.ops.mesh.primitive_plane_add(size=80,location=(0,7,0),rotation=(pi/2,0,0));fin(A(),mat(deep if DARK else mix('#ffffff',C['main'],.06),.9,0,0))
if SC.get('podium',True):
    cyl(2.05,.36,(0,0,-.44),DK if DARK else W,bev=.06);cyl(1.72,.28,(0,0,-.14),DK if DARK else W,bev=.06)
    if DARK:tor(1.74,.022,(0,0,-.25),mat(mix(C['main'],C['soft'],.5),.5,0,0,9))
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'].inputs;bg[0].default_value=lin(mix(C['deep'],C['main'],.45) if DARK else mix('#ffffff',C['main'],.1));bg[1].default_value=.35 if DARK else .62
if DARK:
    a1=mix(C['main'],C['soft'],.45);area((-4,-6,6),(0,0,1.3),1000,2.5);area((4.5,2.5,3.2),(0,0,1.4),800,2,a1);area((-4.5,2.5,2),(0,0,1.2),600,2,C['main']);area((0,4.5,1.2),(0,7,1.4),300,2.5,C['main'])
else:area((-4,-6,7),(0,0,1.2),420,2.5);area((5,-3,4),(0,0,1.2),140,4,mix('#ffffff',C['main'],.16));area((0,3,7),(0,7,2),160,5)
random.seed(4)
# ---------- the object: one function per name that builds it and returns upd(t), t in seconds from the start of the scene
OBJECTS={};POSE={}
def thing(name,pose=1.5):
    "pose: the second of the movement that makes the still"
    def d(f):OBJECTS[name]=f;POSE[name]=pose;return f
    return d
for f in(HERE/'objects.py',Path(PLAN['project'])/'objects.py'):
    if f.exists():exec(compile(f.read_text(),str(f),'exec'))
if SC['object'] not in OBJECTS:sys.exit(f"no object called {SC['object']}; there are: {', '.join(OBJECTS)}")
upd=OBJECTS[SC['object']]()
# ---------- camera and render
wide=6.05 if STILL else 5.2;c=bpy.data.cameras.new('c');c.sensor_fit='HORIZONTAL';c.lens=36*14/wide;o=link(bpy.data.objects.new('c',c));o.location=(0,-14,2.7 if STILL else 2.9);o.rotation_euler=(Vector((0,0,1.9 if STILL else 1.62))-o.location).to_track_quat('-Z','Y').to_euler();sc.camera=o
if STILL:c.shift_x=SC.get('shift',0 if N==len(PLAN['scenes']) else .07)
r=sc.render;r.engine='CYCLES';r.resolution_x=1080;r.resolution_y=1350 if STILL else 1920;r.resolution_percentage=PCT;r.use_persistent_data=True;y=sc.cycles;y.samples=SPP;y.use_denoising=True;y.max_bounces=10 if STILL else 8 if SC.get('glass') else 4;y.transmission_bounces=8;y.sample_clamp_indirect=5;y.use_adaptive_sampling=True;y.adaptive_threshold=.03;sc.view_settings.view_transform='Standard'
def shot(t,f):
    upd(max(0,t));t=f.with_suffix('.part.png');r.filepath=str(t);bpy.ops.render.render(write_still=True);os.replace(t,f)
if STILL:shot(SC.get('pose',POSE[SC['object']]),OUTD/f'{N}.png')
else: # on twos: 15 pictures a second, which suits the paper look and halves the time
    for fr in range(SC['f0']+SC['f0']%2,SC['f1'],2):
        f=OUTD/f'{fr:04d}.png'
        if(ONLY and fr not in ONLY)or f.exists():continue
        shot((fr-SC['f0'])/30+SC.get('from_beat',0)*B,f)
