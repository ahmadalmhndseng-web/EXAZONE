// Specialty cafe — style: editorial (Arabic) — palette coffee
window.AD = {
  style: 'editorial', lang: 'ar',
  brand: { name: 'بُنّ وحكاية', tagline: 'لكل فنجان حكاية.', icon: 'coffee', palette: 'coffee' },
  scenes: [
    { type: 'logo' },
    { type: 'hook', small: 'العدد الجديد', big: 'قهوة *تُروى*\nلا تُشرب فقط', bigSize: 140 },
    { type: 'hero', icon: 'coffee', title: 'محمصة *خاصة*', sub: 'إثيوبيا · كولومبيا · اليمن' },
    { type: 'cards', title: 'من *القائمة*', currency: 'ر.س', items: [
      { name: 'V60', desc: 'تقطير يدوي', price: 18 },
      { name: 'كورتادو', desc: 'إسبريسو وحليب', price: 16 },
      { name: 'كيكة التمر', desc: 'تُخبز يومياً', price: 14 } ] },
    { type: 'testimonial', title: 'قالوا *عنّا*', quote: 'أفضل V60 جربته بالمدينة، والجلسة هادئة جداً.', name: 'خالد', rating: 5 },
    { type: 'tagline' },
    { type: 'cta', sub: 'محمصة ومقهى', cta: 'زورونا *اليوم*', button: { kind: 'location', text: 'افتح الموقع' }, note: 'يومياً ٧ص – ١٢م' },
  ],
};
