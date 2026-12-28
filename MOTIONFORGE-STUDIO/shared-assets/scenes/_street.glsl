out vec4 o;uniform float t,T;uniform sampler2D X,Y;uniform vec4 V,K,G;
const float PI=3.14159265;
float h1(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+1.),f.x),f.y);}
const mat2 M2=mat2(.8,.6,-.6,.8);
float fbm(vec2 p,int k){float a=.5,s=0.;for(int i=0;i<k;i++){s+=a*n(p);p=M2*p*2.03+17.;a*=.5;}return s;}
float sat(float x){return clamp(x,0.,1.);}
float ez(float x){x=sat(x);return x*x*(3.-2.*x);}
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
float B3(vec3 p,vec3 b){vec3 d=abs(p)-b;return length(max(d,0.))+min(max(d.x,max(d.y,d.z)),0.);}
float cap(vec3 p,vec3 a,vec3 b,float r){vec3 q=p-a,e=b-a;return length(q-e*sat(dot(q,e)/dot(e,e)))-r;}
float arch2(vec2 p,float w,float y0){return p.y<y0?abs(p.x)-w:length(p-vec2(0.,y0))-w;}
vec2 pix(){return FC-vec2(.5,.8889);}
vec3 hue(float h){return clamp(abs(fract(h+vec3(0.,.667,.333))*6.-3.)-1.,0.,1.);}
/* old Baghdad brick: colour, and the height of its face in w */
vec4 brick(vec2 u){u*=vec2(4.2,13.);float row=floor(u.y);u.x+=.5*mod(row,2.);vec2 id=vec2(floor(u.x),row),f=fract(u);float e=.02+.03*h1(id+5.);
 float j=smoothstep(0.,.05+e,f.x)*smoothstep(1.,.95-e,f.x)*smoothstep(0.,.14,f.y)*smoothstep(1.,.86,f.y);float r=h1(id);
 vec3 c=mix(vec3(.42,.27,.15),vec3(.70,.50,.29),r);c*=.78+.40*n(u*vec2(7.,3.)+r*30.);c=mix(vec3(.20,.15,.11),c,j);float worn=smoothstep(.55,.8,fbm(id*vec2(.10,.045)+3.,3));c=mix(c,c*vec3(.62,.60,.62),worn*.7);return vec4(c,j*(.7+.3*r));}
vec3 wood(vec2 u,vec3 a,vec3 b){float g=fbm(vec2(u.x*22.+2.*fbm(u*vec2(3.,1.2),3),u.y*1.7),4);g=.5+.5*sin(g*22.);return mix(a,b,g*.6+.4*n(u*vec2(60.,4.)));}
/* one row of lattice windows: x along, y up from the sill; lit glass in e */
vec3 lattice(vec2 u,float seed,out vec3 e){float cw=.335;float id=floor(u.x/cw);vec2 q=vec2((fract(u.x/cw)-.5)*cw,u.y);float w=arch2(q,.130,.52);w=max(w,-q.y);
 vec3 c=wood(u.yx*1.3+seed,vec3(.17,.085,.04),vec3(.36,.19,.09));e=vec3(0.);float fr=smoothstep(.0,.012,w)*smoothstep(.034,.022,w);c*=1.+.7*fr;
 if(w<0.){float up=q.y-.52;float lat;vec3 g;if(up>0.){float a=atan(up,q.x)/PI*5.;lat=smoothstep(.10,.03,min(fract(a),1.-fract(a)))+smoothstep(.010,.004,abs(length(vec2(q.x,up))-.045));float k=mod(floor(a)+id,4.);g=k<1.?vec3(1.,.12,.06):k<2.?vec3(.10,.55,1.):k<3.?vec3(1.,.55,.05):vec3(.10,.8,.25);g*=1.1;}
  else{vec2 d=vec2(q.x+q.y,q.x-q.y)*13.;vec2 f=abs(fract(d)-.5);lat=smoothstep(.30,.40,max(f.x,f.y));lat=max(lat,smoothstep(.014,.006,abs(q.y-.26)));g=vec3(1.,.55,.20);}
  float on=.35+.65*step(.25,h1(vec2(id,seed)));e=g*(1.-min(lat,1.))*on;c=mix(vec3(.03,.02,.015),c*.8,min(lat,1.));}
 return c;}
vec3 carved(vec2 u,float seed){vec3 c=wood(u.yx*1.4+seed,vec3(.15,.075,.035),vec3(.33,.17,.08));vec2 f=abs(fract(u*vec2(3.,2.6))-.5);float d=max(f.x,f.y);c*=.55+.6*smoothstep(.48,.43,d);float r=abs(f.x+f.y-.26);c*=.75+.6*smoothstep(.02,.05,r);return c;}
vec3 doorm(vec2 u,float seed){vec3 c=wood(u+seed,vec3(.12,.075,.045),vec3(.30,.17,.085));c=mix(c,vec3(.035,.15,.16)*(.7+.6*n(u*vec2(40.,3.))),.55*smoothstep(.35,.6,fbm(u*vec2(9.,2.)+seed,3)));c*=.55+.5*smoothstep(.0,.012,abs(u.x));vec2 g=vec2(abs(u.x)-.24,mod(u.y,.36)-.18);c*=.7+.4*smoothstep(.0,.02,abs(max(abs(g.x)-.15,abs(g.y)-.13)));float st=length(vec2(mod(abs(u.x),.12)-.06,mod(u.y,.36)-.0));c=mix(c,vec3(.55,.38,.18),smoothstep(.016,.010,st));return c;}
vec3 dusk(vec3 d){float y=d.y;vec3 c=mix(vec3(1.25,.50,.17),vec3(.52,.24,.26),smoothstep(-.02,.30,y));c=mix(c,vec3(.13,.17,.32),smoothstep(.22,.70,y));c=mix(c,vec3(.035,.06,.17),smoothstep(.6,1.,y));float f=smoothstep(.45,.85,fbm(vec2(d.x*2.5+t*.03,y*6.)+3.,5));c=mix(c,vec3(1.1,.42,.24)*(1.-.7*sat(y)),f*.5*smoothstep(.95,.3,y));vec2 s=floor(d.xy*70.);c+=vec3(.9,.85,1.)*step(.985,h1(s))*exp(-dot(fract(d.xy*70.)-.5,fract(d.xy*70.)-.5)*30.)*smoothstep(.55,.9,y);return c;}
vec3 night(vec3 d){float y=max(d.y,0.);vec3 c=mix(vec3(.16,.05,.26),vec3(.012,.020,.070),smoothstep(0.,.5,y));return c+vec3(.05,.30,.45)*exp(-y*9.);}
