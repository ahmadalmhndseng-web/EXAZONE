"""Solid things drawn from nothing (style 22): each is a distance field in GLSL, lit like a product in a studio, on a clear background.

picture(name, size, colors, ...) gives one picture of a thing. A thing has its colour "hot" from the client; the rest is black, greys, white and steel.
Every thing has one act, k from 0 to 1 (a clapper shuts, a bulb is lit, a scale tips from -1 to 1), and some carry a word or a picture on their face (decal).
"""
import functools
import hashlib
import math

import numpy as np

HALF = 1.25  # units from the middle of the picture to its edge; a thing is about 1 unit to each side

HEAD = """in vec2 t; out vec4 o; uniform float px, T, k; uniform mat3 Q; uniform vec3 hot, V; uniform sampler2D D; uniform float decal;
#define hit(a,b) r=(a)<r.x?vec2(a,b):r
mat2 rot(float a){ float c=cos(a),s=sin(a); return mat2(c,-s,s,c); }
float d2(vec2 a){ return dot(a,a); }
float box(vec3 p,vec3 b,float r){ vec3 q=abs(p)-b+r; return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-r; }
float box2(vec2 p,vec2 b,float r){ vec2 q=abs(p)-b+r; return length(max(q,0.))+min(max(q.x,q.y),0.)-r; }
float ext(float d,float z,float h,float r){ vec2 w=vec2(d+r,abs(z)-h+r); return min(max(w.x,w.y),0.)+length(max(w,0.))-r; }
float cyl(vec3 p,float R,float h,float r){ return ext(length(p.xz)-R,p.y,h,r); }
float cylz(vec3 p,float R,float h,float r){ return ext(length(p.xy)-R,p.z,h,r); }
float cap(vec3 p,vec3 a,vec3 b,float ra,float rb){ vec3 q=p-a,e=b-a; float h=clamp(dot(q,e)/dot(e,e),0.,1.); return length(q-e*h)-mix(ra,rb,h); }
float cap(vec3 p,vec3 a,vec3 b,float r){ return cap(p,a,b,r,r); }
float tor(vec3 p,float R,float r){ return length(vec2(length(p.xy)-R,p.z))-r; }
float smin(float a,float b,float s){ float h=clamp(.5+.5*(b-a)/s,0.,1.); return mix(b,a,h)-s*h*(1.-h); }
float tri2(vec2 p,float a){ p.x+=a*.25; vec2 n=normalize(vec2(1.,1.732)); return max(-p.x-a*.5+.0, dot(vec2(p.x,abs(p.y)),n)-a*.5); }
float seg(vec2 p,vec2 a,vec2 b){ vec2 q=p-a,e=b-a; return length(q-e*clamp(dot(q,e)/dot(e,e),0.,1.)); }
const vec3 DARK=vec3(.021,.021,.023), INK=vec3(.008), GREY=vec3(.46), PALE=vec3(.80), STEEL=vec3(.62);
struct Mat{ vec3 c; float gloss, metal, glow; };
"""

TAIL = """
float bx(vec3 r,vec3 d,float w,float h){ d=normalize(d); vec3 u=normalize(cross(vec3(0,1,0),d)), v=cross(d,u); float z=dot(r,d); vec2 q=abs(vec2(dot(r,u),dot(r,v)))/max(z,.001); return step(0.,z)*smoothstep(.05,0.,q.x-w)*smoothstep(.05,0.,q.y-h); }
vec3 env(vec3 r){ return vec3(mix(.03,.20,smoothstep(-.8,1.,r.y))+2.1*bx(r,vec3(-.62,.62,.72),.30,.40)+1.3*bx(r,vec3(1.,.12,.30),.10,.75)+.7*bx(r,vec3(.1,1.,.1),.6,.25)+.25*bx(r,vec3(-1.,-.2,.1),.12,.6)); }
vec3 nor(vec3 p,float e){ vec2 h=vec2(e,-e); return normalize(h.xyy*map(p+h.xyy).x+h.yyx*map(p+h.yyx).x+h.yxy*map(p+h.yxy).x+h.xxx*map(p+h.xxx).x); }
void main(){ vec2 q=(t*2.-1.)*1.25; vec3 eye=vec3(0,0,6.5), way=normalize(vec3(q,0)-eye);
 vec3 ro=transpose(Q)*eye, rd=transpose(Q)*way; float b=dot(ro,rd), c=dot(ro,ro)-R0*R0, h=b*b-c; if(h<0.){ o=vec4(0); return; } h=sqrt(h);
 float s=-b-h, far=-b+h, near=1e9, at=s, w=2.5/px; bool ok=false;
 for(int i=0;i<110;i++){ float d=map(ro+rd*s).x; if(d<near){near=d;at=s;} if(d<.0006){ok=true;break;} s+=d*STEP; if(s>far) break; }
 float cov=ok?1.:1.-smoothstep(0.,w,near); if(cov<.01){ o=vec4(0); return; } if(!ok) s=at;
 vec3 p=ro+rd*s; vec2 m=map(p); vec3 n=nor(p,.0012), N=Q*n, v=-way, r=reflect(way,N); if(dot(N,v)<0.) N=normalize(N-v*dot(N,v)*1.02);
 Mat a=Mat(DARK,.35,0.,0.); int id=int(m.y+.5);
 if(id==0) a=Mat(hot,.55,0.,0.); else if(id==2) a=Mat(GREY,.40,0.,0.); else if(id==3) a=Mat(PALE,.40,0.,0.); else if(id==4) a=Mat(STEEL,.9,1.,0.); else if(id==5) a=Mat(INK,.55,0.,0.); else if(id==7) a=Mat(hot,.2,0.,1.);
 look(id,p,n,a);
 vec3 L=normalize(vec3(-.55,.75,.85)); vec3 l=transpose(Q)*L; float sh=1., d=.05; for(int i=0;i<16;i++){ float f=map(p+n*.012+l*d).x; sh=min(sh,9.*f/d); d+=clamp(f,.03,.2); if(sh<.01||d>2.2) break; } sh=clamp(sh,0.,1.); sh=sh*sh*(3.-2.*sh);
 float ao=0.; for(int i=1;i<5;i++){ float f=.055*float(i); ao+=(f-map(p+n*f).x)/float(i); } ao=clamp(1.-2.6*ao,0.,1.);
 float df=max(dot(N,L),0.), F=pow(1.-max(dot(N,v),0.),4.), up=.5+.5*N.y;
 vec3 body=a.c*(.30+.22*up+.72*df*mix(.35,1.,sh)+.16*max(dot(N,normalize(vec3(.9,.1,.5))),0.))*mix(.45,1.,ao);
 vec3 mir=env(r)*mix(.35,1.,ao); float refl=mix(.045+.5*F,1.,a.metal)*a.gloss*1.25;
 vec3 col=mix(body,a.c*.12,a.metal)+mir*refl*mix(vec3(1.),a.c*1.5,a.metal)+a.c*a.glow*.9;
 col+=(a.metal>.5?.25:.05)*F*vec3(1.); col=pow(1.-exp(-col*1.55),vec3(1./2.2)); o=vec4(col*cov,cov); }"""

DECAL = "void face(vec2 u,inout Mat a){ if(decal>.5&&all(greaterThan(u,vec2(0)))&&all(lessThan(u,vec2(1)))){ vec4 q=texture(D,vec2(u.x,1.-u.y)); vec3 z=q.a>0.?pow(q.rgb/max(q.a,.004),vec3(2.2)):vec3(0); a.c=mix(a.c,z,q.a); } }\n"
PLAIN = "void look(int id,vec3 p,vec3 n,inout Mat a){}"

# name: (distance field and materials, turn it stands at (yaw, pitch, roll), how it rocks (yaw, roll; degrees), Arabic name)
THINGS = {
    "heart": ("""float ht(vec2 p){ p.x=abs(p.x); if(p.y+p.x>1.) return sqrt(d2(p-vec2(.25,.75)))-.35355; return sqrt(min(d2(p-vec2(0,1)),d2(p-.5*max(p.x+p.y,0.))))*sign(p.x-p.y); }
vec2 map(vec3 p){ vec2 q=vec2(p.x*1.06,p.y*.94); float d=ht(q/1.62+vec2(0,.56))*1.62; d=-smin(-d,.44,.10); vec2 w=vec2(d+.44,p.z*1.05); return vec2((length(w)-.44)*.78,0); }""" + PLAIN, (-7, 5, 3), (10, 2), "قلب"),
    "hook": ("""vec2 map(vec3 p){ vec3 c=vec3(-.16,-.42,0), q=p-c; vec2 r=vec2(1e9,0); float b=q.y<0.?tor(q,.42,.09):1e9; hit(b,0.);
 hit(cap(p,c+vec3(.42,0,0),vec3(.26,.66,0),.09,.075),0.); hit(cap(p,c+vec3(-.42,0,0),vec3(-.56,.20,0),.088,.012),0.); hit(cap(p,vec3(-.565,.08,0),vec3(-.36,-.13,0),.035,.008),0.);
 hit(tor(p-vec3(.26,.80,0),.135,.052),0.); hit(cap(p,vec3(.26,.93,0),vec3(.26,2.,0),.011),2.); return r; }""" + PLAIN, (-14, 0, 0), (12, 0), "سنارة"),
    "clapper": ("""vec2 map(vec3 p){ vec2 r=vec2(1e9,0); hit(box(p-vec3(0,-.24,0),vec3(.97,.60,.05),.025),20.); hit(box(p-vec3(0,.45,0),vec3(.97,.095,.06),.02),21.);
 vec3 q=p-vec3(-.9,.555,0); q.xy=rot(.20*(1.-k))*q.xy; hit(box(q-vec3(.9,.10,0),vec3(.97,.095,.06),.02),22.); hit(cylz(p-vec3(-.88,.5,.05),.055,.04,.01),4.); return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ if(id==20&&n.z>.5){ vec2 q=p.xy-vec2(0,-.24); float w=.013,l=min(abs(q.y-.30)-w,abs(q.y+.06)-w); l=min(l,abs(q.y+.42)-w); l=max(l,abs(q.x)-.84);
  float v=min(abs(q.x+.30)-w,abs(q.x-.26)-w); v=max(v,abs(q.y+.24)-.18); if(min(l,v)<0.) a.c=PALE; vec2 b=q-vec2(.56,-.24); if(box2(b,vec2(.22,.115),.02)<0.) a.c=hot; if(tri2(b,.11)<0.) a.c=PALE; }
 if(id>20){ vec2 q=p.xy; if(id==22){ q-=vec2(-.9,.555); q=rot(.20*(1.-k))*q; q.x-=.9; } float f=fract((q.x+(id==22?-1.:1.)*q.y*.9)*2.15); if(f>.5) a.c=PALE; a.gloss=.3; } }""", (-16, 4, -3), (10, 1.5), "كلاكيت"),
    "mic": ("""vec2 map(vec3 p){ p=p*1.12-vec3(0,.10,0); vec2 r=vec2(1e9,0); vec3 h=p-vec3(0,.58,0); float e=box(h,vec3(.40,.44,.40),.33); hit(e,20.);
 hit(max(e-.022,abs(h.y+.02)-.026),4.); hit(max(e-.022,abs(h.x)-.026),4.); hit(cyl(p-vec3(0,.12,0),.37,.045,.02),4.); hit(cyl(p-vec3(0,.045,0),.352,.03,.01),0.);
 float R=mix(.26,.345,clamp((p.y+.85)/.87,0.,1.)); hit(ext(length(p.xz)-R,p.y+.42,.43,.03)*.96,1.); hit(cylz(p-vec3(0,-.25,.32),.055,.05,.02),0.);
 vec3 q=p-vec3(0,-.22,0); float u=q.y<0.?tor(q,.56,.034):1e9; hit(u,4.); hit(cap(vec3(abs(p.x),p.yz),vec3(.30,-.18,0),vec3(.60,-.18,0),.05),4.); hit(cap(p,vec3(0,-.80,0),vec3(0,-.95,0),.11,.08),4.); hit(cap(p,vec3(0,-.9,0),vec3(0,-1.6,0),.045),4.); r.x/=1.12; return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ if(id==20){ p=p*1.12-vec3(0,.68,0); vec2 u=vec2(atan(p.x,p.z)*4.6,p.y*11.); u=mat2(1,1,-1,1)*u*.75; vec2 f=abs(fract(u)-.5); a=Mat(PALE,.5,0.,0.); if(max(f.x,f.y)<.30) a=Mat(INK*.6,.1,0.,0.); } }""", (-12, 6, -7), (12, 2), "مايك"),
    "eye": ("""vec2 map(vec3 p){ vec2 r=vec2(1e9,0); float s=length(p); hit(s-.88,20.); float sh=max(abs(s-.985)-.045,-(s-.9)); float a=mix(.68,.02,k), c=mix(.50,.02,k);
 float u=max(sh,-(p.y*cos(a)-p.z*sin(a))), l=max(sh,-(-p.y*cos(c)-p.z*sin(c))); hit(u-.012,2.); hit(l-.012,1.); return vec2(r.x*.9,r.y); }
void look(int id,vec3 p,vec3 n,inout Mat a){ if(id==20){ vec3 g=normalize(vec3(V.xy,1.)); float d=acos(clamp(dot(normalize(p),g),-1.,1.)); a=Mat(vec3(.86),.8,0.,0.); if(d<.43){ a.c=hot*(.55+.6*smoothstep(.12,.40,d)); if(d>.395) a.c=hot*.25; } if(d<.20) a.c=vec3(.004); } }""", (6, 4, 0), (3, 0), "عين"),
    "camera": ("""vec2 map(vec3 p){ p.y+=.12; vec2 r=vec2(1e9,0); hit(box(p-vec3(.10,0,-.30),vec3(.34,.42,.62),.06),1.); hit(box(p-vec3(.45,-.12,-.35),vec3(.02,.16,.22),.02),2.); hit(length(p-vec3(.47,-.12,-.30))-.05,0.);
 for(int i=0;i<4;i++) hit(box(p-vec3(.44,.16+.07*float(i),-.42),vec3(.012,.018,.30),.01),5.);
 vec3 q=p-vec3(0,-.02,.42); float g=.012*smoothstep(-.2,.2,sin(atan(q.y,q.x)*34.)); hit(cylz(q,.34+g,.16,.02)*.9,2.); hit(max(cylz(p-vec3(0,-.02,.78),.44,.24,.05),-cylz(p-vec3(0,-.02,1.02),.345,.18,.02)),1.); hit(max(max(length(p-vec3(0,-.02,.42))-.52,length(p.xy-vec2(0,-.02))-.35),.62-p.z),20.);
 hit(cap(vec3(abs(p.x-.08),p.yz),vec3(.13,.40,-.1),vec3(.13,.72,-.1),.035),4.); vec3 z=p-vec3(.06,.93,-.05); z.yz=rot(.12)*z.yz; hit(box(z,vec3(.42,.27,.035),.03),21.);
 hit(cap(vec3(abs(p.x-.08),p.yz),vec3(.20,-.53,-.9),vec3(.20,-.53,.95),.028),4.); return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ if(id==20){ float d=length(p.xy-vec2(0,.02-.12-.02)); a=Mat(hot*(.12+.75*smoothstep(.05,.34,d)),1.6,0.,0.); } if(id==21&&n.z>.5){ a.c=GREY*.55; a.gloss=.5; } }""", (32, 12, 0), (9, 0), "كاميرا"),
    "lens": ("""vec2 map(vec3 p){ p*=1.1; vec2 r=vec2(1e9,0); float w=atan(p.y,p.x); float g=.02*smoothstep(-.25,.25,sin(w*30.))*step(abs(p.z+.28),.22);
 hit(cylz(p-vec3(0,0,-.2),.80+g,.62,.04)*.85,1.); r.x=max(r.x,-cylz(p-vec3(0,0,.4),.70,.42,.02)); hit(max(cylz(p-vec3(0,0,.50),.97,.30,.06),-(length(p.xy)-.66-.24*clamp(p.z-.15,0.,.8)))*.9,1.); hit(max(length(p-vec3(0,0,-.62))-1.0,length(p.xy)-.70),20.); return vec2(r.x/1.1,r.y); }
void look(int id,vec3 p,vec3 n,inout Mat a){ if(id==20){ float d=length(p.xy)*1.1; a=Mat(hot*(.10+.95*smoothstep(.10,.66,d)),1.9,0.,0.); if(d>.655) a=Mat(INK,.4,0.,0.); } }""", (-26, 10, 0), (14, 0), "عدسة"),
    "pillars": ("""vec2 map(vec3 p){ vec2 r=vec2(1e9,0); for(int i=0;i<3;i++){ float x=.84*float(i-1), h=V[i]; vec3 q=p-vec3(x,h-2.,i==1?.08:0.); hit(cyl(q,.355,2.,.045),i==1?20.:21.); } return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ if(id<20) return; int i=p.x<-.42?0:p.x>.42?2:1; float y=V[i]-p.y; bool m=id==20; a=Mat(m?hot:GREY,.55,0.,0.); if(y>.17&&y<.215) a.c=m?PALE:hot; }""", (0, 9, 0), (0, 0), "أعمدة"),
    "tag": ("""float tg(vec2 p){ float d=box2(p-vec2(0,-.16),vec2(.66,.82),.10); d=max(d,dot(vec2(abs(p.x),p.y),vec2(.7071))-.80); return max(d,-(length(p-vec2(0,.55))-.085)); }
vec2 map(vec3 p){ vec2 r=vec2(1e9,0); hit(ext(tg(p.xy),p.z,.075,.03),20.); hit(tor(p-vec3(0,.55,.05),.10,.022),4.); hit(cap(p,vec3(0,.58,0),vec3(0,2.,0),.012),2.); return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ if(id==20){ a=Mat(hot,.55,0.,0.); if(abs(n.z)>.5) face(vec2((n.z>0.?p.x:-p.x)/1.2+.5,(p.y+.32)/1.2+.5),a); } }""", (-14, 3, 4), (20, 4), "بطاقة سعر"),
    "scale": ("""vec2 map(vec3 p){ vec2 r=vec2(1e9,0); hit(cyl(p-vec3(0,-.95,0),.46,.05,.03),1.); hit(cyl(p-vec3(0,-.86,0),.30,.05,.03),1.); hit(cap(p,vec3(0,-.9,0),vec3(0,.66,0),.055,.04),4.); hit(length(p-vec3(0,.70,0))-.085,0.);
 float an=.24*k; vec3 q=p-vec3(0,.66,0); vec3 b=q; b.xy=rot(-an)*b.xy; hit(cap(b,vec3(-.80,0,0),vec3(.80,0,0),.035),4.);
 for(int i=0;i<2;i++){ float s=i==0?-1.:1.; vec3 e=vec3(s*.80*cos(an),-s*.80*sin(an),0); vec3 z=q-e; hit(length(z)-.045,4.); vec3 y=vec3(abs(z.x),z.y,z.z); hit(cap(y,vec3(0),vec3(.32,-.66,0),.010),2.);
  vec3 u=z-vec3(0,-.68,0); hit(max(max(length(u-vec3(0,.28,0))-.46,-(length(u-vec3(0,.28,0))-.42)),u.y+.02),4.);
  if(i==0){ float j=clamp(round((u.y+.02)/.085),0.,3.); hit(cyl(u-vec3(.02*sin(j*2.1),-.02+.085*j,0),.20,.038,.012),21.); } else hit(length(u-vec3(0,.06,0))-.20,0.); } return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ if(id==21) a=Mat(GREY*1.2,.6,0.,0.); }""", (-10, 9, 0), (9, 0), "ميزان"),
    "bulb": ("""vec2 map(vec3 p){ p.y-=.08; vec2 r=vec2(1e9,0); float g=smin(length(p-vec3(0,.34,0))-.62,cap(p,vec3(0,-.05,0),vec3(0,-.42,0),.36,.27),.28); hit(g,20.); float s=.022*sin(p.y*52.); hit(ext(length(p.xz)-.27-s,p.y+.66,.20,.04)*.8,4.); hit(cap(p,vec3(0,-.86,0),vec3(0,-.97,0),.16,.08),5.); return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ if(id==20){ a=Mat(mix(GREY,hot+vec3(.03),k),.9,0.,k*.55); } }""", (0, 5, 9), (8, 3), "مصباح"),
    "chart": ("""vec2 map(vec3 p){ p*=1.1; p.y+=.05; vec2 r=vec2(1e9,0); hit(box(p-vec3(0,-.92,0),vec3(1.05,.04,.34),.03),1.); for(int i=0;i<4;i++){ float g=smoothstep(.16*float(i),.16*float(i)+.52,k), h=max(.03,(i==0?.26:i==1?.44:i==2?.62:.95)*g); hit(box(p-vec3(-.75+.5*float(i),-.88+h,0),vec3(.19,h,.19),.035),i==3?0.:i==2?3.:2.); } r.x/=1.1; return r; }""" + PLAIN, (-24, 14, 0), (10, 0), "أعمدة نمو"),
    "phone": ("""vec2 map(vec3 p){ vec2 r=vec2(1e9,0); hit(ext(box2(p.xy,vec2(.55,1.08),.14),p.z,.065,.035),20.); hit(box(p-vec3(.555,.35,0),vec3(.012,.14,.02),.008),4.); return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ if(id==20&&n.z>.6){ float d=box2(p.xy,vec2(.495,1.025),.10); if(d<0.){ a=Mat(PALE*.95,.5,0.,.15); face(vec2(p.x/.99+.5,p.y/2.05+.5),a); } if(box2(p.xy-vec2(0,.93),vec2(.13,.034),.034)<0.) a=Mat(INK,.3,0.,0.); } }""", (-20, 5, 4), (13, 2), "موبايل"),
    "laptop": ("""vec2 map(vec3 p){ p*=1.16; p.y+=.05; vec2 r=vec2(1e9,0); hit(box(p-vec3(0,-.62,.22),vec3(1.0,.035,.66),.03),20.); vec3 q=p-vec3(0,-.60,-.42); q.yz=rot(mix(1.45,-.22,k))*q.yz; hit(box(q-vec3(0,.64,0),vec3(1.0,.64,.026),.024),21.); r.x/=1.16; return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ p*=1.16; a=Mat(STEEL*.95,.55,.35,0.); if(id==20&&n.y>.7){ vec2 u=p.xz-vec2(0,.02); if(box2(u,vec2(.84,.24),.03)<0.){ vec2 f=abs(fract(u*vec2(8.3,11.))-.5); a=Mat(max(f.x,f.y)<.42?DARK:STEEL*.5,.3,0.,0.); } if(abs(box2(p.xz-vec2(0,.60),vec2(.32,.18),.03))<.006) a.c*=.6; }
 if(id==21){ vec3 q=p+vec3(0,.05,0)-vec3(0,-.60,-.42); q.yz=rot(mix(1.45,-.22,k))*q.yz; if(q.z>.02){ a=Mat(INK,.4,0.,0.); vec2 u=vec2(q.x/1.88+.5,(q.y-.65)/1.18+.5); if(all(greaterThan(u,vec2(0)))&&all(lessThan(u,vec2(1)))){ a=Mat(mix(hot,vec3(1.),.05+.12*u.y),.25,0.,.35); face(u,a); } } } }""", (-22, 12, 0), (12, 0), "لابتوب"),
    "pin": ("""float rc(vec3 p,float r1,float r2,float h){ float b=(r1-r2)/h,a=sqrt(1.-b*b); vec2 q=vec2(length(p.xz),p.y); float z=dot(q,vec2(-b,a)); if(z<0.) return length(q)-r1; if(z>a*h) return length(q-vec2(0,h))-r2; return dot(q,vec2(a,b))-r1; }
vec2 map(vec3 p){ vec2 r=vec2(1e9,0); hit(max(rc(p-vec3(0,-.98,0),.03,.62,1.38),-(cylz(p-vec3(0,.40,.62),.27,.32,.03))),0.); hit(cylz(p-vec3(0,.40,.20),.26,.12,.04),3.); return r; }""" + PLAIN, (-16, 6, 0), (14, 0), "موقع"),
    "coins": ("""float cn(vec3 p){ return cyl(p,.36,.062,.022); }
vec2 map(vec3 p){ p.y+=.05; vec2 r=vec2(1e9,0); float j=clamp(round((p.y+.85)/.13),0.,2.); hit(cn(p-vec3(-.58+.02*sin(j*3.),-.85+.13*j,.10)),2.); j=clamp(round((p.y+.85)/.13),0.,6.); hit(cn(p-vec3(.22+.025*sin(j*2.3),-.85+.13*j,0)),mod(j,3.)>1.5?0.:2.);
 vec3 q=p-vec3(-.50,.38+.36*(1.-k),.05); q.xz=rot(T*1.8)*q.xz; q.yz=rot(1.5708)*q.yz; hit(cn(q/1.12)*1.12,20.); return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ if(id==20) a=Mat(hot,.8,0.,0.); }""", (-12, 17, 0), (8, 0), "نقود"),
    "clock": ("""vec2 map(vec3 p){ vec2 r=vec2(1e9,0); hit(max(cylz(p,1.0,.15,.05),-cylz(p-vec3(0,0,.16),.86,.08,.01)),0.); hit(cylz(p,.88,.09,.01),20.); float a=k*6.2832; vec3 q=p; q.xy=rot(-a)*q.xy; hit(box(q-vec3(0,.31,.12),vec3(.028,.38,.012),.01),5.); q=p; q.xy=rot(-a/12.-.9)*q.xy; hit(box(q-vec3(0,.20,.145),vec3(.038,.27,.012),.01),5.); hit(cylz(p-vec3(0,0,.15),.06,.03,.01),0.); return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ if(id==20){ a=Mat(PALE,.4,0.,0.); float g=atan(p.x,p.y)/6.2832*12.; float f=abs(fract(g+.5)-.5)/12.*6.2832*length(p.xy); if(f<.018&&length(p.xy)>.68&&length(p.xy)<.80) a.c=INK; } }""", (-20, 6, 0), (12, 0), "ساعة"),
    "chat": ("""float bb(vec2 p,float s){ p.x*=s; vec2 q=p-vec2(-.40,-.74); float t=max(max(-q.x-.02,dot(q,normalize(vec2(.62,-.44)))),q.y-.45)-.02; return min(box2(p,vec2(.72,.46),.24),t); }
vec2 map(vec3 p){ vec2 r=vec2(1e9,0); hit(ext(bb(p.xy-vec2(-.18,.22),1.),p.z-.12,.12,.05)*.9,0.); hit(ext(bb((p.xy-vec2(.38,-.42))*1.5,-1.)/1.5,p.z+.22,.09,.04)*.9,3.);
 for(int i=0;i<3;i++){ float h=.07*max(0.,sin(T*5.-float(i)*.8)); hit(length(p-vec3(-.18+.28*float(i-1),.22+h,.25))-.075,3.); } return r; }""" + PLAIN, (-15, 6, 0), (12, 1.5), "محادثة"),
    "play": ("""vec2 map(vec3 p){ vec2 r=vec2(1e9,0); hit(ext(box2(p.xy,vec2(1.0,.70),.26),p.z,.14,.06),0.); hit(ext(tri2(p.xy*vec2(1,1)-vec2(.05,0),.52)-.03,p.z-.12,.06,.03)*.9,3.); return r; }""" + PLAIN, (-18, 7, 0), (15, 1.5), "تشغيل"),
    "gift": ("""vec2 map(vec3 p){ p=p*1.14+vec3(0,.06,0); vec2 r=vec2(1e9,0); hit(box(p-vec3(0,-.36,0),vec3(.68,.54,.68),.04),20.); vec3 q=p-vec3(0,.30+.42*k,0); q.xy=rot(.30*k)*q.xy; hit(box(q,vec3(.74,.13,.74),.04),20.); vec3 b=vec3(abs(q.x)-.20,q.y-.28,q.z); b.xy=rot(.6)*b.xy; b.y*=1.35; hit(tor(b,.17,.05)*.7,3.); hit(length(q-vec3(0,.17,0))-.085,3.); r.x/=1.14; return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ if(id==20){ a=Mat(hot,.5,0.,0.); vec3 m=abs(p*1.14); if((abs(n.y)<.6?min(abs(n.x)>.5?m.z:9.,abs(n.z)>.5?m.x:9.):min(m.x,m.z))<.105) a.c=PALE; } }""", (-30, 17, 0), (10, 0), "هدية"),
    "star": ("""float st(vec2 p){ const vec2 a=vec2(.809,-.5878),b=vec2(-.809,-.5878); p.x=abs(p.x); p-=2.*max(dot(a,p),0.)*a; p-=2.*max(dot(b,p),0.)*b; p.x=abs(p.x); p.y-=.98; vec2 c=.62*vec2(-b.y,b.x)-vec2(0,1); float h=clamp(dot(p,c)/dot(c,c),0.,.98); return length(p-c*h)*sign(p.y*c.x-p.x*c.y); }
vec2 map(vec3 p){ float d=st(p.xy)+.02; vec2 w=vec2(max(d+.24,0.),p.z*1.05); return vec2((length(w)-.27)*.75,0); }""" + PLAIN, (-10, 5, 6), (12, 3), "نجمة"),
    "chip": ("""vec2 map(vec3 p){ vec2 r=vec2(1e9,0); hit(ext(box2(p.xy,vec2(.74),.06),p.z,.10,.03),20.); vec2 q=abs(p.xy); if(q.y>q.x) q=q.yx; q.y=abs(q.y); float i=clamp(floor(q.y/.2),0.,2.); hit(box(vec3(q.x-.86,q.y-.2*i-.1,p.z+.03),vec3(.16,.042,.028),.012),4.); return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ if(id==20&&n.z>.6){ if(box2(p.xy,vec2(.56),.05)<0.){ a=Mat(hot,.5,0.,0.); face(p.xy/1.04+.5,a); } if(length(p.xy-vec2(-.64,.64))<.035) a.c=PALE; } }""", (-20, 10, 0), (13, 1.5), "شريحة"),
    "bag": ("""vec2 map(vec3 p){ p.y+=.07; vec2 r=vec2(1e9,0); float g=.06*(p.y+.2); hit(box(p-vec3(0,-.22,0),vec3(.70-g*.6,.68,.32-g),.03)*.95,20.); vec3 q=vec3(p.x,p.y-.46,abs(p.z)-.22); hit(q.y>0.?tor(q*vec3(1,.75,1),.28,.030)*.8:cap(vec3(abs(q.x),q.yz),vec3(.28,-.12,0),vec3(.28,0,0),.030),5.); return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ if(id==20){ a=Mat(hot,.45,0.,0.); if(n.z>.6) face(vec2(p.x/1.0+.5,(p.y+.33)/1.0+.5),a); } }""", (-24, 9, 0), (12, 1), "كيس تسوق"),
    "magnet": ("""vec2 map(vec3 p){ vec2 r=vec2(1e9,0); vec3 q=p-vec3(0,-.18,0); float d=q.y<0.?abs(length(q.xy)-.52)-.21:abs(abs(q.x)-.52)-.21; d=max(d,q.y-.92); hit(ext(d,p.z,.20,.05),20.); return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ a=Mat(p.y>.42?PALE:hot,.6,0.,0.); }""", (-20, 8, 14), (12, 3), "مغناطيس"),
    "megaphone": ("""vec2 map(vec3 p){ p-=vec3(-.10,.12,0); vec2 r=vec2(1e9,0); float u=clamp((p.x+.45)/1.25,0.,1.), R=mix(.20,.72,u*u*.45+u*.55), l=length(p.yz); hit(max(abs(l-R)-.035,abs(p.x-.175)-.625)*.72,0.); hit(tor(vec3(p.zy,p.x-.80),.72,.05),3.); hit(max(l-.27,abs(p.x+.58)-.17),1.); hit(max(l-.16,abs(p.x+.80)-.07),5.); hit(length(p-vec3(.10,0,0))-.17,3.);
 hit(cap(p,vec3(-.52,-.2,0),vec3(-.42,-.78,0),.10,.085),1.); return r; }""" + PLAIN, (-34, 6, 12), (10, 3), "مكبر صوت"),
    "lock": ("""vec2 map(vec3 p){ vec2 r=vec2(1e9,0); hit(box(p-vec3(0,-.42,0),vec3(.68,.54,.24),.12),20.); vec3 q=p-vec3(0,.30+.26*k,0); if(k>.0) { q.xz-=vec2(.40,0); q.xz=rot(.9*k)*q.xz; q.xz+=vec2(.40,0);} hit(q.y>0.?tor(q,.40,.095):cap(vec3(abs(q.x),q.yz),vec3(.40,-.30,0),vec3(.40,0,0),.095),4.); return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ if(id==20){ a=Mat(hot,.6,0.,0.); vec2 q=p.xy-vec2(0,-.36); if(n.z>.5&&min(length(q)-.10,max(abs(q.x)-.045+.02*q.y,max(q.y,-q.y-.28)))<0.) a=Mat(INK,.2,0.,0.); } }""", (-18, 7, 0), (13, 1.5), "قفل"),
    "rocket": ("""vec2 map(vec3 p){ p.y-=.05; vec2 r=vec2(1e9,0); float l=length(p.xz), R=.36*sqrt(max(0.,1.-pow(clamp(p.y/1.0,0.,1.),2.)))*(1.-.22*smoothstep(0.,-.7,p.y)); hit(max(max(l-R,p.y-.985),-p.y-.62)*.62,p.y>.52?0.:3.); float a=atan(p.z,p.x); a=mod(a+1.0472,2.0944)-1.0472; vec3 q=vec3(l*cos(a),p.y,l*sin(a)); float f=max(max(q.x-.62,-(q.y+.92-.35*(q.x-.3))),q.y+.18+1.05*(q.x-.28)); hit(max(f,abs(q.z)-.035)*.75,0.);
 hit(cyl(p-vec3(0,-.68,0),.20,.08,.02),1.); hit(tor(p-vec3(0,.22,.34),.13,.035),4.); hit(cylz(p-vec3(0,.22,.30),.12,.06,.02),5.); return r; }""" + PLAIN, (12, 6, 16), (16, 3), "صاروخ"),
    "target": ("""vec2 map(vec3 p){ vec2 r=vec2(1e9,0); hit(cylz(p,1.0,.10,.04),20.); vec3 q=p; float f=1.2*(1.-k); vec3 d=normalize(vec3(.45,.42,1.)); hit(cap(q,d*(.10+f),d*(1.15+f),.030),5.); vec3 e=d*(1.15+f); for(int i=0;i<2;i++){ vec3 u=i==0?normalize(cross(d,vec3(0,1,0))):vec3(0); if(i==1) u=normalize(cross(d,normalize(cross(d,vec3(0,1,0))))); vec3 z=q-e; float a=dot(z,d), b=abs(dot(z,u)), c=dot(z,normalize(cross(d,u))); hit(max(max(abs(a+.1)-.16,b-.13),abs(c)-.012),0.); } return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ if(id==20){ float l=length(p.xy); a=Mat(l<.20||(l>.42&&l<.62)||l>.82?hot:PALE,.4,0.,0.); } }""", (18, 6, 0), (8, 0), "هدف"),
    "truck": ("""vec2 map(vec3 p){ p.y-=.05; p.x+=.04; vec2 r=vec2(1e9,0); hit(box(p-vec3(-.30,.14,0),vec3(.72,.50,.42),.05),20.); float c=box(p-vec3(.72,-.08,0),vec3(.30,.30,.40),.07); c=max(c,dot(p.xy-vec2(.86,.18),normalize(vec2(1.,.7)))-.10); hit(c,3.); hit(box(p-vec3(.10,-.42,0),vec3(.98,.05,.36),.02),1.); vec3 w=vec3(abs(p.x-.05)-.62,p.y+.50,abs(p.z)-.36); hit(cylz(w,.21,.09,.04),5.); hit(cylz(w-vec3(0,0,.07),.10,.04,.02),2.); hit(box(p-vec3(1.0,-.24,0),vec3(.03,.04,.30),.01),0.); return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ if(id==20){ a=Mat(hot,.5,0.,0.); if(n.z>.6) face(vec2((p.x+.34)/1.2+.5,(p.y-.19)/.8+.5),a); } if(id==3&&n.z>.6&&box2(p.xy-vec2(.66,.12),vec2(.17,.10),.03)<0.) a=Mat(INK,.8,0.,0.); }""", (28, 10, 0), (8, 0), "توصيل"),
    "house": ("""vec2 map(vec3 p){ p*=1.2; vec2 r=vec2(1e9,0); hit(box(p-vec3(0,-.42,0),vec3(.70,.50,.60),.03),20.); vec2 q=vec2(abs(p.x),p.y-.86); float f=max(dot(q,normalize(vec2(.80,1.))),-dot(q,normalize(vec2(.80,1.)))-.15); hit(max(max(f,abs(p.z)-.72),-(p.y+.02))*.95,0.); hit(max(max(max(dot(q,normalize(vec2(.80,1.)))+.1,abs(p.z)-.58),-(p.y-.0)),abs(p.x)-.7),3.); hit(box(p-vec3(.42,.72,-.1),vec3(.10,.26,.10),.02),2.); r.x/=1.2; return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ p*=1.2; if(id==20){ a=Mat(PALE,.3,0.,0.); if(n.z>.6){ if(box2(p.xy-vec2(-.24,-.60),vec2(.16,.30),.03)<0.) a.c=hot; vec2 w=p.xy-vec2(.32,-.36); if(box2(w,vec2(.19,.19),.02)<0.) a.c=min(abs(w.x),abs(w.y))<.015?PALE:INK; } } }""", (-28, 12, 0), (9, 0), "بيت"),
    "tooth": ("""vec2 map(vec3 p){ p.y+=.06; vec2 q=vec2(abs(p.x),p.z); float b=1e9; vec3 s=vec3(abs(p.x)-.30,p.y-.40,abs(p.z)-.20); b=smin(b,length(s)-.40,.2); b=smin(b,cap(p,vec3(0,.30,0),vec3(0,-.10,0),.56,.46),.2); vec3 u=vec3(abs(p.x),p.yz); b=smin(b,cap(u,vec3(.30,-.05,0),vec3(.36,-.86,0),.30,.10),.16); return vec2(b*.9,20.); }
void look(int id,vec3 p,vec3 n,inout Mat a){ a=Mat(vec3(.90,.90,.88),.8,0.,.06); }""", (-14, 7, 0), (14, 2), "سن"),
    "book": ("""vec2 map(vec3 p){ vec2 r=vec2(1e9,0); hit(box(p-vec3(0,0,.17),vec3(.72,.98,.03),.02),20.); hit(box(p-vec3(0,0,-.17),vec3(.72,.98,.03),.02),0.); hit(box(p-vec3(-.70,0,0),vec3(.035,.98,.19),.03),0.); hit(box(p-vec3(.0,0,0),vec3(.67,.93,.15),.01),21.); return r; }
void look(int id,vec3 p,vec3 n,inout Mat a){ if(id==20){ a=Mat(hot,.5,0.,0.); if(n.z>.6){ face(vec2(p.x/1.2+.5,p.y/1.2+.5),a); } } if(id==21) a=Mat(PALE*(fract(p.z*46.)>.5?1.:.72),.1,0.,0.); }""", (24, 8, -5), (12, 2), "كتاب"),
}
BOUND = {"pillars": 2.6, "target": 2.6, "tag": 2.1, "hook": 2.1, "mic": 1.8, "camera": 1.7}
STEP = {"pillars": .9}
BIG = {"pillars"}  # these run out of their picture on purpose


def rotation(yaw, pitch, roll):
    a, b, c = (math.radians(v) for v in (yaw, pitch, roll))
    y = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    x = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return z @ x @ y


def linear(c): return tuple((int(c[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5))


class Studio:
    """One OpenGL context with the programs and targets of the things that were asked for."""

    def __init__(self):
        from .gl import FULL, context
        self.c, self.vs = context(), FULL
        self.progs, self.targets, self.decals = {}, {}, {}
        self.none = self.c.texture((1, 1), 4, b"\0" * 4)

    def program(self, name):
        if name not in self.progs:
            body = THINGS[name][0]
            code = f"#version 330\n#define R0 {BOUND.get(name, 1.6)}\n#define STEP {STEP.get(name, .92)}\n" + HEAD + DECAL + body + TAIL
            p = self.c.program(vertex_shader=self.vs, fragment_shader=code)
            self.progs[name] = p, self.c.vertex_array(p, [])
        return self.progs[name]

    def target(self, n):
        if n not in self.targets:
            while len(self.targets) > 6:
                _, (t, f) = self.targets.popitem()
                f.release(), t.release()
            t = self.c.texture((n, n), 4)
            self.targets[n] = t, self.c.framebuffer([t])
        return self.targets[n][1]

    def decal(self, px):
        key = hashlib.sha1(px.tobytes()).hexdigest()
        if key not in self.decals:
            while len(self.decals) > 8:
                self.decals.pop(next(iter(self.decals))).release()
            t = self.c.texture((px.shape[1], px.shape[0]), 4, np.ascontiguousarray(px).tobytes())
            t.build_mipmaps()
            t.repeat_x = t.repeat_y = False
            self.decals[key] = t
        return self.decals[key]

    def draw(self, name, n, turn, k, T, hot, V, decal=None):
        p, vao = self.program(name)
        f = self.target(n)
        f.use()
        self.c.viewport = (0, 0, n, n)
        self.c.disable(3042)
        tex = self.decal(decal) if decal is not None else self.none
        tex.use(0)
        # the light of the studio pales a strong colour: it goes in as what comes out as the brand's own
        for u, v in (("px", float(n)), ("T", float(T)), ("k", float(k)), ("hot", tuple(-math.log(1 - min(v, .93)) / 1.50 for v in hot)), ("V", tuple(map(float, V))), ("D", 0), ("decal", float(decal is not None))):
            if u in p:
                p[u].value = v
        p["Q"].write(rotation(*turn).T.astype("f4").tobytes())
        vao.render(4, vertices=3)
        return np.ascontiguousarray(np.frombuffer(f.read(components=4), np.uint8).reshape(n, n, 4)[::-1])


@functools.lru_cache(1)
def studio(): return Studio()


def draw(name, n, hot, yaw=0.0, pitch=0.0, roll=0.0, k=0.0, T=0.0, V=(0, 0, 0), decal=None):
    """One picture, n x n, RGBA uint8 premultiplied. yaw, pitch, roll are added to the way the thing stands."""
    y, p, r = THINGS[name][1]
    s = studio()
    with s.c:  # a film can also draw places of style 21, in a context of their own
        return s.draw(name, n, (y + yaw, p + pitch, r + roll), k, T, linear(hot), V, decal)
