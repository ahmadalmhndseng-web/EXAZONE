// Iraqi Sovereignty Day & Victory Day (10 December) — style: heritage (Arabic) — Iraqi flag colours
const RED = { bg: '#B80F22', ink: '#FFFFFF', accent: '#F2D27A', sub: 'rgba(255,255,255,.85)', pill: 'transparent', pillInk: '#fff', stampAcc: '#F2D27A', gold: '#F2D27A', pat: '#000' };
const BLACK = { bg: '#0A0A0A', ink: '#FFFFFF', accent: '#E3283C', sub: 'rgba(255,255,255,.8)', gold: '#D4AF6A', pat: '#1f7a46' };
window.AD = {
  style: 'heritage', lang: 'ar', seed: 10,
  brand: {
    name: 'العراق', tagline: 'وطنٌ سيّد.. ونصرٌ لا يُنسى',
    icon: 'star', primary: '#0B5D34', light: '#FBF8F1', dark: '#111111', gold: '#D4AF6A', secondary: '#D4AF6A',
  },
  scenes: [
    { type: 'logo', dur: 2.2 },
    { type: 'hook', small: '١٠ كانون الأول', big: 'يوم *النصر*', bigSize: 230, dur: 2.9 },
    { type: 'hero', image: 'img/flag.png', title: 'العراق *سيّد* نفسه', sub: 'يوم السيادة العراقية', dur: 3.6, surface: BLACK },
    { type: 'counter', title: 'يوم *الفخر*', from: 2014, to: 2017, grouping: false, label: 'عام إعلان النصر على داعش', dur: 3.0 },
    { type: 'pills', title: '*نستذكر* بفخر', items: ['شهداؤنا الأبرار', 'قواتنا البطلة', 'وحدة العراقيين'], dur: 3.3 },
    { type: 'stamp', title: '*عهدنا* للوطن', lines: ['عراق', 'حُرّ', 'موحّد'], dur: 2.8, surface: RED },
    { type: 'tagline', dur: 2.7 },
    { type: 'cta', sub: 'يوم السيادة ويوم النصر', cta: '*كل عام*\nوالعراق بخير', button: { kind: 'none', text: '#يوم_النصر' }, dur: 5.6 },
  ],
};
