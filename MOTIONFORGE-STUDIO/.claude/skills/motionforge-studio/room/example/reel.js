// A whole film in style 32 with a voice alone: the room, a map, the dark table, the last sentence.
const END=lineEnd(4)+1.6;
stage({cam:[[0,0,0,1.04,0],[1.2,0,0,1.04,0],[2.6,0,-60,1.24,0],[L[4]-.4,0,0,1.1,0],[END,0,0,1.02,0]]});
opening(0);

// 1  كل بلد عنده حكاية: an hourglass lights up on the desk
thing('hourglass',{on:w(1,'حكاية'),x:350,y:1650,w:330});
say(1,{key:'حكاية',y:H*.2,out:2.6});

// 2  the light runs from city to city, each on its word; on "the same light" the whole country is seen
const m=map({t:L[2]-.35,end:L[3]+.1,on:'العراق',cam:[[L[2]-.35,'العراق',1.05,3],[w(2,'البصرة')+.2,'البصرة',1.5,-3],[w(2,'لبغداد')+.3,'بغداد',1.5,-2],[w(2,'للموصل')+.4,'الموصل',1.4,1],[w(2,'الضوه')+.2,'العراق',.95,0],[L[3],'العراق',.98,0]]});
m.light(w(2,'البصرة')-.35).lights(w(2,'نفس')).route(['البصرة','الناصرية','بغداد','سامراء','الموصل'],w(2,'البصرة')+.2,w(2,'للموصل')+.3);
m.mark('البصرة',w(2,'البصرة')).mark('بغداد',w(2,'لبغداد')).mark('الموصل',w(2,'للموصل'));

// 3  the books kept who ruled, and when: three things on the table, a line joins them
const d=table({t:L[3]-.35,end:L[4]+.05,cam:[[L[3]-.35,[380,620],1.45,5],[w(3,'منو'),[420,660],1.25,3],[w(3,'حكم')+.1,[600,860],1.1,0],[w(3,'وشوكت')+.2,[540,880],.98,-2],[L[4],[540,880],1,-2]]});
d.thing('book',{x:350,y:560,w:520,turn:-6,on:w(3,'الكتب')}).thing('crown',{x:760,y:900,w:400,turn:7,on:w(3,'حكم')}).thing('hourglass',{x:380,y:1260,w:270,turn:-9,on:w(3,'وشوكت')});
d.route([[350,560],[760,900],[380,1260]],w(3,'منو'),w(3,'وشوكت')+.2);

// 4  the room steps into the dark; one word in gold
dim(L[4]-.8,END+2);
say(4,{key:'الناس',y:H*.44,size:80,big:200,out:END+1});
start(END);
