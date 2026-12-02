// طلباتي — delivery app (Iraq) — style: gradient (Arabic, Iraqi VO)
// Scene durations are timed to voice.mp3 pauses.
window.AD = {
  style: 'gradient', lang: 'ar',
  brand: {
    name: 'طلباتي', tagline: 'أي شي تطلبه… يوصلك.', icon: 'scooter',
    primary: '#FF5A1F', secondary: '#FFD23F', light: '#FFF6EC', dark: '#1E130C', tertiary: '#C2185B', highlight: '#FFE066',
  },
  scenes: [
    // Stop + Stay: relatable situation, no product yet (VO: قاعد بالبيت… وتريد أكل، وأغراض، وهدية… بنفس الوكت؟)
    { type: 'hook', small: 'قاعد بالبيت وتريد…', big: 'أكل؟ أغراض؟\n*هدية؟*', bigSize: 140, icons: ['burger', 'bag', 'gift', 'cup'], dur: 4.2 },
    // turn (VO: لا تتعب نفسك!)
    { type: 'stamp', title: '*ارتاح*', lines: ['لا تتعب', 'نفسك!', 'خليها علينا'], dur: 1.35 },
    // the guest arrives (VO: طلباتي…)
    { type: 'logo', title: 'طلباتي', dur: 1.6 },
    // unexpected part: not just food (VO: مو بس أكل، أي شي تطلبه)
    { type: 'pills', title: 'مو بس *أكل*', items: ['مطاعم وأكل', 'أغراض البيت', 'هدايا وأي طلب'], dur: 1.7 },
    // payoff (VO: يوصلك لباب البيت)
    { type: 'path', title: 'لباب\n*بيتك*', icon: 'scooter', notif: 'طلبك وصل!', notifSub: 'بالعافية عليك', dur: 1.75 },
    // CTA (VO: نزّل طلباتي… واطلب اللي بخاطرك!)
    { type: 'cta', sub: 'توصيل أكل وأي شي تطلبه', cta: 'اطلب *هسه*', button: { kind: 'download', text: 'نزّل طلباتي' }, note: 'في العراق', dur: 4.4 },
  ],
};
