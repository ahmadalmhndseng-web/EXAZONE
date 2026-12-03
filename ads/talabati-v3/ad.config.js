const W = { bg: '#ffffff', ink: '#00632F', accent: '#CE1126' };
window.AD = {
  style: 'baghdad', lang: 'ar',
  brand: { name: 'طلباتي', tagline: 'شنو تاكل اليوم؟', icon: 'bag', primary: '#CE1126', secondary: '#007A3D', light: '#FFFFFF', dark: '#00632F' },
  scenes: [
    { type: 'hook', small: '', big: 'شنو تاكل\n*اليوم؟*', bigSize: 170, icons: ['burger', 'pizza', 'fries', 'cup'], dur: 1.5, surface: W },
    { type: 'phone', screen: 'home', title: 'افتح *طلباتي*', dur: 1.5 },
    { type: 'phone', screen: 'pick', title: 'اختار *أحلى*\n*الأكلات*', dur: 1.5 },
    { type: 'phone', screen: 'order', title: 'بضغطة *وحدة*\nاطلب!', dur: 1.5, surface: { bg: '#CE1126', ink: '#fff', accent: '#CFFADC' } },
    { type: 'map', title: 'بالـ*رصافة*\nلو بالـ*كرخ*؟', highlight: 'both', arrows: false, dur: 1.5, surface: W },
    { type: 'map', title: 'الدراجة توصلك\n*بسرعة*', highlight: 'both', arrows: true, bike: true, dur: 1.5, surface: W },
    { type: 'ride', title: 'لحد *باب*\n*بيتك*', dur: 1.5, surface: W },
    { type: 'cta', sub: 'توصيات الطعام ببغداد', cta: 'حمّل *طلباتي*\n*هسّه!*', button: { kind: 'download', text: 'حمّل التطبيق' }, dur: 4.5, surface: { bg: '#CE1126', ink: '#fff', accent: '#CFFADC', btn: '#fff', btnInk: '#CE1126' } },
  ],
};
