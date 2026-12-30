// A whole film in style 35 with a voice alone: every scene of the rope once.
const END=lineEnd(12)+2.6;

// 1  كل عقدة وإلها حل: it opens on "حل"
knot(0,{words:say(1),on:w(1,'حل')});
// 2  إنت صاحب القرار: the rope draws the crown
draw(L[2]-.12,{shape:'crown',words:say(2),on:w(2,'القرار')});
// 3  محد يقرر بمكانك: all of them point, all of them are blown away
point(L[3]-.12,{words:say(3),on:w(3,'بمكانك')});
// 4  امشي بطريقك وخلي التردد: hesitation is the wagon that comes loose
train(L[4]-.3,{by:'split',words:say(4,0,3),wagon:'التردد',on:w(4,'التردد')});
// 5  وتذكر كل البدايات
tunnel(L[5]-.24,{by:'circle',words:say(5)});
// 6  كل شاشة بيها جزء منك: one set, the wall, the parts, one face
wall(L[6]-.2,{by:'zoom',words:say(6),back:w(6,'بيها'),many:w(6,'جزء'),on:w(6,'منك')});
// 7  واللي تعلمته من أهلك
nest(L[7]-.12,{words:say(7),on:w(7,'أهلك')});
// 8  خلي أثرك أكبر
shadow(L[8]-.12,{words:say(8),on:w(8,'أكبر')});
// 9  وعدل المايل بيدك
towers(L[9]-.3,{by:'fall',words:say(9),on:w(9,'المايل')});
// 10  روح ابدأ
order(L[10]-.24,{by:'whip',words:say(10,0,1),echo:'ابدأ',on:w(10,'ابدأ')});
// 11  لا تنتظر
no(L[11]-.06,{big:'لا',bigAt:w(11,'لا'),words:say(11,1),on:w(11,'تنتظر')+.35});
// 12  القرار بيدك: tied again
tie(L[12]-.12,{words:say(12),on:w(12,'بيدك'),echo:'القرار بيدك'});
start(END);
