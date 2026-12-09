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
    { type: 'logo', dur: 1.57 },
    { type: 'hook', small: '١٠ كانون الأول', big: 'يوم *النصر*', bigSize: 230, dur: 2.87 },
    { type: 'hero', image: 'img/flag.png', title: 'العراق *سيّد* نفسه', sub: 'يوم السيادة العراقية', dur: 3.83, surface: BLACK },
    { type: 'counter', title: 'يوم *الفخر*', from: 2014, to: 2017, grouping: false, label: 'عام إعلان النصر على داعش', dur: 4.09 },
    { type: 'pills', title: '*نستذكر* بفخر', items: ['شهداؤنا الأبرار', 'قواتنا البطلة', 'وحدة العراقيين'], dur: 4.52 },
    { type: 'stamp', title: '*عهدنا* للوطن', lines: ['عراق', 'حُرّ', 'موحّد'], dur: 2.87, surface: RED },
    { type: 'tagline', dur: 2.78 },
    { type: 'cta', sub: 'يوم السيادة ويوم النصر', cta: '*كل عام*\nوالعراق بخير', button: { kind: 'none', text: '#يوم_النصر' }, dur: 3.57 },
  ],
};
