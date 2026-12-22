// Which font draws which writing system. The build looks at the characters that are
// really used, so a match file can mix scripts and still render without empty boxes.
export const SCRIPTS = {
  Bengali: ['noto-sans-bengali', 'bengali'], Devanagari: ['noto-sans-devanagari', 'devanagari'], Arabic: ['noto-sans-arabic', 'arabic'],
  Hebrew: ['noto-sans-hebrew', 'hebrew'], Thai: ['noto-sans-thai', 'thai'], Tamil: ['noto-sans-tamil', 'tamil'], Telugu: ['noto-sans-telugu', 'telugu'],
  Gujarati: ['noto-sans-gujarati', 'gujarati'], Gurmukhi: ['noto-sans-gurmukhi', 'gurmukhi'], Kannada: ['noto-sans-kannada', 'kannada'],
  Malayalam: ['noto-sans-malayalam', 'malayalam'], Oriya: ['noto-sans-oriya', 'oriya'], Sinhala: ['noto-sans-sinhala', 'sinhala'],
  Khmer: ['noto-sans-khmer', 'khmer'], Lao: ['noto-sans-lao', 'lao'], Myanmar: ['noto-sans-myanmar', 'myanmar'],
  Georgian: ['noto-sans-georgian', 'georgian'], Armenian: ['noto-sans-armenian', 'armenian'], Ethiopic: ['noto-sans-ethiopic', 'ethiopic'],
  Cyrillic: ['noto-sans', 'cyrillic', 'cyrillic-ext'], Greek: ['noto-sans', 'greek', 'greek-ext'],
  Hangul: ['noto-sans-kr', 'korean'], Hiragana: ['noto-sans-jp', 'japanese'], Katakana: ['noto-sans-jp', 'japanese'],
};
const HAN = { ja: ['noto-sans-jp', 'japanese'], ko: ['noto-sans-kr', 'korean'], hant: ['noto-sans-tc', 'chinese-traditional'], hans: ['noto-sans-sc', 'chinese-simplified'] };
export const BASE = ['noto-sans', 'latin', 'latin-ext', 'vietnamese'];
export const base = (lang) => lang.toLowerCase().split('-')[0];
export const isRtl = (lang) => ['ar', 'fa', 'ur', 'he', 'ps', 'sd', 'ug', 'yi', 'dv', 'ckb'].includes(base(lang));
export const noSpaces = (lang) => ['ja', 'zh', 'th', 'lo', 'km', 'my', 'yue'].includes(base(lang));
const DIGITS = { bn: 'beng', as: 'beng', ar: 'arab', ckb: 'arab', sd: 'arab', fa: 'arabext', ur: 'arabext', ps: 'arabext', hi: 'deva', mr: 'deva', ne: 'deva', my: 'mymr', th: 'thai', ta: 'tamldec', te: 'telu', gu: 'gujr', pa: 'guru', kn: 'knda', ml: 'mlym', or: 'orya', km: 'khmr', lo: 'laoo', bo: 'tibt' };
export function nativeDigits(lang) {
  const nu = DIGITS[base(lang)]; if (!nu) return null;
  const f = new Intl.NumberFormat('en', { numberingSystem: nu, useGrouping: false });
  return Array.from({ length: 10 }, (_, i) => f.format(i));
}

export function fontsFor(text, lang) {
  const need = [BASE], unknown = new Set();
  const add = (f) => { if (!need.some((n) => n[0] === f[0] && n[1] === f[1])) need.push(f); };
  for (const ch of new Set(text)) {
    if (/[\p{Script=Latin}\p{Script=Common}\p{Script=Inherited}]/u.test(ch)) continue;
    if (/\p{Script=Han}/u.test(ch)) {
      const l = lang.toLowerCase();
      add(HAN[base(l)] || (/hant|-tw|-hk|-mo/.test(l) || base(l) === 'yue' ? HAN.hant : HAN.hans));
      continue;
    }
    const hit = Object.keys(SCRIPTS).find((s) => new RegExp(`\\p{Script=${s}}`, 'u').test(ch));
    if (hit) add(SCRIPTS[hit]); else unknown.add(ch);
  }
  return { need, unknown: [...unknown] };
}

export const UI_EN = { goal: 'GOAL!', fulltime: 'FULL TIME', reconstructed: 'Positions reconstructed from match reports' };
