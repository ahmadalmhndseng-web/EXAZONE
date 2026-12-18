// Everything a non-programmer may want to edit: words, names, colours and timings (seconds).
// The renderer (main.js) reads only this file for content.

export const BRAND = { name: 'Nabra', tagline: "Translation that knows who's reading.", note: 'Concept film · placeholder product name' };

export const COLORS = {
  bgNeutral: '#EEF0F4', bgFriend: '#FBEAE2', bgClient: '#E5ECF6', bgEnd: '#F3F1FB',
  ink: '#1B1F2A', muted: '#6B7080',
  meaningBg: '#EDE6FF', meaningInk: '#5531D9', violet: '#6A45F0',
  friend: '#FF6A4D', client: '#FFFFFF', clientInk: '#14213D', reply: '#FFFFFF',
};

// Headlines: one place to read, top centre. [text, in, out]
export const HEADLINES = [
  ['One invitation.', 0.55, 3.35],
  ['Written to a friend.', 3.8, 7.35],
  ['Written to a new client.', 8.3, 12.45],
  ['Different words. Same dinner.', 12.95, 16.45],
];

// Tokens: [id, text, flags]  flags: m = meaning (travels between versions), n = no space before, br = line break
export const SOURCE_AR = [
  ['a1', 'ندعوك'], ['a2', 'إلى'], ['din', 'العشاء', 'm'], ['a3', 'يوم'], ['thu', 'الخميس', 'm'], ['a4', 'الساعة'], ['sev', 'السابعة', 'm'],
];
export const SOURCE_LINE = 'ندعوك إلى العشاء يوم الخميس الساعة السابعة';

export const NEUTRAL = [
  ['we', 'We'], ['invite', 'invite'], ['you', 'you'], ['to', 'to'], ['din', 'dinner', 'm'], ['on', 'on'],
  ['thu', 'Thursday', 'm'], ['at', 'at'], ['sev', '7', 'm'], ['dot', '.', 'n'],
];
export const FRIEND = [
  ['hey', 'Hey!'], ['din', 'Dinner', 'm'], ['at2', 'at'], ['ours', 'ours'], ['on', 'on'], ['thu', 'Thursday', 'm'],
  ['c1', ',', 'n'], ['sev', '7', 'm'], ['ish', '-ish?', 'n'], ['you', 'You'], ['in', 'in?'],
];
export const CLIENT = [
  ['dear', 'Dear'], ['ms', 'Ms.'], ['had', 'Haddad,'], ['br1', '', 'br'],
  ['we', 'We'], ['would', 'would'], ['be', 'be'], ['del', 'delighted'], ['to', 'to'], ['host', 'host'], ['you', 'you'],
  ['for', 'for'], ['din', 'dinner', 'm'], ['on', 'on'], ['thu', 'Thursday', 'm'], ['at', 'at'], ['sev', '7:00 pm', 'm'], ['dot', '.', 'n'],
];
export const CLIENT_SIGNED = [...CLIENT, ['br2', '', 'br'], ['br3', '', 'br'], ['kr', 'Kind'], ['kr2', 'regards,'], ['br4', '', 'br'], ['sig1', 'Layla'], ['sig2', 'Mansour']];

export const REPLY = "I'm in! What can I bring?";
export const EMAIL = { to: 'To: Ms. Haddad', subject: 'Subject: Dinner on Thursday, 7:00 pm', send: 'Send', sent: 'Sent' };
export const TOGGLE = { label: 'To', a: 'Friend', b: 'New client' };

// Beat grid: 120 BPM, one beat = 0.5 s. Main events land on beats.
export const T = {
  translate: 0.45, toggleIn: 1.8, friend: 3.5, sendFriend: 5.5, reply: 6.6, back: 7.4, client: 8.0,
  sign: 10.0, press: 11.5, compare: 12.5, link: 13.25, end: 16.5, mark: 17.0, dur: 20.0,
};
