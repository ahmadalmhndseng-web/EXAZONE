float sg(vec2 p,vec2 a,vec2 b){vec2 e=b-a;return (e.x*(p.y-a.y)-e.y*(p.x-a.x))/length(e);}
float H(vec2 p){float r=length(p),a=atan(p.y,p.x);float h=0.;
 float f=abs(mod(a+PI/8.,PI/4.)-PI/8.);vec2 k=r*vec2(cos(f),sin(f));vec2 tip=vec2(.300,0.),no=.135*vec2(cos(PI/8.),sin(PI/8.));float d=sg(k,tip,no);d=-d;d=min(d,.09);
 h=max(h,.62*min(max(-d,0.),.06)*step(r,.31));
 float ring=.017-abs(r-.352);h=max(h,sqrt(max(ring,0.)*.030));float bead=.0088-length(vec2(r-.391,(mod(a,PI/24.)-PI/48.)*r));h=max(h,sqrt(max(bead,0.)*.016));ring=.006-abs(r-.418);h=max(h,sqrt(max(ring,0.)*.012));
 float b=.068-r;if(b>0.){float pa=abs(mod(a,PI/4.)-PI/8.);h=.034+.010*sqrt(sat(b*30.));h-=.008*smoothstep(.010,.0,pa*r)*step(.02,r);h+=.012*sqrt(sat((.019-r)*60.));}
 return h;}
vec3 studio(vec3 r){float y=r.y*.5+.5;vec3 c=mix(vec3(.10,.045,.02),vec3(1.,.62,.26),smoothstep(.25,.95,y));float s=r.x*.9+r.y*.5-1.25+V.z;c+=vec3(5.,3.3,1.6)*exp(-s*s*26.);s=r.x*.7-r.y*.6+.55;c+=vec3(.5,.8,1.5)*exp(-s*s*22.)*.7;return c;}
void main(){vec2 q=FC-vec2(.5,0.),p0=q-vec2(0.,1.12);float sc=V.x;vec2 p=p0/sc;float an=V.y;p=mat2(cos(an),sin(an),-sin(an),cos(an))*p;float r=length(p0);
 float v=fbm(q*2.6+fbm(q*3.,4)*1.6,6);vec3 c=mix(vec3(.006,.018,.085),vec3(.018,.085,.36),smoothstep(.28,.72,v));c+=vec3(.20,.28,.42)*pow(sat(1.-abs(v-.52)*16.),3.)*.16;
 float fl=0.;for(int i=0;i<2;i++){float k=i==0?70.:125.;vec2 g=floor(q*k),f=fract(q*k)-.5;float rr=h1(g+float(i)*5.);vec2 cc=(vec2(h1(g+2.),h1(g+8.))-.5)*.6;fl+=pow(rr,7.)*exp(-dot(f-cc,f-cc)*42.)*(.55+.45*sin(T*2.6+rr*80.));}fl*=smoothstep(.42,.68,fbm(q*5.+3.,4));c+=vec3(3.2,1.9,.6)*fl;c*=1.25*exp(-r*r*1.1)+.12;
 float ray=fbm(vec2(atan(p0.y,p0.x)*3.2+t*.10,t*.25-r*.7),4);ray=pow(sat(ray*1.55),4.);c+=vec3(1.35,.62,.16)*ray*exp(-r*2.5)*.62*V.w;c+=vec3(1.3,.62,.18)*exp(-r*5.)*.55*V.w;
 float w=length(p);if(w<.45){float h=H(p),e=.0011;vec3 N=normalize(vec3(h-H(p+vec2(e,0.)),h-H(p+vec2(0.,e)),e*.85));N.xy=mat2(cos(an),-sin(an),sin(an),cos(an))*N.xy;N=normalize(N+.045*vec3(nd(p*46.).yz,0.));
  vec3 R=reflect(vec3(p0*.55,-1.),N);vec3 g=studio(normalize(R))*vec3(1.,.72,.34)*1.15+vec3(.13,.06,.018);float m=smoothstep(.0008,.0030,h);float sh=smoothstep(.0,.012,H(p+vec2(-.012,.016)));c*=1.-.65*sh*(1.-m);c=mix(c,g,m);}
 for(int i=0;i<16;i++){float k=float(i);vec2 g=vec2(h1(vec2(k,1.))-.5,mod(h1(vec2(k,2.))*1.8+t*(.03+.06*h1(vec2(k,3.))),1.8));g.x+=.03*sin(t+k);float z=.0016+.004*h1(vec2(k,4.));c+=vec3(1.8,1.,.35)*exp(-dot(q-g,q-g)/(z*z))*.8*V.w;}
 vec2 u=vec2(q.x+.5,q.y/1.7777778);vec3 k=texture(X,u).rgb;vec2 a=word(k.r,u.x,W.x);c=mix(c,vec3(2.4,1.75,.95),a.x*W.w);c+=vec3(3.,1.7,.6)*a.y;c=mix(c,vec3(2.1,1.45,.75),k.b*W.y*W.w);
 o=vec4(c,1.);}
