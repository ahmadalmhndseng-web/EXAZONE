"""python anim3d.py N outdir percent samples [frame ...] - scene N of the reel, moved on twos (15 pictures a second). Needs bpy 4.5."""
import sys
from pathlib import Path
N=int(sys.argv[1]);OUTD=Path(sys.argv[2]);PC=int(sys.argv[3]);SP_=int(sys.argv[4]);ONLY=[int(x) for x in sys.argv[5:]]
OUTD.mkdir(parents=True,exist_ok=True);BASE=Path(__file__).resolve().parents[2]/'ahmed-edit-waqi3-v2/src/scene3d.py'
sys.argv=['x',str(N),str(OUTD.parent/'lab'/'x.png')]
src=BASE.read_text().split('# ---------- objects')[0].replace('HERE=Path(__file__).resolve().parent','HERE=Path(%r)'%str(BASE.parent));exec(src)
B=60/110;START=[0,0,6,12,18,24,30,36,44];F0=[round(s*B*30) for s in START] # frame at which a scene starts
cl=lambda x,a=0,b=1:max(a,min(b,x));ph=lambda t,a,d:cl((t-a)/d)
def out(x):return 1-(1-x)**3
def back(x,s=1.9):x-=1;return x*x*((s+1)*x+s)+1
def bounce(x):
    for a,b,c in((1/2.75,0,0),(2/2.75,1.5/2.75,.75),(2.5/2.75,2.25/2.75,.9375),(9,2.625/2.75,.984375)):
        if x<a:return 7.5625*(x-b)**2+c
def clear(col):
    for o in col:bpy.data.objects.remove(o,do_unlink=True)
def made(fn):
    old=set(sc.objects);fn();return list(set(sc.objects)-old)
def R3(a,b,c):return(rad(a),rad(b),rad(c))
if N==1:
    g=group((.1,0,1.22));P0=[(0,1.4),(0,1.6),(-.06,1.85),(-.25,2.02),(-.5,2.05),(-.72,1.94),(-.95,1.86),(-1.1,2.05)]
    def cat(u):
        u=cl(u)*(len(P0)-1);i=min(int(u),len(P0)-2);f=u-i;p=[Vector(P0[max(0,min(len(P0)-1,i+k))]) for k in(-1,0,1,2)]
        return .5*((2*p[1])+(p[2]-p[0])*f+(2*p[0]-5*p[1]+4*p[2]-p[3])*f*f+(3*p[1]-p[0]-3*p[2]+p[3])*f**3)
    def f():
        sph(1.24,(0,0,0),P);cyl(.42,.34,(0,0,1.26),CH,bev=.06);cyl(.3,.1,(0,0,1.45),DK);shape([[(-.36,.5),(.52,0),(-.36,-.5)]],.05,.07,W,(.02,-1.2,0),(pi/2,0,0),.12)
    into(g,f);HOT=mat('#ffffff',.5,0,0,30);point((0,0,0),60,'#c9a0ff');lamp=sc.objects[-1] if sc.objects[-1].type=='LIGHT' else[o for o in sc.objects if o.type=='LIGHT'][-1];tmp=[]
    def upd(t):
        global tmp
        clear(tmp);u=1-.97*ph(t,.55,2.35);k=ph(t,1.2,1.9);w=k*k;j=random.Random(int(t*15));s=1+.13*w*(.6+.4*sin(t*22));g.scale=(s*(1+.03*w*sin(t*30)),s,s)
        g.rotation_euler=(0,rad(-16)+w*rad(5)*j.uniform(-1,1),w*rad(4)*j.uniform(-1,1));g.location=(-.12+.06*w*j.uniform(-1,1),0,1.24*s);bpy.context.view_layer.update();M=g.matrix_world
        e=cat(u);p=M@Vector((e.x,0,e.y));random.seed(int(t*15)*7+3)
        def f():
            tube([M@Vector((c.x,0,c.y)) for c in[cat(u*i/24) for i in range(25)]],.055*s,ROPE);sph(.09+.02*j.random(),p,HOT);sparks(p,80,.62+.35*w,SP,.013)
        tmp=made(f);lamp.location=p;lamp.data.energy=60+200*w
if N==2:
    g=group((0,0,1.38));mh=group();hh=group();ham=group()
    def f():
        R=(pi/2,0,0);cyl(1.2,.62,(0,.1,0),P,R,.1);tor(1.14,.13,(0,-.24,0),P,R);cyl(1.04,.06,(0,-.24,0),W,R,.01)
        for i in range(12):
            a=i*pi/6;b=i%3==0;box((.075 if b else .045,.05,.24 if b else .13),(.86*sin(a),-.29,.86*cos(a)),DK if b else PL,(0,a,0),.015)
        into(mh,lambda:box((.1,.05,.7),(0,-.35,.31),DK,bev=.03));into(hh,lambda:box((.12,.05,.48),(0,-.32,.2),P,bev=.03));sph(.11,(0,-.36,0),P)
        import bmesh
        for s in(-1,1):
            a=s*rad(33);bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=.5,location=(1.52*sin(a),.1,1.52*cos(a)),rotation=(0,a,0));o=A();o.scale=(1,1,.72);b=bmesh.new();b.from_mesh(o.data);bmesh.ops.delete(b,geom=[v for v in b.verts if v.co.z<-.001],context='VERTS');b.to_mesh(o.data);q=o.modifiers.new('s','SOLIDIFY');q.thickness=.05;fin(o,CH)
            sph(.08,(1.93*sin(a),.1,1.93*cos(a)),DK);b=s*rad(150);cyl(.1,.62,(1.3*sin(b),.1,1.3*cos(b)),CH,(0,b,0),.03);sph(.13,(1.58*sin(b),.1,1.58*cos(b)),DK)
        into(ham,lambda:(cyl(.05,.4,(0,.1,1.4),CH),cyl(.13,.24,(0,.1,1.68),DK,(0,pi/2,0))))
    into(g,f);mh.parent=hh.parent=ham.parent=g;tmp=[]
    def upd(t):
        global tmp
        clear(tmp);z=1-bounce(ph(t,0,.6));r=1 if t>.55 else 0;n=int(round(t*15));s=(-1)**n;hop=abs(sin(t*pi/B))*.13*r
        g.location=(-.5+.05*s*r,0,1.38+4*z+hop);g.rotation_euler=(0,rad(-7)+rad(5)*s*r,rad(-10)+rad(3)*s*r);mh.rotation_euler=(0,t*t*2.4,0);hh.rotation_euler=(0,2+t*t*.5,0);ham.rotation_euler=(0,rad(13)*s*r,0)
        def f():
            for sd in(-1,1):
                for k in range(3):
                    a=sd*rad(50+k*13)-rad(7);v=Vector((sin(a),0,cos(a)));c=Vector((-.5,0,1.38));q=.12*((n+k)%3);tube([c+v*(1.85+q),c+v*(1.95+q),c+v*(2.05+q),c+v*(2.2+q)],.04,P)
        tmp=made(f) if r else[]
if N==3:
    c=(0,0,1.72);g=group();em=mat('#ffffff',.3,0,.3,.3);q=group((0,.02,1.72))
    def f():
        o=sph(1.2,c,GL);m=o.modifiers.new('s','SOLIDIFY');m.thickness=.02;cyl(.98,.3,(0,0,.16),P,bev=.08,r2=.82);cyl(.66,.26,(0,0,.42),CH,bev=.05);tor(.7,.09,(0,0,.58),P);tor(.9,.05,(0,0,.3),CH)
    into(g,f);into(q,lambda:(tube([(a*cos(x),0,.3+a*sin(x)) for a,x in[(.42,rad(-10+i*12)) for i in range(19)]]+[(-.2,0,-.02),(-.02,0,-.18),(0,0,-.42)],.125,em),sph(.155,(0,0,-.74),em)));point((0,.35,1.0),45,'#9a5cff',.4);lamp=[o for o in sc.objects if o.type=='LIGHT'][-1]
    DOT=mat('#cdb2ff',.5,0,0,10);rr=random.Random(5);D=[(sph(rr.uniform(.025,.06),(0,0,0),DOT),rr.uniform(0,6.28),rr.uniform(1.5,2.2),rr.uniform(.5,1.5),rr.uniform(-.9,1.1)) for _ in range(16)]
    def upd(t):
        s=back(ph(t,0,.5));s=max(.01,s);g.scale=(s,)*3;u=back(ph(t,.3,.5));u=max(.01,u);beat=max(0,1-((t%B)/B)*2);q.scale=(u*(1+.1*beat),)*3
        no=ph(t,4*B,.1)*(1-ph(t,5.6*B,.1));q.rotation_euler=(0,rad(12)*sin(t*3),rad(360)*out(ph(t,.3,.9))+no*rad(38)*sin(t*16));q.location.z=1.72+.05*sin(t*4);lamp.data.energy=45+120*beat
        em.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.25+.35*beat
        for o,a,r,v,h in D:a+=t*v;o.location=(r*cos(a)*s,r*sin(a)*.6,1.75+h+.15*sin(a*2));o.scale=(s,)*3
if N==4:
    g=group((0,.35,1.44));lg=group()
    def f():
        box((1.72,.16,2.86),(0,0,0),DK,bev=.07);box((1.56,.02,2.68),(0,-.085,0),mat('#b79bff',.2,0,.6,.25),bev=.008);box((1.3,.03,.07),(0,-.1,-1.17),W,bev=.01);box((.5,.04,.07),(-.4,-.11,-1.17),P,bev=.01);sph(.07,(-.15,-.12,-1.17),P)
        box((.62,.62,.5),(0,-.2,-.1),W,R3(0,0,0),.05);box((.66,.66,.13),(0,-.2,.2),P,bev=.04);box((.12,.64,.52),(0,-.21,-.1),P,bev=.01)
    into(g,f);into(lg,lambda:logo(2.0,(0,0,-1.0),P,.2,.1,(pi/2,0,0),W,.12))
    K=[(0,.16,.5,2.45),(1,.34,.35,2.2),(2,.62,.1,1.75),(3,1.0,0,1.5),(4,1.4,0,1.72)] # beat, size, x, z
    def upd(t):
        z=1-bounce(ph(t,0,.55));b=t/B;k0=k=K[0];p=1
        for i,e in enumerate(K):
            if b>=e[0]+.0:k0=K[max(0,i-1)];k=e;p=back(ph(t,e[0]*B,.3),2.6) if i else back(ph(t,.35,.3))
        if k is K[0]:k0=(0,.01,.5,2.45)
        L=lambda i:k0[i]+(k[i]-k0[i])*p
        end=ph(t,5.1*B,.9*B)**2;s=max(.01,L(1))*(1+7*end);lg.scale=(s,)*3;lg.location=(L(2),-.35-.45*L(1)-3*end,L(3)+4*z+.5*end);lg.rotation_euler=(0,rad(-5)*sin(t*5)*(1-end),0)
        push=ph(t,4*B,.25);g.location=(0,.35+.5*push,1.44+4*z);g.rotation_euler=(rad(-4-16*push),rad(5-9*ph(t,3*B,.15)),rad(-6))
if N==5:
    gs=[]
    def key(s,tx,l,m,mt,r,size):
        g=group(l,r);h=group();h.parent=g;gs.append(h)
        def f():
            bpy.ops.mesh.primitive_cube_add(size=1);o=A();o.scale=(s[0],s[1],.72);bpy.ops.object.transform_apply()
            for v in o.data.vertices:
                if v.co.z>0:v.co.x-=math.copysign(.17,v.co.x);v.co.y-=math.copysign(.14,v.co.y)
            fin(o,m,.13);text(tx,size,(0,0,.38),mt,(0,0,0),f='key',ex=.03,bev=0)
        into(h,f);return g
    a=key((1.75,1.35),'Ctrl',(-.95,.25,.7),P,W,R3(58,4,8),.56);b=key((1.55,1.55),'Z',(.82,-.3,.76),W,P,R3(56,-3,-9),1.05);ar=group((-.75,.5,2.24))
    def f():
        q=[(.52*cos(x),0,.52*sin(x)) for x in[rad(-150+i*10) for i in range(29)]];tube(q,.11,W);e=rad(138);shape([[(-.3,.1),(.3,.1),(0,-.37)]],.06,.06,W,(.52*cos(e),0,.52*sin(e)),(pi/2,rad(46),0),.07)
    into(ar,f)
    def upd(t):
        for i,(o,z0) in enumerate(((a,.7),(b,.76))):o.location.z=z0+4*(1-bounce(ph(t,i*.15,.55)))
        pr=[2,3,4];hit=lambda q:out(ph(t,q*B-.07,.08))*(1-out(ph(t,q*B+.1,.14)));gs[0].location.z=-.2*out(ph(t,1.5*B,.1));gs[1].location.z=-.24*max(hit(q) for q in pr)
        ar.rotation_euler=(0,-rad(360)*sum(out(ph(t,q*B,.42)) for q in pr),0);s=max(.01,back(ph(t,.5,.4)));ar.scale=(s*(1+.12*max(hit(q) for q in pr)),)*3
if N==6:
    G=[];x=[0,-.14,.12,-.1,.2];z=0
    for i,m in enumerate((P,DK,PL,P,DK)):
        h=.47;W0=2.5-i*.06;g=group();z0=z+h/2+(.1 if i==4 else 0);z+=h+.012;r=([0,1,-1.5,1.5,-7][i],[4,-7,6,-4,12][i])
        def f():
            box((W0,1.5,.07),(0,0,h/2-.035),m,bev=.03);box((W0,1.5,.07),(0,0,-h/2+.035),m,bev=.03);box((W0-.16,1.36,h-.1),(0,0,0),W,bev=.01);box((W0-.5,.05,h-.03),(0,-.745,0),m,bev=.02)
        into(g,f);bpy.context.view_layer.update();decal(f'lab{i}.png',1.72,.344,g,(0,-.778,0));G.append((g,x[i],z0,r))
    def upd(t):
        fall=max(0,t-4.55*B);lean=ph(t,3.6*B,1.0*B)
        for i,(g,x0,z0,r) in enumerate(G):
            k=ph(t,i*.66*B,.32);u=max(0,fall-.06*(4-i));d=lean*lean*.05*i*i;vx=(.7+.75*i);X=x0+(1-k)*(.5 if i%2 else -.5)+d+vx*u*1.5;Z=z0+4.2*(1-k*k)-d*.15-(5.2*u*u if i else 0);land=.25+.05*i
            sq=max(0,1-abs(t-(i*.66*B+.34))/.1);g.scale=(1+.05*sq,1,1-.16*sq);rot=r[0]+lean*lean*3.2*i+(210+40*i)*u*(1 if i else .0)
            if Z<land and i:Z=land
            g.location=(X,-.25*u*i,Z);g.rotation_euler=R3(0,rot,r[1]+60*u*(i%2*2-1)*(1 if i else 0))
if N==7:
    g=group();lg=group();lg.parent=g;tri=group();ring=group((0,.6,1.0))
    q=lambda x,y,k=2.35:((x-540)/436*k,(490-y)/436*k)
    into(lg,lambda:shape([[q(470,54),q(610,54),q(770,490),q(632,490),q(540,228),q(448,490),q(310,490)]],.16,.1,W,(0,0,.16),(pi/2,0,0),.09))
    cx,cz=q(540,396);into(tri,lambda:shape([[(-.17,.27),(.27,0),(-.17,-.27)]],.16,.08,P,(0,0,0),(pi/2,0,0),.07))
    into(ring,lambda:sparks((0,0,0),120,2.6,mat('#b98cff',.5,0,0,14),.016));point((0,1.0,.7),160,'#8a3cff',.5);lamp=[o for o in sc.objects if o.type=='LIGHT'][-1]
    def upd(t):
        k=back(ph(t,0,.6),1.4);g.location.z=-3.2*(1-k);lg.rotation_euler=(0,0,rad(-360)*(1-out(ph(t,0,1.0)))+rad(7)*sin((t-1)*2)*ph(t,1,.3));e=max(.01,back(ph(t,1.0*B+.3,.3),3));beat=max(0,1-((t%(2*B))/B));tri.scale=(e*(1+.1*beat),)*3;tri.location=(cx,-.12,cz+.16+(-3.2*(1-k)))
        s=max(.01,.15+1.0*out(ph(t,.45,1.0))+.05*t);ring.scale=(s,)*3;lamp.data.energy=160+260*beat
c=bpy.data.cameras.new('c');c.sensor_fit='HORIZONTAL';c.lens=36*14/5.2;o=bpy.data.objects.new('c',c);sc.collection.objects.link(o);o.location=(0,-14,2.9);o.rotation_euler=(Vector((0,0,1.62))-o.location).to_track_quat('-Z','Y').to_euler();sc.camera=o
r=sc.render;r.engine='CYCLES';r.resolution_x=1080;r.resolution_y=1920;r.resolution_percentage=PC;r.use_persistent_data=True;y=sc.cycles;y.samples=SP_;y.use_denoising=True;y.max_bounces=8 if N==3 else 4;y.transmission_bounces=8;y.sample_clamp_indirect=5;y.use_adaptive_sampling=True;y.adaptive_threshold=.03;sc.view_settings.view_transform='Standard'
import os
for fr in range(F0[N],F0[N+1]+1,1):
    if fr%2 or fr>=F0[N+1]:continue
    if ONLY and fr-F0[N]-(F0[N]%2) not in ONLY:continue
    f=OUTD/f'{fr:04d}.png'
    if f.exists() and not ONLY:continue
    upd(max(0,(fr-F0[N])/30));r.filepath=str(f);bpy.ops.render.render(write_still=True)
