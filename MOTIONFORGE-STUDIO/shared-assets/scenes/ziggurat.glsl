float bx(vec3 p,vec3 b){vec3 d=abs(p)-b;return length(max(d,0.))+min(max(d.x,max(d.y,d.z)),0.);}
float dune(vec2 p){return .30*n(p*.35+2.)+.06*n(p*1.4);}
float tier(vec3 p,vec3 b,float bat,float bu){float y=clamp(p.y+b.y,0.,2.*b.y);vec3 h=b;h.xz-=y*bat;float g=smoothstep(.08,.14,abs(fract((abs(p.x)>b.x-.12?p.z:p.x)*1.6)-.5));h.xz+=bu*g*step(p.y,b.y-.10);return bx(p,h)*.82;}
float bld(vec3 p){float d=tier(p-vec3(0.,.70,0.),vec3(3.10,.70,2.15),.10,.045);d=min(d,tier(p-vec3(0.,1.70,0.),vec3(1.95,.30,1.30),.12,.035));d=min(d,tier(p-vec3(0.,2.18,0.),vec3(1.18,.19,.80),.12,.025));d=min(d,tier(p-vec3(0.,2.60,0.),vec3(.52,.24,.40),.04,.02));
 vec3 q=p;float y=max(p.y,0.);float r=max(abs(p.x)-.30,(p.y-(4.45+p.z)*.60)*.857);r=max(r,p.z-1.);r=max(r,-4.6-p.z);d=min(d,r);r=max(max(abs(p.x)-.36,(p.y-.07-(4.45+p.z)*.60)*.857),-(abs(p.x)-.29));r=max(r,p.z-1.);r=max(r,-4.6-p.z);d=min(d,r);
 r=max(abs(p.z+2.38)-.25,(p.y-(3.0-abs(p.x))*.53)*.883);d=min(d,r);
 r=bx(p-vec3(0.,.86,-2.32),vec3(.46,.86,.30));r=max(r,-max(abs(p.x)-.17,p.y-1.55));d=min(d,r);
 return max(d,-p.y-.4);}
float map(vec3 p){return min(bld(p),(p.y+.12-dune(p.xz)*smoothstep(2.,9.,length(p.xz)))*.8);}
vec3 sky(vec3 d){float y=max(d.y,0.);vec2 s=d.xy-vec2(.30,.055);float g=length(s*vec2(1.,1.25));vec3 c=mix(vec3(1.35,.50,.20),vec3(.50,.17,.24),smoothstep(0.,.32,y));c=mix(c,vec3(.075,.06,.19),smoothstep(.22,.85,y));c+=vec3(2.3,.95,.30)*exp(-g*3.6);
 float f=smoothstep(.45,.85,fbm(vec2(d.x*2.1+t*.03,y*8.)+7.,5));c=mix(c,vec3(1.5,.48,.26)*exp(-g*1.4)+vec3(.13,.06,.13),f*.65*smoothstep(.03,.18,y));c+=stars(d.xy,40.)*smoothstep(.45,.8,y)*1.4;return c*vec3(.58,.54,.62);}
void main(){vec2 q=FC-vec2(.5,.80);float k=V.x;vec3 ro=vec3(mix(-3.4,-1.9,k),mix(.75,1.75,k),mix(-9.6,-8.2,k)),ta=vec3(0.,mix(1.55,1.75,k),0.),f=normalize(ta-ro),r=normalize(cross(vec3(0,1,0),f)),u=cross(f,r);vec3 rd=normalize(q.x*r+q.y*u+1.18*f);
 float d=0.,h=1.;int i=0;for(;i<96;i++){h=map(ro+rd*d);if(h<.0012*d||d>40.)break;d+=h;}
 vec3 c=sky(rd);if(d<40.){vec3 p=ro+rd*d;vec2 e=vec2(.004,-.004);vec3 N=normalize(e.xyy*map(p+e.xyy)+e.yyx*map(p+e.yyx)+e.yxy*map(p+e.yxy)+e.xxx*map(p+e.xxx));vec3 l=normalize(vec3(.62,.30,-.52));
  float df=max(dot(N,l),0.),sh=1.,z=.05;if(df>0.)for(int j=0;j<26;j++){float m=map(p+l*z);sh=min(sh,10.*m/z);z+=clamp(m,.04,.35);if(sh<.02||z>7.)break;}sh=sat(sh);
  bool gr=bld(p)>.01;vec3 a=gr?mix(vec3(.50,.28,.15),vec3(.66,.40,.22),fbm(p.xz*2.,4)):mix(vec3(.52,.28,.15),vec3(.74,.46,.27),fbm(p.xy*3.+p.z,4));
  if(!gr){float row=abs(fract(p.y*13.)-.5);a*=.80+.26*smoothstep(.06,.2,row);a*=.82+.3*n(vec2((p.x+p.z)*7.,floor(p.y*13.)*3.));if(p.z<-2.1&&N.y>.35)a*=.55+.6*step(.4,fract(p.y*15.));a*=1.-.35*smoothstep(.4,.75,fbm(p.xy*1.3+p.z*1.1+3.,4));}
  float ao=sat(.35+.65*map(p+N*.22)/.22);c=a*(vec3(2.7,1.22,.46)*df*sh+ao*(vec3(.13,.12,.27)*(.6+.4*N.y)+vec3(.16,.065,.035)*max(-N.z*.4+.4,0.)));
  vec3 fg=sky(normalize(vec3(rd.x,.03,rd.z)));c=mix(c,fg*.9,1.-exp(-pow(d*.030,2.1)));}
 float du=fbm(vec2(q.x*2.-t*.12,q.y*4.),4);c+=vec3(.30,.12,.05)*du*exp(-pow((q.y+.18)*5.,2.))*.5;
 o=vec4(c,1.);}
