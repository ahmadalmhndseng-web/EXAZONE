"""Draws the worlds of style 23 on the processor: sun with shadows, lamps, sky, water that mirrors, soft shade in corners, a lens with depth and movement."""
import math

import numpy as np

from .gl import FULL, context, look, persp

LAMPS = 8
NONE = (0., 0., 0., 0.)
SKY = """
uniform vec3 top,hor,low,sunc,sund,disc; uniform vec4 sk; uniform float T; /* sk: stars, clouds, size of the sun or moon, how much it is a moon */
float h1(vec3 p){ p=fract(p*.3183099+.1); p*=17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
float n3(vec3 x){ vec3 i=floor(x),f=fract(x); f=f*f*(3.-2.*f);
 return mix(mix(mix(h1(i),h1(i+vec3(1,0,0)),f.x),mix(h1(i+vec3(0,1,0)),h1(i+vec3(1,1,0)),f.x),f.y),mix(mix(h1(i+vec3(0,0,1)),h1(i+vec3(1,0,1)),f.x),mix(h1(i+vec3(0,1,1)),h1(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fb(vec3 p){ return n3(p)*.5+n3(p*2.1+7.)*.28+n3(p*4.3+3.)*.14; }
vec3 base(vec3 d){ float y=d.y; vec3 c=y>0.?mix(hor,top,1.-exp(-y*2.6)):mix(hor,low,1.-exp(y*5.)); float s=max(dot(d,normalize(disc)),0.); return c+sunc*max(hor.r,max(hor.g,hor.b))*(pow(s,5.)*.07+pow(s,40.)*.22)*step(.001,sk.z); }
vec3 sky(vec3 d){ vec3 c=base(d);
 if(sk.x>0.&&d.y>-.15){ vec3 q=d*70.; vec3 i=floor(q); float r=h1(i); vec3 f=fract(q)-.5-(vec3(h1(i+3.),h1(i+7.),h1(i+11.))-.5)*.6; float b=step(.86,r)*smoothstep(.16,.0,length(f)); c+=sk.x*b*(1.2+1.2*sin(T*2.+r*400.))*vec3(1.,.95,.85)*1.6; 
  vec3 m=normalize(vec3(.5,.45,.3)); float band=exp(-pow(dot(d,m)*3.2,2.)); c+=sk.x*band*fb(d*5.)*vec3(.10,.09,.16); }
 if(sk.z>0.){ float a=acos(clamp(dot(d,normalize(disc)),-1.,1.)); float k=smoothstep(sk.z,sk.z*.94,a); vec3 body=sunc*2.2; if(sk.w>.5) body=vec3(1.9,1.75,1.45)*(.72+.4*fb(d*26.)); if(sk.w>1.5){ vec3 u=normalize(cross(disc,vec3(0,1,0))); float b=acos(clamp(dot(d,normalize(normalize(disc)+u*sk.z*.62+vec3(0,sk.z*.24,0))),-1.,1.)); k*=smoothstep(sk.z*.84,sk.z*.9,b); } c=mix(c,body,k); c+=sunc*.16*exp(-a/sk.z*.8); }
 if(sk.y>0.&&d.y>.0){ vec2 u=d.xz/(d.y+.16); float f=fb(vec3(u*.9+T*.01,T*.015)); float k=smoothstep(.40,.72,f)*sk.y*smoothstep(0.,.16,d.y); vec3 lit=mix(hor*1.12,vec3(1.)*max(max(hor.r,hor.g),hor.b),.25)+sunc*.06; c=mix(c,mix(lit,mix(top,hor,.5),smoothstep(.5,.85,f)*.7),k*.85); }
 return c; }
"""
GROW = """
uniform mat4 PV; uniform float T,head,still,clipy,flip; uniform mat4 M;
in vec3 p,n,c; in float m; in vec3 foot,g; out vec3 wp,wn,col; flat out int mat;
void main(){ float a=(foot.z-head)/3.2; float k=still>.5||g.x<=0.?1.:clamp(a,0.,1.); vec3 q=p;
 if(g.x>.75&&k<1.){ float s=k<=0.?0.:1.+2.2*pow(k-1.,3.)+1.2*pow(k-1.,2.); float r=clamp(k*1.6,0.,1.); r=r*r*(3.-2.*r); q=foot+(p-foot)*vec3(r,s,r); }
 else if(g.x>0.&&k<1.) q=foot+(p-foot)*(k*k*(3.-2.*k));
 if(g.y>0.){ float w=sin(T*1.25+g.z)+.4*sin(T*2.3+g.z*1.7); q+=vec3(w,.35*cos(T*1.1+g.z),.4*w)*g.y; }
 vec4 w=M*vec4(q,1.); wp=w.xyz; wn=mat3(M)*n; col=c; mat=int(m+.5); if(flip!=0.) w.y=2.*flip-w.y; gl_Position=PV*w; gl_ClipDistance[0]=clipy>-900.?wp.y-clipy:1.; if(k<=0.) gl_Position=vec4(2.,2.,2.,1.); }"""
LIGHT = """
uniform vec3 eye,amb,gnd; uniform sampler2DShadow SH; uniform mat4 SM; uniform vec4 fog; uniform vec4 lp[8]; uniform vec4 lc[8]; uniform float beat,sea,surf; uniform int lamps;
/* fog: how thick, where it begins, how thick low down, the height of the ground */
float shade(vec3 p,vec3 n){ vec4 q=SM*vec4(p+n*.05,1.); vec3 s=q.xyz*.5+.5; if(any(greaterThan(abs(s-.5),vec3(.495)))) return 1.; float r=0.; float a=6.283*h1(floor(p*90.)); mat2 R=mat2(cos(a),-sin(a),sin(a),cos(a));
 for(int i=0;i<6;i++){ float u=(float(i)+.5)/6.; float b=float(i)*2.4; r+=texture(SH,vec3(s.xy+R*vec2(cos(b),sin(b))*sqrt(u)*.0022,s.z-.0012)); } return r/6.; }
vec3 lit(vec3 p,vec3 n,vec3 v,vec3 alb,float gloss,float metal,float wrap){
 float nl=dot(n,sund); float sh=nl>-wrap?shade(p,n):0.; vec3 L=sunc*max((nl+wrap)/(1.+wrap),0.)*sh; vec3 A=mix(gnd,amb,n.y*.5+.5); vec3 h=normalize(sund+v); float sp=pow(max(dot(n,h),0.),mix(8.,220.,gloss*gloss))*mix(.05,3.,gloss*gloss)*sh; vec3 S=sunc*sp;
 for(int i=0;i<lamps;i++){ vec3 d=lp[i].xyz-p; float r=dot(d,d); if(r>144.) continue; d/=sqrt(r)+1e-4; float a=lc[i].w/(1.+r*.55)*smoothstep(144.,40.,r); L+=lc[i].rgb*a*max((dot(n,d)+wrap+.15)/(1.15+wrap),0.); S+=lc[i].rgb*a*pow(max(dot(n,normalize(d+v)),0.),mix(8.,160.,gloss*gloss))*mix(.04,2.,gloss*gloss); }
 if(sea>.5){ float w=pow(1.-abs(n3(vec3(p.xz*.7+p.y*.2,T*.7))*2.-1.),5.)+pow(1.-abs(n3(vec3(p.zx*1.1+4.,T*.8))*2.-1.),6.); L+=sunc*w*max(n.y+.35,0.)*.5; }
 float f=pow(1.-max(dot(n,v),0.),5.); vec3 e=vec3(0); if(gloss>.3){ vec3 r=reflect(-v,n); float w=smoothstep(.35,.75,n3(r*2.3+1.7)); e=base(r)*(.25+.85*w)+sunc*(smoothstep(.80,.93,dot(r,normalize(sund+vec3(0,.2,.45))))*.75+smoothstep(.62,.80,r.y)*.30+smoothstep(.10,.0,abs(r.x+.35*r.y-.42))*.22); }
 vec3 dif=alb*(L+A)*(1.-metal*.75); vec3 spc=mix(vec3(1.),alb*1.25,metal)*(S+e*mix(gloss*(.05+.6*f),1.,metal)); return dif+spc; }
vec3 air(vec3 c,vec3 p){ vec3 d=p-eye; float r=length(d); d/=r; float k=1.-exp(-pow(max(r-fog.y,0.)*fog.x,1.4)); k=max(k,fog.z*(1.-exp(-max(r-3.,0.)*.09))*exp(-max(p.y-fog.w,0.)*.55)); return mix(c,base(vec3(d.x,d.y*.35+.03,d.z)),clamp(k,0.,1.)); }
"""
EDGE = """
uniform vec4 ball; uniform float part; uniform vec3 ember;
float edge(vec3 p){ if(part<.5) return 9.; float d=length(p-ball.xyz)-ball.w+(fb(p*.9)-.45)*2.6+(n3(p*5.)-.5)*.5; return part<1.5?-d:d; } /* part: 1 only inside the ball, 2 only outside */
"""
WORLD = "#version 330\nin vec3 wp,wn,col; flat in int mat; uniform float still; out vec4 o; uniform sampler2D MIR; uniform vec2 px; uniform vec3 water; uniform vec4 free; uniform float freez;" + SKY + LIGHT + EDGE + """
vec2 wall(vec3 p,vec3 n){ vec3 a=abs(n); return a.y>.6?p.xz:a.x>a.z?p.zy:p.xy; }
void main(){ float eg=edge(wp); if(eg<0.) discard; if(free.z>0.&&wp.z>freez&&eye.z>wp.z){ vec2 u=eye.xy+(wp.xy-eye.xy)*(eye.z-freez)/(eye.z-wp.z); vec2 k=abs(u-free.xy); if(k.x<free.z&&k.y<free.w) discard; } vec3 n=normalize(wn),v=normalize(eye-wp),a=col; if(dot(n,v)<0.&&mat!=7) n=-n; float gl=.25,me=0.,wr=.1; vec3 em=vec3(0); vec2 q=wall(wp,n); float D=length(eye-wp); float fine=1.-smoothstep(9.,26.,D);
 if(mat==1){ gl=.82; me=1.; n=normalize(n+(vec3(n3(wp*9.),n3(wp*9.+5.),n3(wp*9.+9.))-.5)*.10*fine); }
 else if(mat==2){ float g=n3(vec3(q.x*1.3,q.y*13.,1.))+.5*n3(vec3(q.x*4.,q.y*46.,3.)); a*=.62+.5*g; float s=fract(q.y*.8); a*=mix(1.,smoothstep(0.,.025,s)*smoothstep(1.,.975,s)*.6+.4,fine); gl=.42; }
 else if(mat==3){ vec2 b=q*vec2(1.9,5.2); float r=floor(b.y); b.x+=.5*mod(r,2.); vec2 f=fract(b); float e=smoothstep(.0,.07,f.x)*smoothstep(1.,.93,f.x)*smoothstep(.0,.16,f.y)*smoothstep(1.,.84,f.y); float k=h1(vec3(floor(b.x),r,2.)); a*=mix(1.,mix(.62,.72+.5*k,e),fine*.8+.2); a*=.85+.3*n3(wp*2.); gl=.05; n=normalize(n+vec3(0.,(f.y-.5)*(1.-e)*.8*fine,0.)); }
 else if(mat==4){ a*=.82+.34*fb(wp*1.7); gl=.05; }
 else if(mat==5){ float k=n3(wp*7.); a*=.45+.7*k; a=mix(a,a*vec3(1.25,1.05,.6),n3(wp*2.3)*.6); a=mix(vec3(dot(a,vec3(.3,.59,.11))),a,.88); wr=.45; gl=.18; em=a*sunc*.10*max(dot(-v,sund),0.); }
 else if(mat==6){ em=a*(1.+.35*beat); a*=.2; }
 else if(mat==8){ a*=.9+.15*sin(q.x*60.)*fine; wr=.4; gl=.05; }
 else if(mat==9){ vec2 b=q*.9; vec2 f=fract(b); float e=smoothstep(0.,.03,f.x)*smoothstep(1.,.97,f.x)*smoothstep(0.,.03,f.y)*smoothstep(1.,.97,f.y); a*=mix(.55,1.,mix(1.,e,fine))*(.75+.4*h1(vec3(floor(b),1.))+.2*n3(wp*4.)); gl=.45; }
 else if(mat==10){ wr=.5; gl=.4; a*=.94+.1*n3(wp*3.); }
 else if(mat==11){ wr=.4; gl=.3; a*=.93+.1*n3(wp*2.); em+=vec3(1.)*step(.985,h1(floor(wp*30.)))*.6*fine; }
 else if(mat==12){ float r=sin(wp.x*3.+wp.z*7.+3.*n3(wp*.6)); n=normalize(n+vec3(.10,0,.22)*cos(wp.x*3.+wp.z*7.+3.*n3(wp*.6))*fine*.6); a*=.92+.08*r; wr=.25; gl=.1; }
 else if(mat==13){ wr=.7; gl=0.; n=normalize(n+(vec3(n3(wp*2.2),n3(wp*2.2+5.),n3(wp*2.2+9.))-.5)*.7); float f=1.-max(dot(n,v),0.); em=sunc*.12*f*f+amb*.18; }
 else if(mat==14){ gl=.86; wr=.15; }
 else if(mat==16){ vec2 b=q*5.; vec2 f=abs(fract(b)-.5); vec2 g=abs(fract(b+.5)-.5); float h=min(length(f),length(g)); float k=smoothstep(.17,.24,h); em=vec3(1.9,1.05,.42)*(1.-k)*(.6+.5*n3(wp*.7+T*.2)); a=mix(vec3(.01),a,k); gl=.3; }
 else if(mat==17){ vec2 b=q*vec2(1.25,1.); vec2 i=floor(b),f=fract(b); float w=step(.24,f.x)*step(f.x,.76)*step(.22,f.y)*step(f.y,.80); float r=h1(vec3(i,floor(wp.z*.2))); float on=step(.42,r); float bar=step(abs(f.x-.5),.03)+step(abs(f.y-.5),.025); em=vec3(2.1,1.15,.42)*w*on*(.45+r)*(1.-.8*min(bar,1.)); a*=mix(1.,.25,w)*(.85+.25*n3(wp*2.)); gl=mix(.05,.7,w); }
 else if(mat==18){ a*=.93+.08*n3(wp*6.); float l=smoothstep(.06,.02,abs(fract(q.y*7.)-.5)); a*=1.-.25*l*fine; }
 else if(mat==19){ gl=.85; wr=.6; em=a*.12; a*=.8+.4*fb(wp*2.); }
 if(mat==7){ vec2 u=wp.xz; float t=T*.8; vec3 w=vec3(n3(vec3(u*1.1,t))-n3(vec3(u*1.1+vec2(.15,0),t)),0.,n3(vec3(u*1.1,t))-n3(vec3(u*1.1+vec2(0,.15),t))); vec3 w2=vec3(n3(vec3(u*3.7+9.,t*1.7))-n3(vec3(u*3.7+vec2(9.12,9.),t*1.7)),0.,n3(vec3(u*3.7+9.,t*1.7))-n3(vec3(u*3.7+vec2(9.,9.12),t*1.7)));
  float cl=water.x; vec3 m=normalize(vec3(0,1,0)+(w*.9+w2*.45)*cl); vec2 s=gl_FragCoord.xy*px; float f=.06+.94*pow(1.-max(dot(vec3(0,1,0),v),0.),3.); vec3 r=texture(MIR,clamp(vec2(s.x,1.-s.y)*vec2(1.,-1.)+vec2(0.,1.)+m.xz*vec2(.35,.9)/(1.+D*.05),vec2(.002),vec2(.998))).rgb;
  vec3 h=normalize(sund+v); vec3 g=sunc*pow(max(dot(m,h),0.),260.)*4.; vec3 c=mix(a*(amb*.7+sunc*.12),r,clamp(f*water.y+water.z,0.,1.))+g; for(int i=0;i<lamps;i++){ vec3 d=lp[i].xyz-wp; float rr=dot(d,d); if(rr<140.) c+=lc[i].rgb*lc[i].w*pow(max(dot(m,normalize(normalize(d)+v)),0.),90.)*1.4/(1.+rr*.1); } o=vec4(air(c,wp),D); return; }
 vec3 c=lit(wp,n,v,a,gl,me,wr)+em+ember*exp(-eg*4.5)*step(.5,part); o=vec4(air(c,wp),D); }"""
THREAD_VS = """#version 330
uniform mat4 PV,M; in vec3 p,n; in vec3 c; out vec3 wp,wn,col; void main(){ vec4 w=M*vec4(p,1.); wp=w.xyz; wn=mat3(M)*n; col=c; gl_Position=PV*w; }"""
THREAD = "#version 330\nin vec3 wp,wn,col; uniform float upto,ray,tail,bright; uniform vec3 ink; out vec4 o;" + SKY + LIGHT + """
void main(){ if(col.x>upto||col.x<tail) discard; float D=length(eye-wp); float e=exp(-(upto-col.x)*1.1); if(ray>.5){ o=vec4(air(ink*(1.5+3.*e+.35*sin(col.x*2.-T*5.)),wp),D); return; }
 vec3 n=normalize(wn),v=normalize(eye-wp); float s=sin(col.x*46.+col.y*6.283*2.); n=normalize(n+v*.25*s); vec3 a=ink*(.72+.4*s); vec3 c=lit(wp,n,v,a,.2,0.,.35)+a*(.22+1.1*bright)+vec3(3.,1.3,.35)*e*e*2.; o=vec4(air(c,wp),D); }"""
WORD_VS = """#version 330
uniform mat4 PV,M; in vec3 p,n,c; in float m; sample out vec2 uv; out vec3 wp,wn,lo; flat out int side; uniform vec4 box; uniform vec2 split; uniform vec4 warp; out float away;
void main(){ vec3 q=p; away=split.x; q.y+=warp.x*sin(q.x*3.2-warp.y); q.z+=warp.x*1.6*cos(q.x*3.2-warp.y); q.x+=warp.z*(q.y-box.y); vec4 w=M*vec4(q,1.); wp=w.xyz; lo=p; wn=mat3(M)*n; uv=c.xy; side=int(m+.5); gl_Position=PV*w; }""".replace("#version 330", "#version 400")
WORD = "#version 400\nsample in vec2 uv; in vec3 wp,wn,lo; flat in int side; in float away; uniform sampler2D X; uniform float bevel,gone,shown,glow,sweep; uniform vec2 crack; uniform vec4 box; uniform int stuff; uniform vec3 ink,ink2; uniform mat4 M; uniform vec3 ember; uniform float seen; layout(location=0,index=0) out vec4 o; layout(location=0,index=1) out vec4 much;" + SKY + LIGHT + """
void main(){ if(crack.x!=0.&&crack.x*(lo.x-crack.y-.10*(abs(fract(lo.y*3.1)-.5)*4.-1.)-.12*lo.y)<0.) discard; vec3 n=normalize(wn),v=normalize(eye-wp); vec3 a=ink; float gl=.3,me=0.,wr=.15; vec3 em=vec3(0); float D=length(eye-wp); float e=0.; vec2 ts=vec2(textureSize(X,0));
 if(side<2){ vec2 d=texture(X,uv).rg; if(d.r<.5) discard; e=1.-clamp(d.g/bevel,0.,1.); vec2 s=1.5/ts; vec2 g=vec2(texture(X,uv+vec2(s.x,0)).g-texture(X,uv-vec2(s.x,0)).g,texture(X,uv-vec2(0,s.y)).g-texture(X,uv+vec2(0,s.y)).g); float L=length(g); if(L>1e-5){ g/=L; vec3 t=normalize(mat3(M)*vec3(-g,0.)); n=normalize(n*(1.-e*.72)+t*e*.85); } }
 float x=(lo.x-box.x)/(box.z-box.x); if(shown<1.){ float k=shown*1.12-.06; if(x>k) discard; em+=ember*exp(-(k-x)*22.)*step(shown,.995); }
 if(gone>0.){ float f=fb(lo*3.1)*1.12+.1*(lo.y-box.y)/(box.w-box.y); if(f<gone) discard; em+=ember*smoothstep(.07,0.,f-gone); }
 float gr=n3(lo*7.);
 float up=smoothstep(box.y,box.w,lo.y);
 if(stuff==0){ a=ink*mix(vec3(.62,.46,.40),vec3(1.12),side<2?up:up*.7); gl=.84; me=1.; n=normalize(n+(vec3(n3(lo*6.),n3(lo*6.+5.),n3(lo*6.+9.))-.5)*.10); em+=a*(.13+.12*glow); }
 else if(stuff==1){ a=ink*(.5+.8*gr); wr=.4; }
 else if(stuff==2){ a=vec3(.86,.78,.64); wr=.55; gl=.45; em+=vec3(1.,.42,.12)*.42*smoothstep(box.y,box.w,lo.y)*(.9+.1*sin(T*9.)); }
 else if(stuff==3){ float by=smoothstep(.6,4.2,.5/gl_FragCoord.w); em+=ink*(side<2?mix(1.25,2.6,1.-e):.55)*(.9+.25*glow)*mix(.22,1.,by); a*=mix(.7,.2,by); }
 else if(stuff==4){ a=ink*mix(.62,1.08,up); gl=.9; wr=.2; em+=ink*.10; }
 else if(stuff==5){ float g=n3(vec3(lo.x*1.6,lo.y*14.,1.)); a=ink*(.6+.55*g); gl=.4; }
 else if(stuff==6){ a=ink*(.78+.3*fb(lo*3.)); float k=smoothstep(.62,.70,fb(lo*5.+3.)); a*=1.-.35*k; gl=.08; }
 else if(stuff==7){ a=mix(ink,vec3(1.),.25+.4*(1.-e)); gl=.92; wr=.7; em+=ink*(.18+.3*e); }
 else if(stuff==8){ a=ink*(.93+.1*n3(lo*20.)); wr=.5; if(side<2){ em+=ink2*0.; float b=smoothstep(.035,.02,abs(texture(X,uv).g-bevel*1.5)); a=mix(a,ink2,b); } }
 else if(stuff==9){ a=ink; gl=.55; if(side<2) a=mix(ink,ink2,e*.9); em+=a*.16; }
 else if(stuff==10){ a=ink*.6; gl=.4; em+=ink*.60; }
 if(sweep>-5.) em+=mix(vec3(1.),ink,.45)*.95*exp(-pow((x+up*.22-sweep)*10.,2.));
 vec3 c=lit(wp,n,v,a,gl,me,wr)+em+a*amb*.18; if(any(isnan(c))||any(isinf(c))) c=a*amb; o=vec4(air(c,wp),D);  much=vec4(seen); }"""
SKYF = "#version 330\nin vec2 t; out vec4 o; uniform mat4 INV; uniform vec3 eye; uniform float sea;" + SKY + """
void main(){ vec4 q=INV*vec4(t*2.-1.,1.,1.); vec3 d=normalize(q.xyz/q.w-eye); vec3 c=sky(d); if(sea>.5){ float a=atan(d.x,d.y+.6); float r=pow(n3(vec3(a*9.,T*.25,1.)),3.)+.6*pow(n3(vec3(a*21.,T*.4,5.)),3.); c+=sunc*r*.9*smoothstep(-.25,.75,d.y); } o=vec4(c,200.); }"""
DEPTH_FS = "#version 330\nin vec3 wp,wn,col; flat in int mat; uniform float T; float h1(vec3 p){ return .5; } float n3(vec3 p){ return .5; } float fb(vec3 p){ return .45; }" + EDGE + "void main(){ if(mat==7||mat==13||edge(wp)<0.) discard; }"
WDEPTH = "#version 400\nsample in vec2 uv; in vec3 wp,wn,lo; flat in int side; uniform sampler2D X; uniform float gone,shown; uniform vec4 box; uniform vec2 crack; void main(){ if(crack.x!=0.&&crack.x*(lo.x-crack.y-.10*(abs(fract(lo.y*3.1)-.5)*4.-1.)-.12*lo.y)<0.) discard; if(side<2&&texture(X,uv).r<.5) discard; if((lo.x-box.x)/(box.z-box.x)>shown*1.12-.06&&shown<1.) discard; if(gone>.55) discard; }"
DUST_VS = """#version 330
uniform mat4 PV; uniform vec3 eye,span; uniform vec4 kind; uniform float T,tall,surf; out vec3 k; out float D;
/* kind: which, how big, how fast it falls, how much it drifts */
float r1(float n){ return fract(sin(n*12.9898)*43758.5453); }
void main(){ float i=float(gl_VertexID); vec3 s=vec3(r1(i+.1),r1(i+7.7),r1(i+13.3)); vec3 v=vec3(kind.w*(s.y-.5)*2.,-kind.z*(.6+.8*s.x),kind.w*(s.x-.5)); vec3 q=s*span+v*T; q.x+=sin(T*(.6+s.z)+i)*.35*kind.w; vec3 o=eye+vec3(0.,0.,-span.z*.46); q=mod(q-o+span*.5,span)-span*.5+o;
 vec4 c=PV*vec4(q,1.); D=length(q-eye); gl_Position=c; k=vec3(i,r1(i+3.1),T*(1.+2.*s.x)+i); gl_PointSize=min(kind.y*(.5+s.y)*tall/max(c.w,.3),tall*.10); if(D<.7||(kind.x>5.5&&q.y>surf)) gl_Position=vec4(2.); }"""
DUST = """#version 330
in vec3 k; in float D; uniform vec4 kind; uniform vec3 ink; out vec4 o;
void main(){ vec2 q=gl_PointCoord*2.-1.; float r=length(q),a=0.; vec3 c=ink; int m=int(kind.x+.5);
 if(m==1) a=.8*smoothstep(1.,.0,r)*.55;                                                     /* dust in the light */
 else if(m==2){ float s=sin(k.z),co=cos(k.z*.7); q=mat2(co,-s,s,co)*q; q.x/=max(.25,abs(cos(k.z*1.3))); a=smoothstep(.95,.8,length(q*vec2(1.,1.7))+.18*q.x); c*=.75+.5*k.y; } /* petals, leaves */
 else if(m==3) a=smoothstep(1.,.35,r)*.9;                                                /* snow */
 else if(m==4){ a=smoothstep(.055,.0,abs(q.x))*smoothstep(1.,.5,abs(q.y))*.5; }           /* rain */
 else if(m==5){ float t=.5+.5*sin(k.z*3.); a=(exp(-r*r*7.)+.5*exp(-abs(q.x)*16.)*exp(-abs(q.y)*3.)+.5*exp(-abs(q.y)*16.)*exp(-abs(q.x)*3.))*t*smoothstep(1.,.7,r); c*=2.2; } /* sparkles */
 else if(m==6){ a=smoothstep(1.,.9,r)*(.10+.75*smoothstep(.62,.95,r))+.8*smoothstep(.22,.1,length(q-vec2(-.35,-.4))); }  /* bubbles */
 a*=smoothstep(.7,2.2,D)*smoothstep(30.,16.,D); if(a<.004) discard; o=vec4(c*a,a); }"""
BITS_VS = """#version 330
uniform mat4 PV; uniform vec3 eye; uniform float T,tall; uniform vec4 kind; in vec3 p,q; out vec3 k; out float D,al; /* q: how big, how clear, which */
void main(){ vec4 c=PV*vec4(p,1.); D=length(p-eye); al=q.y; k=vec3(q.z,fract(q.z*.618),T*5.+q.z); gl_Position=c; gl_PointSize=min(q.x*tall/max(c.w,.3),tall*.16); if(q.y<=0.) gl_Position=vec4(2.); }"""
BITS = DUST.replace("in float D;", "in float D,al;").replace("a*=smoothstep(.7,2.2,D)*smoothstep(30.,16.,D);", """if(m==7){ a=smoothstep(1.,.5,length(vec2(q.x*2.6,q.y)))*.95; c*=1.2; } /* a drop */
 else if(m==8){ a=exp(-r*r*5.); }                                                       /* an ember */
 else if(m==9){ vec2 h=vec2(abs(q.x)*1.15,-q.y*1.15+.28); a=smoothstep(.06,-.04,length(h-vec2(.42*clamp(h.y+.2,0.,1.),0.))-.62+.30*max(-h.y,0.)); c*=1.3; } /* a heart */
 a*=al*smoothstep(.25,.9,D);""")
SPARK = """#version 330
in vec2 t; out vec4 o; uniform vec2 at,asp; uniform float size,T,calm; uniform vec3 ink; uniform sampler2D A; uniform float dist;
void main(){ vec2 q=(t-at)*asp/size; float r=length(q); float z=texture(A,t).a; float vis=smoothstep(dist-.9,dist-.2,z); float a=atan(q.y,q.x); float s=pow(abs(sin(a*4.+T*7.)),24.)+pow(abs(sin(a*3.-T*5.)),30.); vec3 c=ink*(exp(-r*r*18.)*7.+exp(-r*3.4)*.8+(1.-calm)*s*exp(-r*2.6)*1.3); o=vec4(c*vis*step(r,3.),0.); }"""
AO = """#version 330
in vec2 t; out vec4 o; uniform sampler2D A; uniform vec2 px; uniform float foc;
float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
void main(){ float z=texture(A,t).a; if(z>60.){ o=vec4(1.); return; } float s=0.; float a0=h(gl_FragCoord.xy)*6.283; float R=min(.75*foc/z,.12); for(int i=0;i<12;i++){ float u=(float(i)+.5)/12.; float a=a0+float(i)*2.399; vec2 d=vec2(cos(a),sin(a))*sqrt(u)*R; float y=texture(A,t+d*vec2(px.x/px.y,1.)).a; float w=texture(A,t-d*vec2(px.x/px.y,1.)).a; float e=(z-y)+(z-w); s+=smoothstep(.02,.30,e*.5)*smoothstep(2.6,.7,z-min(y,w)); } o=vec4(1.-.85*s/12.); }"""
BLUR = """#version 330
in vec2 t; out vec4 o; uniform sampler2D A; uniform vec2 d; uniform float th;
void main(){ vec3 s=vec3(0); float w=0.; for(int i=-6;i<=6;i++){ float k=exp(-float(i*i)/14.); vec3 c=min(texture(A,t+d*float(i)).rgb,vec3(9.)); if(th>0.) c*=smoothstep(th,th*2.4,max(c.r,max(c.g,c.b))); s+=c*k; w+=k; } o=vec4(s/w,1.); }"""
LENS = """#version 330
in vec2 t; out vec4 o; uniform sampler2D A,S; uniform vec2 px; uniform float focus,open,dim; uniform mat4 RE; uniform vec3 eye; uniform mat4 INV; uniform float drag;
float coc(float z){ return clamp(abs(z-focus)/max(z,.3)*open,0.,1.)*(z<focus?1.35:1.)*smoothstep(.0,.9,abs(z-focus)-.5); }
float dk(float z){ return mix(1.,dim,smoothstep(focus+.8,focus+3.,z)); }
void main(){ vec4 c=texture(A,t); float z=c.a; c.rgb*=dk(z); vec3 col=c.rgb*mix(1.,texture(S,t).r,smoothstep(40.,16.,z)); vec4 q=INV*vec4(t*2.-1.,1.,1.); vec3 dir=normalize(q.xyz/q.w-eye); vec4 b=RE*vec4(eye+dir*min(z,80.),1.); vec2 mv=(t-(b.xy/b.w*.5+.5))*drag; float ml=length(mv/px.xx); { float k=smoothstep(1.2,5.,ml*.0010/px.x); mv*=k; ml*=k; } /* what stands still stays sharp */ if(ml>.05/px.x) mv*=.05/px.x/ml; float a0=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)*6.283;
 float R=max(coc(z),0.); float near=0.; for(int i=0;i<8;i++){ float a=float(i)*.785; float y=texture(A,t+vec2(cos(a),sin(a))*.022*vec2(1.,px.y/px.x)).a; if(y<focus) near=max(near,coc(y)); } R=max(R,near); vec3 s=col; float w=1.; const int N=34;
 if(R*.030/px.x<.6&&ml<.6){ o=vec4(col,0.); return; }
 for(int i=0;i<N;i++){ float u=(float(i)+.5)/float(N); float a=a0+float(i)*2.399; vec2 d=vec2(cos(a),sin(a))*sqrt(u); float mk=fract(u*7.3+a0*.159)-.5; vec2 p=t+d*R*.030*vec2(1.,px.y/px.x)+mv*mk; vec4 y=texture(A,p); y.rgb*=dk(y.a); float cy=coc(y.a); float k=y.a>z+.4?1.:smoothstep(0.,.15,cy-length(d)*R+.15); k=max(k,step(.6,ml)*.6); float l=1.+.35*max(max(y.r,y.g),y.b); s+=min(y.rgb,vec3(7.))*k*l; w+=k*l; } o=vec4(s/w,clamp(max(R,step(.6,ml)*.4)*3.,0.,1.)); }"""
FILL = """#version 330
in vec2 t; out vec4 o; uniform sampler2D A; uniform vec2 px;
void main(){ vec4 c=texture(A,t); if(c.a<.05){ o=c; return; } vec3 s=vec3(0); float w=0.; for(int y=-2;y<=2;y++) for(int x=-2;x<=2;x++){ vec4 q=texture(A,t+vec2(x,y)*px*(.7+1.1*c.a)); float k=exp(-float(x*x+y*y)*.22)*(.05+q.a); s+=q.rgb*k; w+=k; } o=vec4(mix(c.rgb,s/w,smoothstep(.05,.3,c.a)),1.); }"""
POST = """#version 330
in vec2 t; out vec4 o; uniform sampler2D A,G1,G2; uniform float T,fade,expo,warm,flash,grain; uniform vec2 px;
float h(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
vec3 film(vec3 x){ return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.); }
void main(){ vec2 c=t-.5; vec3 x=vec3(texture(A,t+c*.0012).r,texture(A,t).g,texture(A,t-c*.0012).b); x+=texture(G1,t).rgb*.11+texture(G2,t).rgb*.12; x*=expo*.86*(1.+flash); x*=1.-.46*smoothstep(.30,.82,length(c*vec2(1.05,.98))); x=film(x*.92); x=pow(x,vec3(1./2.2));
 float l=dot(x,vec3(.3,.59,.11)); x=mix(vec3(l),x,1.10); x=mix(x,x*x*(3.-2.*x),.48); x+=vec3(.022,.004,-.020)*warm*(1.-l)+vec3(.018,.008,-.022)*warm*l; x+=(h(gl_FragCoord.xy+fract(T*13.7)*311.)-.5)*grain; o=vec4(x*fade,1.); }"""


def mat(m):
    return np.asarray(m, "f4").T.tobytes()


class Stage:
    """The targets and programs for pictures of one size. Shapes go in once (heap), then picture() draws them from any place."""

    def __init__(self, w, h):
        import moderngl
        self.gl, self.c, self.w, self.h = moderngl, context(), w, h
        c = self.c
        c.enable(moderngl.DEPTH_TEST | moderngl.PROGRAM_POINT_SIZE)
        P = lambda vs, fs: c.program(vertex_shader=vs, fragment_shader=fs)
        self.p = {"world": P("#version 330\n" + GROW, WORLD), "depth": P("#version 330\n" + GROW, DEPTH_FS), "thread": P(THREAD_VS, THREAD), "word": P(WORD_VS, WORD), "wdepth": P(WORD_VS, WDEPTH), "dust": P(DUST_VS, DUST), "bits": P(BITS_VS, BITS)}
        self.p |= {k: P(FULL, v) for k, v in {"sky": SKYF, "spark": SPARK, "ao": AO, "blur": BLUR, "lens": LENS, "fill": FILL, "post": POST}.items()}
        self.full = {k: c.vertex_array(self.p[k], []) for k in ("sky", "spark", "ao", "blur", "lens", "fill", "post", "dust")}
        self.ms = c.framebuffer([c.renderbuffer((w, h), 4, samples=4, dtype="f2")], c.depth_renderbuffer((w, h), samples=4))
        self.a, self.b = self.target(w, h), self.target(w, h)
        self.s1, self.s2 = self.target(w // 2, h // 2), self.target(w // 2, h // 2)
        self.g1 = [self.target(max(2, w // 4), max(2, h // 4)) for _ in range(2)]
        self.g2 = [self.target(max(2, w // 12), max(2, h // 12)) for _ in range(2)]
        mt = c.texture((w // 2, h // 2), 4, dtype="f2")
        mt.repeat_x = mt.repeat_y = False
        self.mir = mt, c.framebuffer([mt], c.depth_renderbuffer((w // 2, h // 2)))
        self.sn = 2048 if h > 700 else 1024
        self.sh = c.depth_texture((self.sn, self.sn))
        self.sh.compare_func = "<="
        self.sh.filter = moderngl.LINEAR, moderngl.LINEAR
        self.shf = c.framebuffer(depth_attachment=self.sh)
        ot = c.texture((w, h), 3)
        self.out = c.framebuffer([ot])

    def target(self, w, h):
        t = self.c.texture((w, h), 4, dtype="f2")
        t.repeat_x = t.repeat_y = False
        return t, self.c.framebuffer([t])

    def heap(self, v, i):
        vb, ib = self.c.buffer(v.tobytes()), self.c.buffer(i.tobytes())
        return {k: self._some(k, vb, ib) for k in ("world", "depth")}

    def _some(self, k, vb, ib):
        """Only what the program reads: the driver drops the rest."""
        names, sizes = ("p", "n", "c", "m", "foot", "g"), (3, 3, 3, 1, 3, 3)
        fmt = " ".join(f"{s}f" if n in self.p[k] else f"{s * 4}x" for n, s in zip(names, sizes))
        return self.c.vertex_array(self.p[k], [(vb, fmt, *[n for n in names if n in self.p[k]])], ib)

    def wordform(self, v, i, tex):
        vb, ib = self.c.buffer(v.tobytes()), self.c.buffer(i.tobytes())
        t = self.c.texture((tex.shape[1], tex.shape[0]), 2, tex.astype("f4").tobytes(), dtype="f4")
        t.repeat_x = t.repeat_y = False
        t.filter = self.gl.LINEAR, self.gl.LINEAR
        out = {"tex": t}
        for k in ("word", "wdepth"):
            fmt = " ".join(f"{s}f" if n in self.p[k] else f"{s * 4}x" for n, s in zip(("p", "n", "c", "m"), (3, 3, 3, 1)))
            out[k] = self.c.vertex_array(self.p[k], [(vb, fmt, *[n for n in ("p", "n", "c", "m") if n in self.p[k]])], ib)
        return out

    def line(self, v, i):
        vb, ib = self.c.buffer(v.tobytes()), self.c.buffer(i.tobytes())
        return self.c.vertex_array(self.p["thread"], [(vb, "3f 3f 3f", "p", "n", "c")], ib)

    def set(self, k, **u):
        p = self.p[k]
        for n, x in u.items():
            if n in p:
                q = p[n]
                if isinstance(x, bytes):
                    q.write(x)
                else:
                    q.value = x

    def pass_(self, k, to, tex, **u):
        to.use()
        self.c.disable(self.gl.DEPTH_TEST)
        for i, (n, t) in enumerate(tex.items()):
            t.use(i)
            if n in self.p[k]:
                self.p[k][n].value = i
        self.set(k, **u)
        self.full[k].render(self.gl.TRIANGLES, vertices=3)
        self.c.enable(self.gl.DEPTH_TEST)

    def picture(self, S):
        """One picture. S holds the camera, the light, the shapes and the words: see journey.Film.state."""
        gl, c, w, h = self.gl, self.c, self.w, self.h
        c.enable(gl.DEPTH_TEST)
        c.disable(gl.BLEND)
        V, P = look(S["eye"], S["at"], (0, 1, 0), S["roll"]), persp(S["fov"], w / h, .08, 220.)
        PV, INV = P @ V, np.linalg.inv(P @ V)
        sd = np.asarray(S["light"]["sund"], float)
        mid = np.asarray(S["eye"]) + (np.asarray(S["at"]) - S["eye"]) / (np.linalg.norm(np.subtract(S["at"], S["eye"])) + 1e-6) * 8.5
        R = 15.
        LV = look(mid + sd * 40, mid, (0, 1, 0) if abs(sd[1]) < .97 else (0, 0, -1))
        LV[:2, 3] = np.round(LV[:2, 3] / (2 * R / self.sn)) * (2 * R / self.sn)  # steps of a whole point, so shadows do not swim
        SM = np.diag([1 / R, 1 / R, -1 / 40., 1.]) @ LV
        SM[2, 3] = -LV[2, 3] / 40. - 1.
        one = mat(np.eye(4))
        self.shf.use()
        self.shf.clear(depth=1.)
        self.set("depth", PV=mat(SM), M=one, T=S["T"], still=S["still"], clipy=-999., flip=0.)
        for v, part, front in S["shapes"]:
            self.set("depth", part=part, ball=S["ball"], head=front)
            v["depth"].render()
        self.set("wdepth", PV=mat(SM), X=0)
        for q in S["words"]:
            if q["gone"] < .5 and q["seen"] > .5:
                q["form"]["tex"].use(0)
                self.set("wdepth", M=mat(q["M"]), gone=q["gone"], shown=q["shown"], box=q["box"], warp=q.get("warp", NONE), crack=q.get("crack", (0., 0.)))
                q["form"]["wdepth"].render()
        L = {**S["light"], "T": S["T"], "eye": tuple(S["eye"]), "SM": mat(SM), "SH": 3, "beat": S["beat"], "surf": S["surf"], "lamps": len(S["lamps"])}
        pads = [*S["lamps"], *[((0, 0, 0), (0, 0, 0), 0.)] * (LAMPS - len(S["lamps"]))][:LAMPS]
        L["lp"] = [(*a, 1.) for a, _, _ in pads]
        L["lc"] = [(*a, b) for _, a, b in pads]
        for k in ("world", "word", "thread", "sky"):
            self.set(k, **L)
        self.sh.use(3)
        self.set("world", M=one, still=S["still"], MIR=2, water=S["water"], ball=S["ball"], ember=S["ember"])
        self.set("word", ember=S["ember"])
        self.set("thread", ray=float(S["calm"]), ink=S["thread"])

        def draw(PV, to, size, flip):
            to.use()
            to.clear(depth=1.)
            c.disable(gl.DEPTH_TEST)
            self.set("sky", INV=mat(np.linalg.inv(PV)), eye=tuple(S["eye"]) if not flip else (S["eye"][0], 2 * S["mirror"] - S["eye"][1], S["eye"][2]))
            self.full["sky"].render(gl.TRIANGLES, vertices=3)
            c.enable(gl.DEPTH_TEST)
            if flip:
                c.enable_direct(0x3000)
            self.set("world", PV=mat(PV), clipy=S["mirror"] + .02 if flip else -999., flip=0., px=(1 / size[0], 1 / size[1]), free=NONE if flip else S["free"], freez=S["freez"])
            for v, part, front in S["shapes"]:
                self.set("world", part=part, head=front)
                v["world"].render()
            if flip:
                c.disable_direct(0x3000)
            self.set("world", free=NONE)
            self.set("word", PV=mat(PV), X=0)
            for q in [] if flip and S["calm"] else S["words"]:  # a verse is never seen upside down in water
                q["form"]["tex"].use(0)
                self.set("word", M=mat(q["M"]), gone=q["gone"], shown=q["shown"], glow=q["glow"], stuff=q["stuff"], ink=q["ink"], ink2=q["ink2"], bevel=q["bevel"], box=q["box"], seen=q["seen"], warp=q.get("warp", NONE), crack=q.get("crack", (0., 0.)), sweep=q.get("sweep", -9.))
                if q["seen"] < 1:  # a whole word fades in or out: first only its depth, then its nearest face, seen through
                    to.color_mask = False, False, False, False
                    q["form"]["word"].render()
                    to.color_mask = True, True, True, True
                    c.depth_func = "<="
                    c.enable(gl.BLEND)
                    c.blend_func = (0x8589, 0x88FB)
                q["form"]["word"].render()
                if q["seen"] < 1:
                    c.disable(gl.BLEND)
                    c.depth_func = "<"
                if q.get("extra"):
                    self.set("world", M=mat(q["M"]), still=1., part=0.)
                    q["extra"]["world"].render()
                    self.set("world", M=one, still=S["still"])
            for v, M, upto, tail, bright in S["lines"]:
                self.set("thread", PV=mat(PV), M=mat(M), upto=upto, tail=tail, bright=bright)
                v.render()

        if S["mirror"] is not None:
            F = np.eye(4); F[1, 1], F[1, 3] = -1, 2 * S["mirror"]
            draw(PV @ F, self.mir[1], (w // 2, h // 2), True)
        self.mir[0].use(2)
        draw(PV, self.ms, (w, h), False)
        c.enable(gl.BLEND)
        c.blend_func = (gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE)
        self.ms.depth_mask = False
        for kind, ink, count, span in S["dust"]:
            self.set("dust", PV=mat(PV), eye=tuple(S["eye"]), span=span, kind=kind, T=S["T"], tall=float(h), surf=S["surf"], ink=ink)
            self.full["dust"].render(gl.POINTS, vertices=count)
        for kind, v, ink in S["bits"]:
            self.set("bits", PV=mat(PV), eye=tuple(S["eye"]), kind=(kind, 0., 0., 0.), T=S["T"], tall=float(h), ink=ink)
            b = self.c.buffer(v.tobytes())
            a = self.c.vertex_array(self.p["bits"], [(b, "3f 3f", "p", "q")])
            a.render(gl.POINTS)
            a.release(); b.release()
        self.ms.depth_mask = True
        c.disable(gl.BLEND)
        c.copy_framebuffer(self.a[1], self.ms)
        A = self.a[0]
        for at, big in [(S["spark"], S["sparksize"])] * (S["spark"] is not None) + S["sparks"]:
            q = PV @ [*at, 1.]
            if q[3] > .3:
                c.enable(gl.BLEND)
                c.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
                c.copy_framebuffer(self.b[1], self.a[1])
                self.pass_("spark", self.a[1], {"A": self.b[0]}, at=(q[0] / q[3] * .5 + .5, q[1] / q[3] * .5 + .5), asp=(w / h, 1.), size=min(.5, big / q[3]), T=S["T"], ink=S["sparkink"], dist=float(np.linalg.norm(np.subtract(at, S["eye"]))), calm=float(S["calm"]))
                c.disable(gl.BLEND)
        self.pass_("ao", self.s1[1], {"A": A}, px=(1 / w, 1 / h), foc=.5 / math.tan(math.radians(S["fov"]) / 2))
        self.pass_("blur", self.s2[1], {"A": self.s1[0]}, d=(1.4 / w, 0.), th=0.)
        self.pass_("blur", self.s1[1], {"A": self.s2[0]}, d=(0., 1.4 / h), th=0.)
        V0 = look(S["eye0"], S["at0"], (0, 1, 0), S["roll0"])
        self.pass_("lens", self.b[1], {"A": A, "S": self.s1[0]}, px=(1 / w, 1 / h), focus=S["focus"], open=S["open"], dim=S["dim"], RE=mat(P @ V0), INV=mat(INV), eye=tuple(S["eye"]), drag=S["drag"])
        self.pass_("fill", self.a[1], {"A": self.b[0]}, px=(1 / w, 1 / h))
        for g, src in ((self.g1, self.a[0]), (self.g2, self.g1[0][0])):
            z = g[0][0].size
            self.pass_("blur", g[1][1], {"A": src}, d=(1.1 / z[0], 0.), th=.95 if g is self.g1 else 0.)
            self.pass_("blur", g[0][1], {"A": g[1][0]}, d=(0., 1.1 / z[1]), th=0.)
        self.pass_("post", self.out, {"A": self.a[0], "G1": self.g1[0][0], "G2": self.g2[0][0]}, T=S["T"], fade=S["fade"], expo=S["expo"], warm=S["warm"], flash=S["flash"], grain=.022, px=(1 / w, 1 / h))
        return np.frombuffer(self.out.read(components=3, alignment=1), np.uint8).reshape(h, w, 3)[::-1]

    def close(self):
        self.c.release()
