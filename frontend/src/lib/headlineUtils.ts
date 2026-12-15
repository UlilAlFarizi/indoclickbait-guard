import type { SingleAnalysisResult } from '../types/api';

export interface SanitizedHeadlineResult {
  cleaned: string;
  original: string;
  wasCleaned: boolean;
}

const KOMPAS_TRIBUN_WRAPPER_RE =
  /^\s*Artikel\s+ini\s+telah\s+tayang\s+di\s+[^\n"]+?\s+dengan\s+judul\s+["“”']([^"“”']{3,})["“”'][\s\S]*$/i;

const TRAILING_PROMO_PATTERNS: RegExp[] = [
  /\s*(?:[.\-–—|]\s*)?Baca\s+artikel\b[\s\S]*?(?:selengkapnya\b[\s\S]*$|Download\s+(?:Apps?|Aplikasi)\b[\s\S]*$)/i,
  /\s*(?:[.\-–—|]\s*)?Artikel\s+ini\s+telah\s+tayang\s+di\s+\S+[\s\S]*$/i,
  /\s*(?:[.\-–—|]\s*)?Download\s+(?:Apps?|Aplikasi)\s+[\w.\s]+?(?:Sekarang\b[\s\S]*$|$)/i,
  /\s*(?:[.\-–—|]\s*)?Unduh\s+(?:Apps?|Aplikasi)\s+[\w.\s]+?(?:Sekarang\b[\s\S]*$|$)/i,
  /\s*(?:[.\-–—|]\s*)?Klik\s+untuk\s+baca\s*:?\s*https?:\/\/\S+[\s\S]*$/i,
  /\s*(?:[.\-–—|]\s*)?Baca\s+selengkapnya\s+di\s+(?:sini|https?:\/\/\S+)[\s\S]*$/i,
  /\s*(?:[.\-–—|]\s*)?Simak\s+(?:berita|informasi|update)\s+(?:selengkapnya|lainnya)\s+di\s+[\s\S]*$/i,
  /\s*(?:[.\-–—|]\s*)?Ikuti\s+(?:berita|update|saluran|channel)\s+[\w.\s]+?\s+di\s+(?:WhatsApp|Telegram|Google\s+News)\b[\s\S]*$/i,
  /\s*(?:[.\-–—|]\s*)?Sumber\s*:\s*https?:\/\/\S+\s*$/i,
];

const TRAILING_URL_AFTER_HEADLINE_RE = /^(.{15,}?)\s+https?:\/\/\S+\s*$/i;

export function sanitizePromoHeadline(rawInput: string): SanitizedHeadlineResult {
  const normalizedOriginal = rawInput.replace(/[\r\n\t]+/g, ' ').replace(/\s{2,}/g, ' ').trim();
  if (!normalizedOriginal) {
    return { cleaned: rawInput, original: rawInput, wasCleaned: false };
  }

  let working = normalizedOriginal;
  let matchedPromo = false;

  const wrapperMatch = working.match(KOMPAS_TRIBUN_WRAPPER_RE);
  if (wrapperMatch && wrapperMatch[1]) {
    working = wrapperMatch[1].trim();
    matchedPromo = true;
  }

  for (const pattern of TRAILING_PROMO_PATTERNS) {
    const next = working.replace(pattern, '').trim();
    if (next !== working && next.length >= 3) {
      working = next;
      matchedPromo = true;
    }
  }

  const trailingUrlMatch = working.match(TRAILING_URL_AFTER_HEADLINE_RE);
  if (trailingUrlMatch && trailingUrlMatch[1].trim().length >= 15) {
    working = trailingUrlMatch[1].trim();
    matchedPromo = true;
  }

  working = working.replace(/\s*[|–—-]\s*$/, '').trim();

  if (!matchedPromo || working === normalizedOriginal || working.length < 3) {
    return { cleaned: rawInput, original: rawInput, wasCleaned: false };
  }

  return {
    cleaned: working.slice(0, 500),
    original: normalizedOriginal.slice(0, 500),
    wasCleaned: true,
  };
}

export interface HomepageUrlCheck {
  isHomepage: boolean;
  hostname: string | null;
}

const TRACKING_PARAM_PREFIXES = ['utm_', 'fbclid', 'gclid', 'ref', 'source'];

export function checkPortalHomepageUrl(rawUrl: string): HomepageUrlCheck {
  const trimmed = rawUrl.trim();
  if (!/^https?:\/\/.+/i.test(trimmed)) {
    return { isHomepage: false, hostname: null };
  }

  try {
    const parsed = new URL(trimmed);
    const hostname = parsed.hostname.toLowerCase().replace(/\.$/, '');
    if (!hostname || !hostname.includes('.')) {
      return { isHomepage: false, hostname: null };
    }

    const cleanPath = parsed.pathname.replace(/\/+$/, '');
    const isRootOrIndex = cleanPath === '' || /^\/index\.(?:html?|php|asp|aspx)$/i.test(cleanPath);
    if (!isRootOrIndex) {
      return { isHomepage: false, hostname };
    }

    const nonTrackingParams = Array.from(parsed.searchParams.keys()).filter((key) => {
      const lower = key.toLowerCase();
      return !TRACKING_PARAM_PREFIXES.some(
        (prefix) => lower === prefix || lower.startsWith(prefix),
      );
    });

    if (nonTrackingParams.length > 0) {
      return { isHomepage: false, hostname };
    }

    return { isHomepage: true, hostname };
  } catch {
    return { isHomepage: false, hostname: null };
  }
}

export interface LexicalSignals {
  exclamation_count: number;
  question_count: number;
  caps_ratio: number;
  char_length: number;
  word_count: number;
  starts_with_number: 0 | 1;
  trigger_score: number;
}

export function computeLexicalSignals(rawTitle: string, triggerWords: string[]): LexicalSignals {
  const raw = rawTitle ?? '';
  const stripped = raw.trim();

  const exclamation_count = (raw.match(/!/g) ?? []).length;
  const question_count = (raw.match(/\?/g) ?? []).length;

  const alphaWords = raw.match(/[A-Za-z]+/g) ?? [];
  const allCapsCount = alphaWords.filter(
    (word) => word.length >= 2 && word === word.toUpperCase(),
  ).length;
  const caps_ratio = alphaWords.length > 0 ? allCapsCount / alphaWords.length : 0;

  const char_length = stripped.length;
  const word_count = stripped.length > 0 ? stripped.split(/\s+/).length : 0;
  const starts_with_number: 0 | 1 = /^\s*\d+\b/.test(raw) ? 1 : 0;
  const trigger_score = triggerWords.length;

  return {
    exclamation_count,
    question_count,
    caps_ratio,
    char_length,
    word_count,
    starts_with_number,
    trigger_score,
  };
}

export function formatAnalysisSummary(
  result: SingleAnalysisResult,
  signals: LexicalSignals,
): string {
  const scoreFormatted = result.clickbait_score.toLocaleString('id-ID', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
  const triggerList =
    result.trigger_words.length > 0 ? result.trigger_words.join(', ') : 'Tidak ditemukan';

  const lines = [
    '[IndoClickbait Guard — Ringkasan Pemeriksaan Redaksi]',
    `Judul: "${result.title}"`,
    `Kategori Risiko: ${result.risk_category} (${scoreFormatted}% | Label: ${result.label})`,
    `Kata Pemicu: ${triggerList}`,
    `7 Sinyal Leksikal: !=${signals.exclamation_count}, ?=${signals.question_count}, caps_ratio=${signals.caps_ratio.toFixed(2)}, char=${signals.char_length}, kata=${signals.word_count}, angka_awal=${signals.starts_with_number}, skor_pemicu=${signals.trigger_score}`,
    `Kemiripan Pola Clickbait: ${result.pattern_similarity.toFixed(4)} (${(result.pattern_similarity * 100).toFixed(1)}%)`,
  ];

  if (result.body_similarity !== null) {
    lines.push(
      `Cosine Similarity Judul-Isi: ${result.body_similarity.toFixed(4)} (${(result.body_similarity * 100).toFixed(1)}%)`,
    );
  }

  if ('source_url' in result && result.source_url) {
    lines.push(`Sumber URL: ${result.source_url}`);
  }

  lines.push(`Waktu Inferensi: ${result.inference_time_ms.toFixed(2)} ms (Arsip #${result.id})`);
  return lines.join('\n');
}
