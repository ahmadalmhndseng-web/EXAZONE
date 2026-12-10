// Pharmacy — style: minimal (Arabic) — palette mint
window.AD = {
  style: 'minimal', lang: 'ar',
  brand: { name: 'صيدلية الشفاء', tagline: 'صحتك أولاً.', icon: 'leaf', palette: 'mint' },
  scenes: [
    { type: 'logo' },
    { type: 'hook', small: 'دواءك خلص؟', big: 'لا *تطلع* من البيت', bigSize: 150 },
    { type: 'pills', title: 'كل شي *تحتاجه*', items: ['أدوية ومستلزمات طبية', 'عناية بالبشرة', 'فيتامينات ومكملات'] },
    { type: 'counter', title: 'نوصلك خلال', from: 0, to: 45, suffix: ' دقيقة', label: 'لباب بيتك' },
    { type: 'testimonial', title: 'عملاؤنا *يقولون*', quote: 'طلبت الساعة ١٢ بالليل ووصلني الدواء بسرعة. شكراً!', name: 'سارة م.', rating: 5 },
    { type: 'cta', sub: 'صيدلية ٢٤ ساعة', cta: 'اطلب *الآن*', button: { kind: 'whatsapp', text: 'اطلب عبر واتساب' }, phone: '05X XXX XXXX' },
  ],
};
