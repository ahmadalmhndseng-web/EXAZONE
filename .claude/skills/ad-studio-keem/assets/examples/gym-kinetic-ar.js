// Gym — style: kinetic (Arabic)
window.AD = {
  style: 'kinetic', lang: 'ar',
  brand: { name: 'باور جيم', tagline: 'أقوى نسخة منك.', icon: 'dumbbell', primary: '#FF3D00', secondary: '#FFD23F' },
  scenes: [
    { type: 'logo' },
    { type: 'hook', small: 'جاهز؟', big: '*تتغيّر*\nالحين.', bigSize: 200 },
    { type: 'counter', title: 'خلال *٩٠* يوم', from: 0, to: 90, suffix: '٪', label: 'من أعضائنا شافوا نتيجة' },
    { type: 'pills', title: 'ليش *باور*؟', items: ['مدربين معتمدين', 'أحدث الأجهزة', 'مفتوح ٢٤ ساعة'] },
    { type: 'cards', title: 'اختار *باقتك*', currency: 'ر.س', items: [
      { name: 'شهري', desc: 'دخول غير محدود', price: 199 },
      { name: '٣ شهور', desc: '+ جلسة تقييم', price: 499, old: 597 },
      { name: 'سنوي', desc: '+ مدرب شخصي شهرياً', price: 1499 } ] },
    { type: 'stamp', title: 'عرض *الافتتاح*', lines: ['أول شهر', 'بنص', 'السعر'] },
    { type: 'tagline' },
    { type: 'cta', sub: 'نادي رياضي متكامل', rating: '4.8', cta: 'اشترك *اليوم*', button: { kind: 'whatsapp', text: 'احجز زيارة مجانية' }, phone: '05X XXX XXXX' },
  ],
};
