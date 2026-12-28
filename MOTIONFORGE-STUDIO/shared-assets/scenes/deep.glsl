const float HOR=.89;
vec3 deep(vec2 p){vec2 q=vec2(fbm(p*1.6+t*.12,4),fbm(p*1.6+5.-t*.10,4)),r=vec2(fbm(p*1.7+2.6*q+t*.10,4),fbm(p*1.7+2.6*q+9.,4));float f=fbm(p*1.8+2.7*r,5);
 vec3 c=mix(vec3(.004,.020,.040),vec3(.012,.15,.19),smoothstep(.25,.75,f));c+=vec3(.10,.55,.55)*pow(sat(f*1.25),6.)*1.2;c+=vec3(1.3,.72,.25)*pow(sat(1.-abs(r.x-.5)*9.),8.)*.35*smoothstep(.4,.7,q.y);return c;}
vec3 sky(vec2 r){float y=r.y;vec2 c0=vec2(.06,.36),p=r-c0;float a=2.6*exp(-dot(p,p)*3.2)+t*.18*exp(-dot(p,p)*2.);p=mat2(cos(a),sin(a),-sin(a),cos(a))*p;
 vec3 c=mix(vec3(.10,.20,.36),vec3(.012,.022,.075),smoothstep(0.,.8,y));float f=fbm(p*vec2(2.2,5.4)+vec2(t*.25,0.),5);f=smoothstep(.42,.86,f);
 c=mix(c,vec3(.42,.50,.66)*.9,f*.62);c+=stars(r,30.)*(1.-f)*1.3;c+=vec3(1.5,.75,.28)*exp(-y*11.);return c;}
vec3 lit(vec2 r){return min(sky(r),vec3(1.1));}
void main(){vec2 q=FC-vec2(.5,0.);float s=q.y-HOR;vec3 dp=deep(q*(1.-.06*t)+vec2(0.,.0)),c=dp;vec2 u=vec2(q.x+.5,q.y/1.7777778);
 float R=op*1.15,m=smoothstep(0.,.05,R-abs(s)*(1.+.25*n(vec2(q.x*5.,t*2.))));
 if(m>0.){vec3 k;if(s>0.)k=lit(vec2(q.x,s));else{float F=1.25,H=.62,z=H*F/max(-s,.0012);vec2 p=vec2(q.x*z/F,z+t*.3);vec2 g=slopes(p*vec2(1.,.62),z*z/(H*F*1080.),t,.10);vec2 r=vec2(q.x+g.x*(.05+.3*(-s)),abs(-s+g.y*(.07+.42*(-s))));float fr=mix(.12,1.,pow(1.-sat(-s/1.3+g.y*.1),4.));k=mix(dp*.9,lit(r),fr);}c=mix(c,k,m);}
 c+=vec3(3.4,1.9,.8)*exp(-abs(s)*mix(260.,34.,sat(op*3.)))*smoothstep(0.,.08,V.x)*step(abs(q.x),V.x*.62)*(1.-ez(op*1.2-.2))*1.6;
 c+=vec3(2.,1.1,.45)*exp(-abs(abs(s)-R)*38.)*step(.002,op)*(1.-op)*.9;
 vec3 k=texture(X,u).rgb;float wob=.004*(n(q*9.+t)-.5)*2.;vec3 k2=texture(X,u+vec2(wob,wob)).rgb;vec2 a=word(k2.r,u.x,W.x),b=word(k.g,u.x,W.y);
 c=mix(c,vec3(1.35,2.05,2.0),a.x*W.w*.95);c+=vec3(.4,1.8,1.7)*a.y;c=mix(c,vec3(2.2,1.95,1.6),b.x*W.w);c+=vec3(2.6,1.7,.8)*b.y;float g=k.b*smoothstep(.7,1.,u.y>.5?W.y:W.x)*.95*W.w;c=mix(c,vec3(1.5,1.05,.55),g);
 o=vec4(c,1.);}
