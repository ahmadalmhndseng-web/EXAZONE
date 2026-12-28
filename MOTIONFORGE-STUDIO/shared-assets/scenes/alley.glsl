const float LL=3.4;
float hh(float a,float b){return h1(vec2(a*1.37+3.1,b*2.11+7.7));}
struct Ho{float s,id,z,wx,top,dz,bz,bay;};
Ho house(vec3 p){Ho h;h.s=p.x<0.?-1.:1.;h.id=floor(p.z/LL);h.z=p.z-(h.id+.5)*LL;h.wx=1.50+.14*hh(h.id,h.s);h.top=5.5+1.4*hh(h.id,h.s+4.);h.dz=(hh(h.id,h.s+9.)>.5?1.:-1.)*.95;h.bz=-.20*h.dz;h.bay=step(.12,hh(h.id,h.s+13.));return h;}
float map(vec3 p){Ho h=house(p);float x=abs(p.x);float d=max(h.wx-x,p.y-h.top);d=max(d,-max(arch2(vec2(h.z-h.dz,p.y),.47,1.75),x-h.wx-.20));
 d=min(d,max(max(abs(x-h.wx)-.06,abs(p.y-h.top)-.07),abs(h.z)-LL));
 if(h.bay>.5){vec3 q=vec3(x-h.wx,p.y-3.50,h.z-h.bz);d=min(d,B3(q,vec3(.56,.94,1.02)));d=min(d,B3(q-vec3(0.,1.0,0.),vec3(.68,.06,1.14)));d=min(d,B3(q+vec3(0.,.40,0.),vec3(.59,.035,1.05)));d=min(d,B3(q+vec3(0.,.98,0.),vec3(.61,.05,1.07)));
  vec3 b=vec3(q.x,q.y+1.32,abs(abs(q.z)-.46)-.34);d=min(d,max(B3(b,vec3(.52,.30,.045)),(-q.x-.52-(q.y+1.02))*.707));}
 return min(d*.82,p.y+.05*smoothstep(.20,.12,x));}
vec3 nrm(vec3 p){vec2 e=vec2(.002,-.002);return normalize(e.xyy*map(p+e.xyy)+e.yyx*map(p+e.yyx)+e.yxy*map(p+e.yxy)+e.xxx*map(p+e.xxx));}
float nowAt(vec3 p){return ez((K.x-p.z+.7*(n(p.zy*2.3)-.5)+.12*p.y)*1.6);}
vec3 surf(vec3 p,inout vec3 N,out vec3 e,out float wet,out float edge){Ho h=house(p);float x=abs(p.x);e=vec3(0.);wet=0.;float m=nowAt(p);edge=exp(-pow((m-.5)*5.,2.));vec3 a,b;vec3 q=vec3(x-h.wx,p.y-3.50,h.z-h.bz);bool bay=h.bay>.5&&q.x<-.02&&abs(q.y)<1.75;float seed=h.id*3.+h.s;
 vec3 eb=vec3(0.);float pal=hh(h.id,h.s+31.);vec3 nc=pal<.33?vec3(1.,.10,.55):pal<.66?vec3(.05,.75,1.):vec3(.55,.20,1.);
 if(p.y<.03){vec2 u=p.xz*vec2(2.6,2.);u.x+=.5*mod(floor(u.y),2.);vec2 f=fract(u);float j=smoothstep(0.,.06,f.x)*smoothstep(1.,.94,f.x)*smoothstep(0.,.06,f.y)*smoothstep(1.,.94,f.y);a=mix(vec3(.17,.125,.095),vec3(.34,.25,.18),h1(floor(u)))*(.45+.55*j)*(.75+.5*fbm(p.xz*4.,3));b=vec3(.030,.034,.045)*(.7+.6*fbm(p.xz*5.,3));wet=m*(.45+.55*smoothstep(.35,.6,fbm(p.xz*1.3+4.,3)));N=normalize(N+.06*vec3(n(p.xz*9.)-.5,0.,n(p.xz*9.+7.)-.5)*(1.-.6*m));}
 else if(bay){bool front=abs(N.x)>.6;vec2 u=front?vec2(q.z,q.y):vec2(q.x+.28,q.y);
  if(abs(N.y)>.6||abs(q.y)>.92||(abs(q.y+.40)<.036))a=wood(vec2(q.y+q.x,q.z)*1.2,vec3(.13,.065,.03),vec3(.30,.155,.075));
  else if(q.y>-.36){a=lattice(vec2(u.x+1.005,q.y+.24),seed,e);e*=1.7*V.w;}else a=carved(u,seed);
  b=vec3(.045,.05,.065);
  if(abs(q.y)<.92&&abs(N.y)<.6){vec2 s=vec2(front?q.z:q.x*2.,q.y);vec2 c=floor(s*vec2(5.,6.));float w=h1(c+floor(T*1.9+pal*7.));vec3 sc=mix(nc,vec3(1.,.55,.10),step(.72,h1(c+3.)));float gr=.35+.65*w;float ad=smoothstep(.02,.0,abs(length(s*vec2(1.,1.)-vec2(.0,.12))-.34)-.05);sc=mix(sc*gr*.55,vec3(1.),ad*.85);sc*=.6+.4*sin(s.y*260.);float bo=max(abs(s.x)-.93,abs(s.y)-.84);eb=bo<0.?sc*2.1:nc*3.2*smoothstep(.09,.0,abs(bo-.035));}
 }else{float dr=arch2(vec2(h.z-h.dz,p.y),.47,1.75);vec2 u=abs(N.x)>.5?vec2(p.z,p.y):vec2(p.x,p.y);
  if(dr<0.&&x>h.wx+.12){a=doorm(vec2(h.z-h.dz,p.y),seed);b=vec3(.09,.10,.12)*(.45+.55*smoothstep(.0,.35,abs(fract(p.y*9.)-.5)));}
  else{vec4 k=brick(u);a=k.rgb;float rim=smoothstep(.13,.11,dr)*step(0.,dr);if(rim>0.){float an=p.y<1.75?p.y*7.:atan(p.y-1.75,h.z-h.dz)*5.;a=mix(a,mix(vec3(.40,.26,.15),vec3(.74,.54,.33),h1(vec2(floor(an),seed)))*(.6+.4*smoothstep(0.,.12,min(fract(an),1.-fract(an)))),rim);}
   if(p.y>h.top-.10)a*=1.1;vec2 pn=fract(p.zy*vec2(.62,.42))-.5;b=mix(vec3(.10,.105,.12),vec3(.17,.175,.19),fbm(p.zy*2.5,4))*(.6+.4*smoothstep(.5,.485,max(abs(pn.x),abs(pn.y))));b*=1.-.35*smoothstep(.45,.7,fbm(vec2(p.z*4.,p.y*.5),4));
   float ln=abs(p.y-2.42);if(x<h.wx+.02)eb+=nc*3.4*smoothstep(.030,.010,ln);}}
 e=mix(e,eb*G.x,m);return mix(a,b,m);}
vec3 light(vec3 p,vec3 N,vec3 a,float m){float ao=sat(.25+.75*map(p+N*.30)/.30)*sat(.45+.55*map(p+N*.9)/.6);float hi=ez(p.y/6.5);
 vec3 c=a*(vec3(.30,.34,.62)*(.10+.42*hi)*(.55+.45*N.y)+vec3(1.15,.45,.17)*(.10+.5*hi)*max(-N.z,0.)+vec3(.16,.08,.04))*ao;
 vec3 nw=a*(vec3(.10,.16,.36)*(.5+.5*N.y)+vec3(.15,.04,.20))*ao;float id=floor(p.z/LL);
 for(int i=-1;i<=1;i++)for(int j=0;j<2;j++){float s=j==0?-1.:1.,k=id+float(i);if(hh(k,s+21.)<.30)continue;Ho h=house(vec3(s*2.,0.,(k+.5)*LL));vec3 l=vec3(s*(h.wx-.30),2.12,(k+.5)*LL-h.dz*.35)-p;float D=length(l);l/=D;float fl=.85+.15*n(vec2(T*6.+k*5.,s));c+=a*vec3(1.,.47,.15)*3.4*V.w*fl*max(dot(N,l),0.)/(.10+D*D)*ao;}
 for(int i=-1;i<=1;i++)for(int j=0;j<2;j++){float s=j==0?-1.:1.,k=id+float(i);float pal=hh(k,s+31.);vec3 nc=pal<.33?vec3(1.,.10,.55):pal<.66?vec3(.05,.75,1.):vec3(.55,.20,1.);vec3 l=vec3(s*.75,3.4,(k+.5)*LL)-p;float D=length(l);l/=D;nw+=a*nc*3.6*G.x*(max(dot(N,l),0.)*.8+.15)/(1.+D*D);}
 return mix(c,nw,m);}
float march(vec3 ro,vec3 rd,int k,float far){float d=0.;for(int i=0;i<k;i++){float h=map(ro+rd*d);if(h<.0010*(1.+d))return d;d+=h;if(d>far)break;}return far+1.;}
void main(){vec2 q=pix();vec3 ro=vec3(K.w,V.y,V.x);vec3 rd=normalize(vec3(q.x,q.y,K.z));rd.yz=rot(V.z)*rd.yz;rd.yz=vec2(rd.y,rd.z);rd.xz=rot(-K.y)*rd.xz;
 float d=march(ro,rd,130,34.);vec3 sk=mix(dusk(rd),night(rd),sat((K.x-V.x)*.12)),c=sk;
 if(d>34.){for(int i=0;i<11;i++){float k=float(i);float sp=.10+.05*h1(vec2(k,1.));vec2 b=vec2(-.75+mod(h1(vec2(k,2.))*.9+T*sp,1.6),.36+.42*h1(vec2(k,3.))+.05*sin(T*.7+k)+.05*T*.3);vec2 w=(q-b)/(.020+.016*h1(vec2(k,4.)));float fl=sin(T*(9.+3.*h1(vec2(k,5.)))+k*2.)*.75;w=rot(.25)*w;float ax=abs(w.x);float wing=abs(w.y-ax*fl*(1.-.35*ax))-.16*(1.-ax);float body=length(w*vec2(.75,2.4))-.42;float s=min(max(wing,ax-1.),body);c=mix(c,vec3(.12,.07,.08),smoothstep(.12,.0,s)*(1.-sat((K.x-V.x)*.3)));}}
 else{vec3 p=ro+rd*d,N=nrm(p),e;float wet,ed;vec3 a=surf(p,N,e,wet,ed);float m=nowAt(p);c=light(p,N,a,m)+e;
  if(wet>.02){vec3 N2=normalize(vec3((n(p.xz*vec2(7.,3.)+T*.2)-.5)*.045,1.,(n(p.xz*vec2(7.,3.)+9.)-.5)*.045));vec3 r=reflect(rd,N2),rp=p+N2*.02;float d2=march(rp,r,46,16.);vec3 rc=night(r);if(d2<16.){vec3 p2=rp+r*d2,NN=nrm(p2),e2;float w2,e3;vec3 a2=surf(p2,NN,e2,w2,e3);rc=e2+a2*vec3(.10,.09,.2);}c+=rc*wet*(.25+.75*pow(1.-sat(dot(-rd,N2)),3.));}
  c+=vec3(3.6,1.5,.4)*ed*.9*step(.02,G.y)*(.5+n(p.zy*14.+T*3.));
  float fg=1.-exp(-pow(d*.052,1.6));vec3 fc=mix(mix(vec3(1.05,.42,.16),vec3(.30,.17,.24),sat(rd.y*2.5)),vec3(.075,.035,.16)+vec3(.02,.16,.26)*sat(1.-abs(rd.y)*5.),sat((K.x-V.x)*.10));c=mix(c,fc,fg);}
 /* lanterns */
 float id0=floor(ro.z/LL);for(int i=0;i<7;i++)for(int j=0;j<2;j++){float s=j==0?-1.:1.,k=id0+float(i);if(hh(k,s+21.)<.30)continue;Ho h=house(vec3(s*2.,0.,(k+.5)*LL));vec3 L=vec3(s*(h.wx-.30),2.12,(k+.5)*LL-h.dz*.35);float z=dot(L-ro,rd);if(z<.3||z>d+.35)continue;vec3 w=ro+rd*z-L;float m=nowAt(L),on=V.w*(1.-m);if(on<.01&&m>.5)continue;float fl=.85+.15*n(vec2(T*7.+k*5.,s));float r=length(w);float hx=length(w.xz);
  float bd=max(hx-.085+.03*w.y/.15,abs(w.y)-.15);float body=smoothstep(.006,.0,bd);vec3 lc=mix(vec3(.10,.06,.03),vec3(4.4,2.1,.62)*fl,on*smoothstep(.02,.0,abs(w.y)-.10));float bars=smoothstep(.010,.004,abs(abs(w.x*.7+w.z*.7)-.045));lc=mix(lc,vec3(.06,.035,.02),max(bars*.8,smoothstep(.095,.115,abs(w.y))));c=mix(c,lc,body*(1.-m));float cp=max(hx-.10*(1.-(w.y-.15)/.12),max(.15-w.y,w.y-.27));c=mix(c,vec3(.07,.04,.022),smoothstep(.006,.0,cp)*(1.-m));c+=vec3(1.3,.56,.17)*on*fl*(.018/(r*r+.012))*exp(-z*.05)*.55;}
 o=vec4(c,1.);}
