void main(){vec2 q=pix();q=q*(1.55-.10*V.w)+vec2(.10*V.w-.05,1.30);vec2 lp=vec2(-1.02+.0*sin(T),2.02);float fl=.90+.10*n(vec2(T*7.,1.))+.03*sin(T*19.);vec2 sw=vec2(.012*(n(vec2(T*3.,4.))-.5),0.);
 vec4 k=brick(q);vec2 e=vec2(.004,0.);float hx=brick(q+e.xy).w-k.w,hy=brick(q+e.yx).w-k.w;vec3 N=normalize(vec3(-hx*.9,-hy*.9,1.));vec3 L=vec3(lp-q,.42);float D=length(L);L/=D;
 float sh=0.;for(int i=0;i<12;i++){float a=float(i)*2.4;vec2 j=vec2(cos(a),sin(a))*sqrt(float(i)/12.)*.016;vec2 u=q+j+sw;vec2 m=(u-vec2(-.16,.18))/V.x,b=(u-vec2(.46,.18))/V.y;
  if(abs(m.x)<.5&&m.y>-.05&&m.y<1.95)sh+=texture(X,vec2(m.x+.5,(m.y+.05)/2.)).r/12.;if(abs(b.x)<.5&&b.y>-.05&&b.y<1.95)sh+=texture(X,vec2(b.x+.5,(b.y+.05)/2.)).g/12.;}
 sh=sat(sh)*.93;vec3 c=k.rgb*(vec3(5.0,2.45,.85)*fl*V.z*max(dot(N,L),0.)/(.26+D*D)*(1.-sh)+vec3(.045,.055,.12));
 if(q.y<.20){float y=q.y;vec3 f=vec3(.20,.14,.10)*(.6+.6*fbm(q*vec2(3.,18.),3));c=f*(vec3(3.2,1.5,.5)*fl*V.z*.35/(.4+D*D)*(1.-.8*sh)+vec3(.03,.035,.08))*(.7+.3*smoothstep(.20,.10,y));}
 vec2 w=q-lp;float r=length(w);float bd=max(abs(w.x)-.085+.05*w.y,abs(w.y)-.15);vec3 lc=mix(vec3(5.,2.5,.75)*fl*V.z+vec3(.05),vec3(.05,.03,.02),max(smoothstep(.10,.12,abs(w.y)),smoothstep(.012,.005,abs(abs(w.x)-.035))));c=mix(c,lc,smoothstep(.006,0.,bd));float cp=max(abs(w.x)-.11*(1.-(w.y-.15)/.13),max(.15-w.y,w.y-.28));c=mix(c,vec3(.05,.03,.02),smoothstep(.006,0.,cp));c=mix(c,vec3(.05,.03,.02),smoothstep(.008,.003,max(abs(w.y-.29-.16*(w.x+.4)*0.)-.006,max(w.x-.0,-w.x-.7))));
 c+=vec3(1.3,.56,.17)*fl*V.z*.020/(r*r+.02);
 for(int i=0;i<14;i++){float z=float(i);vec2 g=vec2(-1.1+2.2*h1(vec2(z,1.)),mod(h1(vec2(z,2.))*3.+t*.05,2.8));g.x+=.05*sin(t*.6+z);c+=vec3(1.,.5,.2)*exp(-dot(q-g,q-g)*26000.)*.6;}
 o=vec4(c,1.);}
