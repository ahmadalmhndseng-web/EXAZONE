float bx(vec2 p,vec2 b){vec2 d=abs(p)-b;return length(max(d,0.))+min(max(d.x,d.y),0.);}
float bx3(vec3 p,vec3 b){vec3 d=abs(p)-b;return length(max(d,0.))+min(max(d.x,max(d.y,d.z)),0.);}
float arch(vec2 p){return p.y<1.72?abs(p.x)-.62:length(p-vec2(0.,1.72))-.62;}
float mer(float x,float y,float top,float w){float f=abs(fract(x/w)-.5)*w;float st=top+.10*step(f,w*.36)+.10*step(f,w*.24)+.10*step(f,w*.12);return y-st;}
float map(vec3 p){float x=abs(p.x);float a=max(max(abs(p.z-.6)-.6,mer(p.x+.2,p.y,3.25,.40)),-arch(p.xy));a=max(a,x-2.6);float b=max(max(max(abs(x-1.62)-.60,abs(p.z-.25)-.95),mer(x-.02,p.y,3.95,.40)),-9.);return min(min(a,b)*.75,p.y);}
float ros(vec2 p,float r){float d=length(p),a=atan(p.y,p.x);float pe=r*(.72+.28*abs(cos(a*6.)));return d<r*.30?2.:d<pe?1.:0.;}
vec3 tile(vec3 p,vec3 N,out float gl){vec2 u=abs(N.z)>.5?p.xy:vec2(p.z+.37,p.y);vec2 b=u*vec2(7.5,15.);b.x+=.5*mod(floor(b.y),2.);vec2 id=floor(b),f=fract(b);float j=smoothstep(0.,.07,f.x)*smoothstep(1.,.93,f.x)*smoothstep(0.,.13,f.y)*smoothstep(1.,.87,f.y);float r=h1(id+3.);
 vec3 blue=mix(vec3(.012,.085,.26),vec3(.030,.23,.46),r);if(r>.86)blue=vec3(.045,.36,.48);vec3 c=blue;gl=1.;
 vec3 gold=vec3(.80,.47,.12)*(.75+.4*r),wh=vec3(.80,.74,.62);float A=arch(p.xy);bool fr=abs(N.z)>.5;
 if(fr&&A<.40&&abs(p.x)<1.02){if(A<.05||(A>.31&&A<.36))c=gold;else if(A<.31){float s=p.y<1.72?(p.y-1.72)*sign(p.x)*-1.:0.;float an=atan(p.y-1.72,p.x)*.80;vec2 v=vec2(p.y<1.72?p.y:an,A-.18);float w=p.y<1.72?.27:.2513;float g=ros(vec2(mod(v.x+w*.5,w)-w*.5,v.y),.10);if(g>1.5)c=vec3(.85,.52,.12);else if(g>.5)c=wh;}}
 else{float bands[4]=float[4](.34,1.32,2.30,3.10);for(int i=0;i<4;i++){float y=p.y-bands[i];if(abs(y)<.165){if(abs(y)>.128)c=gold;else{float w=.30;float g=ros(vec2(mod(u.x+.15,w)-w*.5,y),.105);if(g>1.5)c=vec3(.85,.52,.12);else if(g>.5)c=wh;}}}
  for(int i=0;i<3;i++){float y=p.y-(.83+.98*float(i));if(abs(y)<.24){float w=.52;vec2 v=vec2(mod(u.x+.26,w)-w*.5,y);float d=abs(v.x)*1.05+abs(v.y);if(d<.21&&d>.165)c=gold;else if(d<.115&&d>.085)c=wh;else if(d<.05)c=gold;}}}
 c*=mix(.35,1.,j);gl=j;return c;}
void main(){vec2 q=FC-vec2(.5,.80);float k=V.x;vec3 ro=vec3(.10*(1.-k),mix(1.05,1.42,k),mix(-5.4,1.35,k)),rd=normalize(vec3(q.x,q.y+mix(.12,.02,k),1.12));
 float d=0.,h=1.;bool out_=false;for(int i=0;i<110;i++){vec3 p=ro+rd*d;h=map(p);if(p.z>1.7||p.y>4.6&&rd.y>0.){out_=true;break;}if(h<.0009*(1.+d)||d>30.)break;d+=h;}
 if(out_||d>30.){o=vec4(0.);return;}
 vec3 p=ro+rd*d;vec2 e=vec2(.003,-.003);vec3 N=normalize(e.xyy*map(p+e.xyy)+e.yyx*map(p+e.yyx)+e.yxy*map(p+e.yxy)+e.xxx*map(p+e.xxx));float gl=0.;vec3 a;
 if(p.y<.02){vec2 b=p.xz*vec2(1.6,1.6);float g=h1(floor(b));vec2 f=fract(b);float j=smoothstep(0.,.03,f.x)*smoothstep(1.,.97,f.x)*smoothstep(0.,.03,f.y)*smoothstep(1.,.97,f.y);a=mix(vec3(.20,.13,.09),vec3(.32,.22,.15),g)*(.5+.5*j)*(.8+.4*fbm(p.xz*6.,3));gl=.45;N=normalize(vec3(0,1,0)+.05*vec3(nd(p.xz*9.).yz,0.).xzy);}
 else a=tile(p,N,gl);
 vec3 bump=(vec3(h1(floor(p.xy*vec2(7.5,15.))),h1(floor(p.xy*vec2(7.5,15.))+7.),0.)-.5)*.16;if(p.y>.02)N=normalize(N+bump*vec3(1,1,0));
 float ao=sat(.3+.7*map(p+N*.18)/.18);vec3 c=a*(vec3(.16,.26,.52)*(.45+.55*max(dot(N,normalize(vec3(-.3,.75,-.6))),0.)))*ao;
 for(int i=0;i<4;i++){float s=i%2==0?-1.:1.;vec3 lp=i<2?vec3(s*.92,1.40,-.62):vec3(s*.95,1.5,-2.9);float fl=.86+.14*n(vec2(T*7.+float(i)*9.,2.))+.05*sin(T*17.+float(i));vec3 l=lp-p;float D=length(l);l/=D;float w=(i<2?1.45:1.3)*fl/(.22+D*D);c+=a*vec3(1.,.46,.14)*w*max(dot(N,l),0.)*1.6;vec3 H=normalize(l-rd);c+=vec3(1.,.5,.17)*w*pow(max(dot(N,H),0.),70.)*gl*.75;
  }
 /* moon on the glaze, and light from behind the gate */
 vec3 H=normalize(normalize(vec3(-.3,.75,-.6))-rd);c+=vec3(.45,.65,1.)*pow(max(dot(N,H),0.),60.)*gl*.35;c+=a*vec3(1.2,.55,.2)*smoothstep(.0,1.2,p.z)*step(arch(p.xy),.02)*.6;
 c=mix(c,vec3(.05,.06,.13),1.-exp(-d*.045));o=vec4(c,1.);
 /* flames */
 for(int i=0;i<4;i++){float s=i%2==0?-1.:1.;vec3 lp=i<2?vec3(s*.92,1.40,-.62):vec3(s*.95,1.5,-2.9);vec3 v=lp-ro;float zz=v.z;if(zz<.3||zz>d*rd.z+.2)continue;vec2 sc=vec2(v.x,v.y)/zz*1.12-vec2(0.,mix(.12,.02,k));vec2 w=(q-sc)*zz;float fl=.9+.2*n(vec2(T*9.+float(i)*5.,w.y*8.-T*6.));w.x+=.03*(n(vec2(w.y*9.-T*5.,float(i)))-.5)*smoothstep(0.,.2,w.y);
  o.rgb+=vec3(4.2,1.9,.45)*exp(-pow(w.x/(.055*sat(1.-w.y*2.6+.1)),2.))*smoothstep(-.05,.02,w.y)*smoothstep(.36,.02,w.y)*fl;o.rgb+=vec3(1.1,.45,.12)*exp(-length(w-vec2(0.,.08))*6.5)*.30*fl;float bo=smoothstep(.012,.0,max(abs(w.x)-.085*(1.+w.y*3.),abs(w.y+.05)-.035));o.rgb=mix(o.rgb,vec3(.16,.07,.03),bo);float po=smoothstep(.008,.0,max(abs(w.x)-.014,w.y+.07))*step(-lp.y,w.y)*step(1.5,float(i));o.rgb=mix(o.rgb,vec3(.05,.025,.015),po);}
}
