const RED = { bg: '#CE1126', ink: '#fff', accent: '#CFFADC' };
window.AD = {
  style: 'tale', lang: 'ar',
  brand: { name: 'طلباتي', tagline: 'شنو تاكل اليوم؟', icon: 'bag', primary: '#CE1126', secondary: '#007A3D', light: '#FFFFFF', dark: '#00632F' },
  scenes: [
    { type: 'night', title: 'الساعة *١٠* مساءً', cap: 'علي رجع تعبان وجوعان', capAt: 3.3, dur: 6, surface: { bg: '#003D20', ink: '#fff', accent: '#CFFADC' } },
    { type: 'fridge', title: 'شنو آكل *هسّه؟*', cap: 'الثلاجة... فاضية!', dur: 5, surface: { bg: '#E8F5EC', ink: '#00632F', accent: '#CE1126' } },
    { type: 'phone', screen: 'home', title: 'افتح *طلباتي*', dur: 4.5, surface: { bg: '#007A3D', ink: '#fff', accent: '#FFFFFF' } },
    { type: 'phone', screen: 'pick', title: 'اختار *وجبتك*', dur: 2.5, surface: RED },
    { type: 'phone', screen: 'order', tapAt: 1.1, title: 'بضغطة *وحدة*\nاطلب!', dur: 2.5, surface: { bg: '#007A3D', ink: '#fff', accent: '#fff' } },
    { type: 'route', title: 'من الكرخ\nللرصافة', cap: 'الدراجة تعبر دجلة', dur: 8, surface: { bg: '#fff', ink: '#00632F', accent: '#CE1126' } },
    { type: 'door', cap: 'دقّ الباب... والأكل حار!', dur: 4.5, surface: { bg: '#fff', ink: '#00632F', accent: '#CE1126' } },
    { type: 'table', cap: 'والليلة صارت أحلى', dur: 4.5, surface: RED },
    { type: 'cta', sub: 'توصيات الطعام ببغداد', cta: 'حمّل *طلباتي*\n*هسّه!*', note: 'شنو تاكل اليوم؟', button: { kind: 'download', text: 'حمّل التطبيق' }, dur: 7.5, surface: { bg: '#CE1126', ink: '#fff', accent: '#CFFADC', btn: '#fff', btnInk: '#CE1126' } },
  ],
};
