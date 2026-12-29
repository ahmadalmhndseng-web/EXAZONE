// A small example without a clip: a water glass, half full. It only shows that everything works, and what a film.js looks like.
film({
  title: ['مثال صغير', 'بدون مقطع'],
  name: 'مثال', topic: 'كوب ماي',
  color: '#ff6a1a',
  scenes: [
    { idea: 'علامة سؤال كبيرة.', did: 'حطّيت السؤال', bg: 'paper', text: [{ words: [0, 1] }, { words: 2, size: 'big', color: 'accent' }], things: [{ type: 'solid', text: '؟', word: 1 }] },
    { word: 3, idea: 'الماي يوقف بالنص.', did: 'عبّيته لين النص', bg: 'dark', enter: 'circle', zoom: true, text: [{ words: 3 }, { words: [4, 5], size: 'big' }], sounds: [{ kind: 'land', word: 5 }], things: [
      { type: 'draw', draw(x, t, k) { // the glass fills up to the middle, exactly when he says "half"
        const p = k.eo(k.P(t, k.w(4), 1.1)), top = k.top + 170, y = k.lerp(1500, top + (1500 - top) / 2, p);
        x.save(); x.beginPath(); x.moveTo(270, top); x.lineTo(730, top); x.lineTo(670, 1500); x.lineTo(330, 1500); x.closePath(); x.clip();
        x.fillStyle = k.C.a; x.beginPath(); x.moveTo(0, 1776); for (let i = 0; i <= 1000; i += 20) x.lineTo(i, y + Math.sin(i / 70 + t * 5) * 12 * (1 - p * .6)); x.lineTo(1000, 1776); x.fill(); x.restore();
        x.strokeStyle = '#fff'; x.lineWidth = 16; x.lineCap = x.lineJoin = 'round'; x.beginPath(); x.moveTo(262, top - 8); x.lineTo(330, 1508); x.lineTo(670, 1508); x.lineTo(738, top - 8); x.stroke();
      } }] },
    { word: 6, idea: 'نص النقاط تطيح.', did: 'طيّحت عشرين نقطة', bg: 'accent', enter: 'drop', text: [{ words: [6, 7], size: 'big' }], things: [{ type: 'grid', count: 40, keep: 20, chars: ['dot'], fall: 7 }] },
  ],
  chat: [
    { kind: 'file', text: 'raw_footage.mp4' }, { kind: 'user', text: 'جرّب لي إن كل شي شغال.' },
  ],
});
