out vec4 o;uniform float t,T;uniform sampler2D X,Y,L;uniform vec4 C[30];uniform float zoom,op;uniform vec4 W;uniform vec4 V;
const float PI=3.14159265;
float h1(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
vec3 nd(vec2 p){vec2 i=floor(p),f=fract(p),u=f*f*f*(f*(f*6.-15.)+10.),d=30.*f*f*(f*(f-2.)+1.);float a=h1(i),b=h1(i+vec2(1,0)),c=h1(i+vec2(0,1)),e=h1(i+1.);
 return vec3(a+(b-a)*u.x+(c-a)*u.y+(a-b-c+e)*u.x*u.y,d*(vec2(b-a,c-a)+(a-b-c+e)*u.yx));}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+1.),f.x),f.y);}
const mat2 M=mat2(.8,.6,-.6,.8);
float fbm(vec2 p,int k){float a=.5,s=0.;for(int i=0;i<k;i++){s+=a*n(p);p=M*p*2.03+17.;a*=.5;}return s;}
float sat(float x){return clamp(x,0.,1.);}
float ez(float x){x=sat(x);return x*x*(3.-2.*x);}
vec3 stars(vec2 p,float k){vec3 s=vec3(0);for(int i=0;i<2;i++){vec2 g=floor(p*k),f=fract(p*k)-.5;float r=h1(g+float(i)*7.);vec2 c=(vec2(h1(g+3.),h1(g+9.))-.5)*.7;float b=pow(r,14.)*3.2;s+=b*exp(-dot(f-c,f-c)*220.)*(.75+.35*sin(T*2.5+r*90.))*mix(vec3(1.,.82,.6),vec3(.7,.85,1.),h1(g+5.));k*=1.9;}return s;}
/* a word appears from the right: x = coverage, y = the light that runs along its edge */
vec2 word(float m,float x,float p){float e=mix(1.18,-.22,p);return vec2(m*smoothstep(e,e+.16,x)*step(.001,p),m*exp(-pow((x-e-.08)/.07,2.))*step(.001,p)*step(p,.999));}
/* slopes of the water at a place on it; w = size of a pixel there */
vec2 slopes(vec2 p,float w,float time,float amp){vec2 s=vec2(0);float f=1.1,a=amp;for(int i=0;i<6;i++){vec2 q=M*p*f+vec2(time*.55,time*(.8+.12*float(i)))+float(i)*11.;vec3 g=nd(q);s+=a*g.yz/(1.+pow(f*w*1.6,2.));p=M*p;f*=1.83;a*=.80;time*=1.12;}return s;}
