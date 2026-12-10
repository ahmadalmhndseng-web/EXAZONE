// Gaming lounge / tech — style: neon (Arabic)
window.AD = {
  style: 'neon', lang: 'ar',
  brand: { name: 'نيون زون', tagline: 'العب بدون حدود.', icon: 'gamepad', primary: '#B026FF', neon: '#22E4FF' },
  scenes: [
    { type: 'logo' },
    { type: 'hook', small: 'ملّيت من البيت؟', big: 'تعال *العب*', icons: ['gamepad', 'bolt', 'star', 'bolt'] },
    { type: 'hero', icon: 'gamepad', title: 'أحدث *الأجهزة*', sub: 'PS5 · PC · VR' },
    { type: 'counter', title: 'أكثر من', from: 0, to: 40, suffix: '+', label: 'جهاز ألعاب' },
    { type: 'cards', title: 'الأسعار', currency: 'ر.س', items: [
      { name: 'ساعة', desc: 'أي جهاز', price: 20 },
      { name: 'باقة الليل', desc: '٤ ساعات + مشروب', price: 60 } ] },
    { type: 'stamp', title: 'كل *خميس*', lines: ['بطولة', 'FIFA', 'جوائز كاش'] },
    { type: 'cta', sub: 'صالة ألعاب', rating: '4.8', cta: 'احجز *مكانك*', button: { kind: 'book', text: 'احجز الآن' }, phone: '05X XXX XXXX', note: 'مفتوح حتى ٣ الفجر' },
  ],
};
