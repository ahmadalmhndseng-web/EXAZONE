// A whole film in style 34 with a voice alone: the name, the light word, a list under glass, two panes, the call on a capsule and the circle.
const END=lineEnd(5)+1.5;

// 1  قهوة الصباح كل يوم: the thing itself, large, the rest thin under it
shot(0,{cam:opening()});ring(.06);
lead('قهوة',w(1,'قهوة'),{thin:[['الصباح',w(1,'الصباح')],['كل',w(1,'كل')],['يوم',w(1,'يوم')]],out:L[2]-.14});

// 2  تلقوها بأنسب سعر: the turn. The one cut that flashes, then the light word and a capsule
shot(L[2]-.12,{flash:1,cam:close(L[2]-.12)});
neon('تلقوها',w(2,'تلقوها'),{y:H*.36,out:L[3]-.14});
capsule('بأنسب سعر',w(2,'بأنسب'),{d:.7,out:L[3]-.14});

// 3  بثلاث أحجام صغير وسط وكبير: each row on its word
shot(L[3]-.12,{cam:aside(L[3]-.12,'l')});
list('أحجام',[['صغير',w(3,'صغير')],['وسط',w(3,'وسط')],['كبير',w(3,'وكبير')]],{side:'l',out:L[4]-.14});pulse(w(3,'وسط'),{x:18,y:-20});

// 4  كل الأنواع وكل النكهات: two things, two panes
shot(L[4]-.12,{cam:far(L[4]-.12)});
lead('كل',w(4,'كل'),{out:L[5]-.14});
pane('الأنواع',w(4,'الأنواع'),{side:'l',from:'b',out:L[5]-.14});pane('النكهات',w(4,'النكهات'),{side:'r',from:'t',out:L[5]-.14});

// 5  راسلنا هسه: the circle comes up with the last words
shot(L[5]-.12,{cam:far(L[5]-.12)});
dome([['راسلنا',w(5,'راسلنا')],['هسه',w(5,'هسه')]],{icon:'chat',out:END+1});
start(END);
