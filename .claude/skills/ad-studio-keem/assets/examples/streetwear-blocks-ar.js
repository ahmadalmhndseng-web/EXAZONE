// Streetwear store — style: blocks (Arabic) — palette sport
window.AD = {
  style: 'blocks', lang: 'ar',
  brand: { name: 'ستريت', tagline: 'البس على كيفك.', icon: 'tshirt', palette: 'sport' },
  scenes: [
    { type: 'logo' },
    { type: 'hook', small: 'الكولكشن', big: '*الجديد*\nنزل!', bigSize: 210 },
    { type: 'hero', icon: 'tshirt', title: 'تصاميم *محدودة*' },
    { type: 'cards', title: 'الأسعار *نار*', currency: 'ر.س', items: [
      { name: 'تيشيرت', desc: 'قطن ١٠٠٪', price: 79, old: 129 },
      { name: 'هودي', desc: 'أوفر سايز', price: 149, old: 219 } ] },
    { type: 'stamp', title: 'لفترة *محدودة*', lines: ['خصم', '٤٠٪', 'على كل شي'] },
    { type: 'cta', sub: 'ملابس شبابية', cta: 'تسوّق *الآن*', button: { kind: 'shop', text: 'تسوّق من المتجر' }, note: 'شحن لكل المدن' },
  ],
};
