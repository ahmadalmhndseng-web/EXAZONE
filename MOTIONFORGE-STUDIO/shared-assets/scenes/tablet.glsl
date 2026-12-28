float edge(vec2 p){vec2 b=vec2(.445,.60),d=abs(p-vec2(0.,1.02))-b+.13;float w=.012*(fbm(p*7.,3)-.5);return length(max(d,0.))+min(max(d.x,d.y),0.)-.13+w;}
float hgt(vec2 p){float e=-edge(p),h=.060*sqrt(sat(e/.10))*(2.-sat(e/.10))*.5;vec3 m=texture(X,vec2(p.x+.5,p.y/1.7777778)).rgb;
 float on=smoothstep(V.x,V.x-.02,m.g);float row=(1.36-p.y)/.62;float w=smoothstep(0.,.10,V.y*1.35-row-.10*n(p*9.)-.06*p.x);
 h-=.0068*m.r*on;h-=.0052*m.b*w;h+=.0042*(fbm(p*16.,4)-.5)+.0009*n(p*190.);h-=.0035*smoothstep(.028,.0,abs(fbm(p*3.1+4.,4)-.5))*smoothstep(.5,.62,n(p*2.3+7.));return h;}
void main(){vec2 q=FC-vec2(.5,0.);float z=1.-.05*t/6.;q=(q-vec2(0.,.96))*z+vec2(0.,.96);float a=.018*sin(t*.35);q=mat2(cos(a),sin(a),-sin(a),cos(a))*(q-vec2(0.,.96))+vec2(0.,.96);
 float e=edge(q);vec2 d=vec2(.0011,0.);float h=hgt(q);vec3 N=normalize(vec3(h-hgt(q+d.xy),h-hgt(q+d.yx),d.x*1.0));
 float la=2.45-.26*t;vec3 P=vec3(q,h),Lp=vec3(.78*cos(la),1.12+.62*sin(la),.30),l=Lp-P;float D=length(l);l/=D;
 vec3 clay=mix(vec3(.46,.235,.12),vec3(.66,.38,.21),fbm(q*5.,4));clay*=.82+.3*n(q*60.);
 float df=max(dot(N,l),0.),sh=1.;for(int i=1;i<9;i++){vec2 s=q+l.xy*float(i)*.0042;sh=min(sh,1.-sat((hgt(s)-h-l.z*float(i)*.0042)*190.));}
 vec3 c=clay*(vec3(3.7,2.15,1.0)*df*sh/(.42+D*D*1.6)+vec3(.045,.06,.11)*(.5+.5*N.y)+vec3(.06,.03,.02));c+=vec3(1.,.6,.3)*pow(max(dot(N,normalize(l+vec3(0,0,1))),0.),40.)*.22*sh;
 vec3 g=vec3(.030,.020,.022)+vec3(.20,.085,.032)*exp(-length(q-vec2(.78*cos(la),1.12+.62*sin(la)))*1.7);g*=.75+.5*fbm(q*vec2(3.,40.),3);g*=1.-.75*exp(-max(e,0.)*18.);
 c=mix(c,g,smoothstep(-.002,.003,e));
 vec3 m=texture(X,vec2(q.x+.5,q.y/1.7777778)).rgb;float on=smoothstep(V.x,V.x-.02,m.g),hot=m.r*on*(exp(-max(V.x-m.g,0.)*7.)*step(V.x,1.02)*2.2+.20+1.1*V.z);c+=vec3(3.6,1.55,.42)*hot;
 vec3 k=texture(Y,vec2(q.x+.5,q.y/1.7777778)).rgb;vec2 a1=word(k.r,q.x+.5,W.x),a2=word(k.g,q.x+.5,W.y);c=mix(c,vec3(2.3,1.85,1.25),max(a1.x,a2.x)*W.w);c+=vec3(3.,1.6,.6)*(a1.y+a2.y);
 o=vec4(c,1.);}
