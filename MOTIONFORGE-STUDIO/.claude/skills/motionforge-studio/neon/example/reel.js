// A whole film in style 33 with a voice alone: the call, three things as neon, the promise close up, how it goes, the last call.
const END=lineEnd(5)+1.6;

// 1  صاحب محل؟ هذا إلك: who it is for, on a capsule of glass
shot(0,{cam:[[0,0,0,1.14],[1.35,0,0,1,'o']]});
prop('ring',{t:0,x:W*.86,y:H*.74,w:380});prop('star',{t:0,x:W*.04,y:H*.82,w:620,front:1,turn:-1});
glass('صاحب محل؟',w(1,'صاحب')-.08,{y:H*.4,out:L[2]-.1});
say([['هذا',w(1,'هذا')],['إلك',w(1,'إلك')]],{y:H*.5,out:L[2]-.1});

// 2  three things, each lights up on its word; the thin line stands over them
say([['نهتم',L[2]]],{y:H*.27,out:L[3]-.12});
neon([['المحتوى',w(2,'بالمحتوى'),'content'],['التصوير',w(2,'والتصوير'),'camera'],['الترويج',w(2,'والترويج'),'megaphone']],{y:H*.46,out:L[3]-.12});

// 3  the promise: another shot, close, the light of the cut
shot(L[3]-.12,{cam:[[L[3]-.12,0,0,1.2],[L[4],0,0,1.28]],leak:1});
prop('heart',{t:L[3]-.12,x:W*.82,y:H*.66,w:420});prop('plus',{t:L[3]-.12,x:W*.02,y:H*.2,w:520,front:1});
say(3,{key:'زبائنك',y:H*.42,big:170,out:L[4]-.12});

// 4  how it goes: three small cards
shot(L[4]-.12,{cam:[[L[4]-.12,0,0,1.1],[L[5]-.12,0,0,1.02]]});
prop('play',{t:L[4]-.12,x:W*.5,y:H*.6,w:560,blur:0});
chips([['فكرة',w(4,'فكرة')],['تصوير',w(4,'تصوير')],['نشر',w(4,'نشر')]],{y:H*.36,f:58,h:118,out:L[5]-.12});

// 5  the last call: the camera pushes in
shot(L[5]-.12,{cam:[[L[5]-.12,0,0,1],[L[5]+.8,0,0,1.09,'o'],[END,0,0,1.12]]});
prop('star',{t:L[5]-.12,x:W*.12,y:H*.66,w:340});prop('ring',{t:L[5]-.12,x:W*.98,y:H*.86,w:600,front:1});
say(5,{key:'هسه',y:H*.4,size:84,big:230,out:END+1});icon('chat',w(5,'هسه')+.2,{y:H*.54,out:END+1});
start(END);
