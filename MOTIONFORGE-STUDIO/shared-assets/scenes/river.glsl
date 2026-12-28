#define HORZ .80
#define SUNY .125
#define NEAR 1.
#define SPEED .25
#define AMP .105
#define SPARK .55

const float HOR=HORZ;
float bo(vec2 q){vec2 b=(q-vec2(V.x,V.y))/V.z;vec2 u=vec2(b.x+.5,b.y*700./460.+60./460.);if(V.w<.5||u.x<0.||u.x>1.||u.y<0.||u.y>1.)return 0.;return texture(L,u).r;}
vec3 env(vec2 r,float text){
 float y=max(r.y,0.);vec2 sun=vec2(0.,SUNY);float d=length(r-sun);
 vec3 c=mix(vec3(1.55,.60,.20),vec3(.78,.24,.20),smoothstep(0.,.34,y));c=mix(c,vec3(.23,.12,.26),smoothstep(.22,.72,y));c=mix(c,vec3(.045,.05,.14),smoothstep(.55,1.15,y));
 float cl=fbm(vec2(r.x*1.7+t*.02,y*7.5-r.x*.6)+3.,5);cl=smoothstep(.46,.80,cl+.08*sin(y*9.));
 c=mix(c,c*.45+vec3(1.9,.62,.26)*exp(-d*1.9)+vec3(.24,.08,.12),cl*.75*smoothstep(.02,.2,y));
 c+=vec3(2.6,1.05,.30)*exp(-d*5.2)+vec3(.6,.20,.06)*exp(-d*1.7);
 float disc=smoothstep(.097,.092,d);c=mix(c,vec3(9.,4.6,1.7)*(1.-.35*smoothstep(.05,-.09,r.y-sun.y)),disc*(1.-.5*cl*smoothstep(.1,.3,y)));
 c+=stars(r*1.,34.)*smoothstep(.65,1.,y);
 c*=vec3(.60,.55,.62);vec2 sc=vec2(r.x+.5,(r.y+HOR)/1.7777778);
 if(text>.01&&sc.y<1.&&sc.x>0.&&sc.x<1.){vec3 m=texture(X,sc).rgb;vec2 a=word(m.r,sc.x,W.x),b=word(m.g,sc.x,W.y),e=word(m.b,sc.x,W.z);float k=max(max(a.x,b.x),e.x)*W.w*text;c*=1.-.35*text*W.w*smoothstep(.0,.6,textureLod(X,sc,0.).a*k);c=mix(c,vec3(2.5,2.1,1.55),k*.98);c+=vec3(3.,1.7,.7)*(a.y+b.y+e.y)*W.w*text;}
 for(int i=0;i<3;i++){float z=1.+zoom*(i==0?.05:i==1?.14:.55);vec2 u=vec2(r.x/z/1.4+.5+float(i)*.0,y/z+(i==2?-.0:0.));if(u.x<0.||u.x>1.||u.y>1.)continue;vec3 m=texture(Y,u).rgb;float k=i==0?m.r:i==1?m.g:m.b*NEAR;
  vec3 s=i==0?mix(vec3(.62,.20,.12),vec3(1.6,.62,.2),exp(-d*2.5)*.6):i==1?vec3(.17,.055,.055)+vec3(.55,.18,.05)*exp(-d*4.):vec3(.022,.012,.02);c=mix(c,s*.62,k);}
 c=mix(c,vec3(1.05,.40,.15),exp(-y*26.)*.5);
 return c;}
void main(){vec2 q=FC-vec2(.5,0.);float s=q.y-HOR;vec3 c;
 if(s>0.)c=env(vec2(q.x,s),1.);
 else{float F=1.25,H=.62,z=H*F/max(-s,.0012);vec2 p=vec2(q.x*z/F,z+t*SPEED);float w=z*z/(H*F*1080.);vec2 g=slopes(p*vec2(1.,.62),w,t,AMP);
  float spread=min(1.,z*.05);vec3 a=vec3(0);for(int i=0;i<4;i++){float j=(float(i)-1.5);vec2 r=vec2(q.x+g.x*(.05+.34*(-s))+j*.004*spread,abs(-s+g.y*(.07+.42*(-s))+j*.035*spread*(.4-s)));a+=env(r,.22*smoothstep(.75,.2,-s));}
  a*=.25;float ct=-s/sqrt(s*s+F*F)+g.y*.10;float fr=mix(.10,1.,pow(1.-sat(ct),4.2));
  c=mix(vec3(.030,.042,.060)+vec3(.05,.018,.014)*exp(s*2.),a*vec3(1.,.93,.88),fr);
  float gl=pow(sat(1.-abs(q.x+g.x*.22)/(.05+.42*(-s))),3.)*smoothstep(.30,.85,g.y*2.1+.42*n(p*vec2(9.,5.)+t));gl*=mix(1.,smoothstep(.42,.62,n(p*vec2(15.,26.)+vec2(t*.6,0.))),smoothstep(.10,.32,-s));c+=vec3(2.6,1.2,.40)*gl*SPARK*smoothstep(.52,.22,-s);
  for(int i=0;i<3;i++){float k=float(i);vec2 v=vec2(q.x/(.16-s)*(15.+6.*k)+k*7.3,(1./(.10-s)+t*SPEED*.22)*(8.+3.*k));vec2 id=floor(v),f=fract(v)-.5;float r=h1(id+k*31.),r2=h1(id+k*17.+4.);f-=(vec2(r2,h1(id+9.))-.5)*.5;
   float on=pow(max(sin(T*(2.2+3.5*r2)+r*60.),0.),10.)*step(.60,r);vec2 px=vec2(f.x*(.16-s)/(15.+6.*k),f.y*(.10-s)*(.10-s)/(8.+3.*k));float sz=.0016+.0030*(-s);
   float st=exp(-dot(px,px)/(sz*sz))+.55*exp(-abs(px.x)/(sz*3.2)-abs(px.y)/(sz*.30))+.14*exp(-abs(px.y)/(sz*2.2)-abs(px.x)/(sz*.30));
   c+=vec3(5.,2.9,1.25)*st*on*exp(-pow(q.x/(.16+.62*(-s)),2.))*SPARK*smoothstep(0.,.05,-s);}
  c=mix(c,vec3(1.05,.40,.15),exp(s*46.)*.55);
  float rb=bo(vec2(q.x+g.x*.03,2.*V.y-q.y+g.y*.03));if(q.y<V.y)c=mix(c,vec3(.03,.016,.02),rb*.82);}
 c=mix(c,vec3(.018,.010,.014),bo(q));
 o=vec4(c,1.);}
