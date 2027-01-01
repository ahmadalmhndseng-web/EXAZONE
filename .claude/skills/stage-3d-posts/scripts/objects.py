# The objects. Each builds itself on the stage (floor of the podium: z=0, good height 2.5 to 3.2, width up to 3.5, the camera
# looks along +y, so the front is at negative y) and returns upd(t). `into(g, lambda: ...)` puts parts in a group that moves as one.
# Project objects go in <project>/objects.py in the same form; they can also replace these.
@thing('bomb',0) # something "small" that blows up. Starts complete, so that it can be the cover
def _():
    g=group();P0=[(0,1.4),(0,1.6),(-.06,1.85),(-.25,2.02),(-.5,2.05),(-.72,1.94),(-.95,1.86),(-1.1,2.05)];T=SC['beats']*B
    def cat(u):
        u=cl(u)*(len(P0)-1);i=min(int(u),len(P0)-2);f=u-i;p=[Vector(P0[max(0,min(len(P0)-1,i+k))]) for k in(-1,0,1,2)]
        return .5*((2*p[1])+(p[2]-p[0])*f+(2*p[0]-5*p[1]+4*p[2]-p[3])*f*f+(3*p[1]-p[0]-3*p[2]+p[3])*f**3)
    into(g,lambda:(sph(1.24,(0,0,0),P),cyl(.42,.34,(0,0,1.26),CH,bev=.06),cyl(.3,.1,(0,0,1.45),DK),shape([[(-.36,.5),(.52,0),(-.36,-.5)]],.05,.07,W,(.02,-1.2,0),(pi/2,0,0),.12)))
    lamp=point((0,0,0),60);tmp=[];x=.1 if STILL else -.12
    def upd(t):
        clear(tmp);tmp.clear();u=1-.97*ph(t,.17*T,.72*T);w=ph(t,.37*T,.58*T)**2;j=random.Random(int(t*15));s=1+.13*w*(.6+.4*sin(t*22));g.scale=(s*(1+.03*w*sin(t*30)),s,s);g.rotation_euler=(0,rad(-16)+w*rad(5)*j.uniform(-1,1),w*rad(4)*j.uniform(-1,1));g.location=(x+.06*w*j.uniform(-1,1),0,1.24*s);bpy.context.view_layer.update();M=g.matrix_world;e=cat(u);p=M@Vector((e.x,0,e.y));random.seed(int(t*15)*7+3)
        tmp.extend(made(lambda:(tube([M@Vector((c.x,0,c.y)) for c in[cat(u*i/24) for i in range(25)]],.055*s,ROPE),sph(.09+.02*j.random(),p,HOT),sparks(p,80,.62+.35*w,SP,.013))));lamp.location=p;lamp.data.energy=60+200*w
    return upd
@thing('clock',1.13) # hurry, deadline, late
def _():
    g=group();mh=group(parent=g);hh=group(parent=g);ham=group(parent=g);R=(pi/2,0,0);x=-.1 if STILL else -.5
    def f():
        cyl(1.2,.62,(0,.1,0),P,R,.1);tor(1.14,.13,(0,-.24,0),P,R);cyl(1.04,.06,(0,-.24,0),W,R,.01);sph(.11,(0,-.36,0),P)
        for i in range(12):
            a=i*pi/6;b=i%3==0;box((.075 if b else .045,.05,.24 if b else .13),(.86*sin(a),-.29,.86*cos(a)),DK if b else PL,(0,a,0),.015)
        for s in(-1,1):
            a=s*rad(33);bowl(.5,(1.52*sin(a),.1,1.52*cos(a)),CH,(0,a,0));sph(.08,(1.93*sin(a),.1,1.93*cos(a)),DK);b=s*rad(150);cyl(.1,.62,(1.3*sin(b),.1,1.3*cos(b)),CH,(0,b,0),.03);sph(.13,(1.58*sin(b),.1,1.58*cos(b)),DK)
    into(g,f);into(mh,lambda:box((.1,.05,.7),(0,-.35,.31),DK,bev=.03));into(hh,lambda:box((.12,.05,.48),(0,-.32,.2),P,bev=.03));into(ham,lambda:(cyl(.05,.4,(0,.1,1.4),CH),cyl(.13,.24,(0,.1,1.68),DK,(0,pi/2,0))));tmp=[]
    def upd(t):
        clear(tmp);tmp.clear();z=1-bounce(ph(t,0,.6));r=1 if t>.55 else 0;n=int(round(t*15));s=(-1)**n;q=0 if STILL else 1;hop=abs(sin(t*pi/B))*.13*r*q;g.location=(x+.05*s*r*q,0,1.38+4*z+hop);g.rotation_euler=(0,rad(-7)+rad(5)*s*r*q,rad(-10)+rad(3)*s*r*q);mh.rotation_euler=(0,t*t*2.4*q,0);hh.rotation_euler=(0,2+t*t*.5*q,0);ham.rotation_euler=(0,rad(13)*s*r*q,0)
        def f():
            for sd in(-1,1):
                for k in range(3):
                    a=sd*rad(50+k*13)-rad(7);v=Vector((sin(a),0,cos(a)));c=Vector((x,0,1.38));d=.12*((n+k)%3);tube([c+v*(1.85+d),c+v*(1.95+d),c+v*(2.05+d),c+v*(2.2+d)],.04,P)
        if r:tmp.extend(made(f))
    return upd
@thing('crystal',1.45) # unclear wish, guessing, the future. args.sign: ؟ (drawn) or a Latin sign. Set "glass": true
def _():
    g=group();q=group((0,.02,1.72));em=mat('#ffffff',.3,0,.3,.3);sg=ARGS.get('sign','؟')
    def ball():
        o=sph(1.2,(0,0,1.72),GL);m=o.modifiers.new('s','SOLIDIFY');m.thickness=.02;cyl(.98,.3,(0,0,.16),P,bev=.08,r2=.82);cyl(.66,.26,(0,0,.42),CH,bev=.05);tor(.7,.09,(0,0,.58),P);tor(.9,.05,(0,0,.3),CH)
    into(g,ball)
    if sg=='؟':into(q,lambda:(tube([(.42*cos(a),0,.3+.42*sin(a)) for a in[rad(-10+i*12) for i in range(19)]]+[(-.2,0,-.02),(-.02,0,-.18),(0,0,-.42)],.125,em),sph(.155,(0,0,-.74),em)))
    else:into(q,lambda:text(sg,1.6,(0,0,0),em,ex=.1,bev=.03))
    lamp=point((0,.35,1.0),45,r=.4);rr=random.Random(5);D=[(sph(rr.uniform(.025,.06),(0,0,0),GLOW),rr.uniform(0,6.28),rr.uniform(1.5,2.2),rr.uniform(.5,1.5),rr.uniform(-.9,1.1)) for _ in range(16)]
    def upd(t):
        s=max(.01,back(ph(t,0,.5)));g.scale=(s,)*3;u=max(.01,back(ph(t,.3,.5)));beat=max(0,1-((t%B)/B)*2);q.scale=(u*(1+.1*beat),)*3;no=ph(t,4*B,.1)*(1-ph(t,5.6*B,.1));q.rotation_euler=(0,rad(12)*sin(t*3)*(not STILL),rad(360)*out(ph(t,.3,.9))+no*rad(38)*sin(t*16));q.location.z=1.72+.05*sin(t*4);lamp.data.energy=45+120*beat;em.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.25+.35*beat
        for o,a,r,v,h in D:a+=t*v;o.location=(r*cos(a)*s,r*sin(a)*.6,1.75+h+.15*sin(a*2));o.scale=(s,)*3
    return upd
@thing('phone_logo',2.05) # the sign grows over the video until it fills the screen
def _():
    g=group();h=group()
    def f():
        box((1.72,.16,2.86),(0,0,0),DK,bev=.07);box((1.56,.02,2.68),(0,-.085,0),mat(C['soft'],.2,0,.6,.25),bev=.008);box((1.3,.03,.07),(0,-.1,-1.17),W,bev=.01);box((.5,.04,.07),(-.4,-.11,-1.17),P,bev=.01);sph(.07,(-.15,-.12,-1.17),P);box((.62,.62,.5),(0,-.2,-.1),W,bev=.05);box((.66,.66,.13),(0,-.2,.2),P,bev=.04);box((.12,.64,.52),(0,-.21,-.1),P,bev=.01)
    into(g,f);lg,_a=mark(2.0,P,W,.2,.1);lg.parent=h;lg.location=(0,0,-1);K=[(0,.16,.5,2.45),(1,.34,.35,2.2),(2,.62,.1,1.75),(3,1.0,0,1.5),(4,1.4 if not STILL else 1.3,0,1.72 if not STILL else 1.62)];E_=SC['beats']-.9
    def upd(t):
        z=1-bounce(ph(t,0,.55));b=t/B;k0=k=K[0];p=1
        for i,e in enumerate(K):
            if b>=e[0]:k0=K[max(0,i-1)];k=e;p=back(ph(t,e[0]*B,.3),2.6) if i else back(ph(t,.35,.3))
        if k is K[0]:k0=(0,.01,.5,2.45)
        L=lambda i:k0[i]+(k[i]-k0[i])*p
        e=ph(t,E_*B,.9*B)**2;s=max(.01,L(1))*(1+7*e);h.scale=(s,)*3;h.location=(L(2),-.35-.45*L(1)-3*e,L(3)+4*z+.5*e);h.rotation_euler=(0,rad(-5)*sin(t*5)*(1-e),0);u=ph(t,4*B,.25);g.location=(0,.35+.5*u,1.44+4*z);g.rotation_euler=(rad(-4-16*u),rad(5-9*ph(t,3*B,.15)),rad(-6))
    return upd
@thing('keys',.95) # undo, shortcuts. args.keys: two Latin texts; args.arrow: false leaves the undo arrow out
def _():
    hs=[];k1,k2=ARGS.get('keys',['Ctrl','Z'])
    def key(s,tx,l,m,mt,r,size):
        g=group(l,r);h=group(parent=g);hs.append(h)
        def f():
            bpy.ops.mesh.primitive_cube_add(size=1);o=A();o.scale=(s[0],s[1],.72);bpy.ops.object.transform_apply()
            for v in o.data.vertices:
                if v.co.z>0:v.co.x-=math.copysign(.17,v.co.x);v.co.y-=math.copysign(.14,v.co.y)
            fin(o,m,.13);text(tx,min(size,1.9/max(1,len(tx))),(0,0,.38),mt,(0,0,0))
        into(h,f);return g
    a=key((1.75,1.35),k1,(-.95,.25,.7),P,W,R3(58,4,8),.56);b=key((1.55,1.55),k2,(.82,-.3,.76),W,P,R3(56,-3,-9),1.05);ar=group((-.75 if not STILL else -.3,.5,2.24))
    def f():
        tube([(.52*cos(x),0,.52*sin(x)) for x in[rad(-150+i*10) for i in range(29)]],.11,W);e=rad(138);shape([[(-.3,.1),(.3,.1),(0,-.37)]],.06,.06,W,(.52*cos(e),0,.52*sin(e)),(pi/2,rad(46),0),.07)
    if ARGS.get('arrow',True):into(ar,f)
    pr=[2,3,4]
    def upd(t):
        for i,(o,z0) in enumerate(((a,.7),(b,.76))):o.location.z=z0+4*(1-bounce(ph(t,i*.15,.55)))
        hit=lambda q:out(ph(t,q*B-.07,.08))*(1-out(ph(t,q*B+.1,.14)));H=max(hit(q) for q in pr);hs[0].location.z=-.2*out(ph(t,1.5*B,.1))*(not STILL);hs[1].location.z=-.24*H;ar.rotation_euler=(0,-rad(360)*sum(out(ph(t,q*B,.42)) for q in pr),0);ar.scale=(max(.01,back(ph(t,.5,.4)))*(1+.12*H),)*3
    return upd
@thing('tower',1.9) # things that pile up until they fall. args.labels: five short texts, the lowest first
def _():
    G=[];X=[0,-.14,.12,-.1,.2];z=0
    for i,m in enumerate((P,DK,PL,P,DK)):
        h=.47;w0=2.5-i*.06;g=group();z0=z+h/2+(.1 if i==4 else 0);z+=h+.012
        into(g,lambda:(box((w0,1.5,.07),(0,0,h/2-.035),m,bev=.03),box((w0,1.5,.07),(0,0,-h/2+.035),m,bev=.03),box((w0-.16,1.36,h-.1),(0,0,0),W,bev=.01),box((w0-.5,.05,h-.03),(0,-.745,0),m,bev=.02),label(i,1.72,(0,-.778,0))));G.append((g,X[i],z0,([0,1,-1.5,1.5,-7][i],[4,-7,6,-4,12][i])))
    def upd(t):
        fall=max(0,t-4.55*B);lean=ph(t,3.6*B,1.0*B)
        for i,(g,x0,z0,r) in enumerate(G):
            a=i*.66*B;k=ph(t,a,.32);u=max(0,fall-.06*(4-i));d=lean*lean*.05*i*i;x=x0+(1-k)*(.5 if i%2 else -.5)+d+(.7+.75*i)*u*1.5;zz=z0+4.2*(1-k*k)-d*.15-(5.2*u*u if i else 0);sq=max(0,1-abs(t-(a+.34))/.1);g.scale=(1+.05*sq,1,1-.16*sq)
            if i:zz=max(zz,.25+.05*i)
            g.location=(x,-.25*u*i,zz);g.rotation_euler=R3(0,r[0]+lean*lean*3.2*i+(210+40*i)*u*(i>0),r[1]+60*u*(i%2*2-1)*(i>0))
    return upd
@thing('logo',3.2) # the last scene: the sign with sparks
def _():
    k=2.05 if STILL else 2.35;g=group();lg,tri=mark(k,W if DARK else P,P if DARK else W);lg.parent=g;lg.location.z=.16;ring=group((0,.6,1.0));into(ring,lambda:sparks((0,0,0),120,2.3,GLOW if DARK else PL,.016));lamp=point((0,1.0,.7),160,C['main'],.5)
    def upd(t):
        e=back(ph(t,0,.6),1.4);g.location.z=-3.2*(1-e);lg.rotation_euler=(0,0,(rad(-360)*(1-out(ph(t,0,1.0)))+rad(7)*sin((t-1)*2)*ph(t,1,.3))*(not STILL));beat=max(0,1-((t%(2*B))/B))
        if tri:tri.scale=(max(.01,back(ph(t,B+.3,.3),3))*(1+.1*beat),)*3
        ring.scale=(max(.01,.15+out(ph(t,.45,1.0))+.05*t),)*3;lamp.data.energy=160+260*beat
    return upd
@thing('gift',1.9) # an offer, a surprise, value: the lid jumps off. args.sign: a short Latin text or number that comes out, such as 50%
def _():
    g=group();lid=group(parent=g);it=group(parent=g);sg=ARGS.get('sign','')
    into(g,lambda:(box((2.1,1.7,1.5),(0,0,.75),P,bev=.08),box((.42,1.74,1.53),(0,0,.765),W,bev=.02)))
    def top():
        box((2.3,1.9,.42),(0,0,0),P,bev=.08);box((.42,1.94,.43),(0,0,0),W,bev=.02)
        for s in(-1,1):tube([(0,0,.2),(s*.35,0,.62),(s*.8,0,.72),(s*.78,0,.36),(s*.35,0,.26),(0,0,.2)],.11,W)
        sph(.17,(0,0,.28),W)
    into(lid,top);into(it,lambda:text(sg,min(1.25,3.3/max(1,len(sg))),(0,0,0),W if DARK else DK,ex=.1,bev=.02) if sg else shape([[(r*sin(i*pi/5),r*cos(i*pi/5)) for i,r in((i,.72 if i%2==0 else .34) for i in range(10))]],.1,.08,W if DARK else PL,rnd=.05));conf=[(box((.09,.03,.14),(0,0,0),random.choice((P,PL,W if DARK else DK)),bev=.008),random.uniform(-1.1,1.1),random.uniform(3.4,5.6),random.uniform(-.5,.3),random.uniform(0,6)) for _ in range(38)]
    def upd(t):
        z=4*(1-bounce(ph(t,0,.55)));T=2*B;u=max(0,t-T);w=ph(t,T-.45,.45)*(u==0);g.location=(-.3,0,z);g.rotation_euler=(0,rad(4)*w*sin(t*45),rad(14));e=back(ph(u,0,.45),1.6);lid.location=(-1.0*e,.25*e,1.6+.55*e+.05*sin(t*3)*(u>0));lid.rotation_euler=(0,rad(-38)*e,0);it.scale=(max(.01,back(ph(u,.05,.45),2.4)),)*3;it.location=(.55*e,-.6*e,1.2+.95*e+.05*sin(t*4));it.rotation_euler=(0,0,rad(-14)+rad(10)*sin(t*2.2)*(not STILL))
        for o,vx,vz,vy,a in conf:k=min(u,.55) if STILL else u;o.location=(vx*k*1.7,vy*k-.2,max(.02,1.2+vz*k-4.4*k*k));o.rotation_euler=(a+k*7,a*2+k*5,a);o.scale=(1 if u>0 else .001,)*3
    return upd
@thing('coins',2.1) # price, saving, profit: stacks of coins that grow. args.up: false lets them shrink
def _():
    Q=[(-1.15,3),(-.38,5),(.38,8),(1.15,11)] if ARGS.get('up',True) else[(-1.15,11),(-.38,8),(.38,5),(1.15,3)];D=[];i=0
    for c,(x,n) in enumerate(Q):
        for k in range(n):
            g=group();m=(P,PL,DK if not DARK else W,P)[(c+k)%2 if c<3 else(c+k)%2];into(g,lambda:(cyl(.36,.17,(0,0,0),m,bev=.035),tor(.27,.018,(0,0,.088),W)));D.append((g,x+random.uniform(-.025,.025),.09+k*.182,.12*c+k*.1))
    def upd(t):
        for g,x,z,a in D:k=ph(t,a*1.25,.22);g.location=(x,-.1,z+3.6*(1-k*k));g.scale=(1 if k>0 else .001,)*3;g.rotation_euler=(0,0,x*9+z*3)
    return upd
