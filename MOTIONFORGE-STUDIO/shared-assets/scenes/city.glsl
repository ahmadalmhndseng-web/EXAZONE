const float HOR=.86;
vec3 env(vec2 r,float text){float y=max(r.y,0.);vec3 c=mix(vec3(.17,.13,.22),vec3(.035,.055,.15),smoothstep(0.,.35,y));c=mix(c,vec3(.008,.014,.052),smoothstep(.25,.95,y));c+=vec3(.55,.24,.10)*exp(-y*9.)*.8;
 float mw=fbm(vec2(r.x*1.5+r.y*1.1,r.y*2.-r.x)*2.+4.,5);c+=vec3(.09,.10,.19)*pow(sat(mw*1.35),4.)*smoothstep(.1,.5,y);c+=stars(r,32.)*smoothstep(.05,.4,y)*1.5;
 vec2 m=r-vec2(.30,.70);float d=length(m),k=smoothstep(.054,.0515,d)*smoothstep(.0500,.0535,length(m-vec2(-.021,.013)));c+=vec3(3.6,3.2,2.5)*k*step(.9,text)+vec3(.34,.34,.44)*exp(-d*9.)+vec3(.12,.13,.2)*exp(-d*3.);
 float cl=smoothstep(.5,.9,fbm(vec2(r.x*1.6+t*.025,y*8.)+11.,5));c=mix(c,vec3(.10,.10,.18)+vec3(.35,.33,.40)*exp(-d*4.),cl*.5*smoothstep(.05,.3,y));
 vec2 sc=vec2(r.x+.5,(r.y+HOR)/1.7777778);if(sc.y<1.&&sc.x>0.&&sc.x<1.){vec3 w=texture(X,sc).rgb;vec2 a=word(w.r,sc.x,W.x),b=word(w.g,sc.x,W.y),e=word(w.b,sc.x,W.z);c=mix(c,vec3(2.35,1.72,1.0),max(max(a.x,b.x),e.x)*text);c+=vec3(3.4,1.8,.65)*(a.y+b.y+e.y)*text;}
 float z0=1.+V.x*.10;for(int i=0;i<3;i++){float z=i==0?1.+V.x*.03:i==1?z0:1.+V.x*.20;vec2 u=vec2(r.x/z/1.4+.5,y/z);if(u.x<0.||u.x>1.||u.y>1.)continue;vec3 q=texture(Y,u).rgb,l=texture(L,u).rgb;float a=i==0?q.r:i==1?q.g:q.b;vec3 s=i==0?vec3(.060,.052,.095)+vec3(.10,.045,.03)*exp(-y*7.):i==1?vec3(.018,.016,.036):vec3(.005,.006,.014);c=mix(c,s,a);
  if(i==0)c+=vec3(1.7,.78,.24)*l.r*(1.-q.g)*.75;if(i==1)c+=vec3(2.6,1.15,.32)*l.g;}
 return c;}
void main(){vec2 q=FC-vec2(.5,0.);float s=q.y-HOR;vec3 c;vec2 g=vec2(0);
 if(s>0.)c=env(vec2(q.x,s),1.);
 else{float F=1.25,H=.62,z=H*F/max(-s,.0012);vec2 p=vec2(q.x*z/F,z+t*.10);g=slopes(p*vec2(1.,.62),z*z/(H*F*1080.),t*.7,.075);vec3 a=vec3(0);for(int i=0;i<4;i++){float j=float(i)-1.5;a+=env(vec2(q.x+g.x*(.04+.3*(-s)),abs(-s+g.y*(.06+.40*(-s))+j*.022*(.35-s))),.16*smoothstep(.75,.2,-s));}a*=.25;float fr=mix(.14,1.,pow(1.-sat(-s/1.3+g.y*.1),3.6));c=mix(vec3(.004,.010,.022),a,fr);
  for(int i=0;i<30;i++){vec4 k=C[i];if(k.w<=0.)continue;float dy=k.y-q.y;if(dy<-.004)continue;float dx=q.x-k.x+g.x*(.10+.5*k.z);float fl=k.w*(.8+.2*sin(T*9.+float(i)*2.4));c+=vec3(2.7,1.05,.28)*fl*exp(-pow(dx/(k.z*.62+dy*.10),2.))*exp(-dy/(k.z*4.6))*sat(.25+g.y*2.4+.55*n(vec2(q.x*70.,q.y*190.+T*2.)))*smoothstep(-.004,.004,dy);}}
 for(int i=0;i<30;i++){vec4 k=C[i];if(k.w<=0.)continue;vec2 p=(q-k.xy)/k.z;if(abs(p.x)>9.||abs(p.y)>9.)continue;float fl=k.w*(.86+.14*n(vec2(T*8.,float(i)*7.)));
  c=mix(c,vec3(.20,.085,.03)*(1.+1.2*exp(-dot(p,p)*3.))*k.w+vec3(.01),smoothstep(1.,.86,length(p*vec2(1.,3.1)))*step(.01,k.w));c=mix(c,vec3(.09,.10,.03)*(1.+exp(-dot(p,p)*2.)),smoothstep(1.16,1.04,length(p*vec2(1.,3.1)))*smoothstep(.92,1.,length(p*vec2(1.,3.1)))*sat(k.w));
  float st=smoothstep(.16,.13,abs(p.x))*smoothstep(-.02,.02,p.y)*smoothstep(.80,.77,p.y);c=mix(c,vec3(1.25,.72,.34)*(.25+.95*p.y)*fl,st);
  float sw=.10*sin(T*3.+float(i)*1.7)*(p.y-.8);vec2 e=vec2((p.x-sw)*(2.7+1.3*sat(p.y-1.)),(p.y-1.12)*1.55);c+=vec3(10.,5.2,1.7)*exp(-dot(e,e)*3.4)*fl;c+=vec3(1.05,.42,.11)*exp(-length(p-vec2(0.,1.))*.95)*.62*fl;}
 o=vec4(c,1.);}
