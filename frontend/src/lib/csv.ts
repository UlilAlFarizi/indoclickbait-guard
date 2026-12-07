import type { PredictBatchResponse } from '../types/api';

const HEADER_CANDIDATES = new Set(['title', 'judul', 'headline', 'judul_berita', 'judul berita']);

function parseCsvRows(raw: string): string[][] {
  const rows: string[][] = [];
  let currentRow: string[] = [];
  let currentCell = '';
  let inQuotes = false;

  const normalized = raw.replace(/^\uFEFF/, '').replace(/\r\n/g, '\n').replace(/\r/g, '\n');

  for (let i = 0; i < normalized.length; i += 1) {
    const ch = normalized[i];
    if (inQuotes) {
      if (ch === '"') {
        if (normalized[i + 1] === '"') {
          currentCell += '"';
          i += 1;
        } else {
          inQuotes = false;
        }
      } else {
        currentCell += ch;
      }
    } else if (ch === '"') {
      inQuotes = true;
    } else if (ch === ',') {
      currentRow.push(currentCell.trim());
      currentCell = '';
    } else if (ch === '\n') {
      currentRow.push(currentCell.trim());
      if (currentRow.some((cell) => cell.length > 0)) {
        rows.push(currentRow);
      }
      currentRow = [];
      currentCell = '';
    } else {
      currentCell += ch;
    }
  }

  currentRow.push(currentCell.trim());
  if (currentRow.some((cell) => cell.length > 0)) {
    rows.push(currentRow);
  }

  return rows;
}

export interface ParsedBatchTitles {
  titles: string[];
  skippedShortCount: number;
  truncatedFromCount: number | null;
  detectedColumn: string | null;
}

export function extractTitlesFromCsvFileText(csvText: string): ParsedBatchTitles {
  const rows = parseCsvRows(csvText);
  if (rows.length === 0) {
    return { titles: [], skippedShortCount: 0, truncatedFromCount: null, detectedColumn: null };
  }

  const firstRow = rows[0];
  const headerIndex = firstRow.findIndex((col) => HEADER_CANDIDATES.has(col.toLowerCase()));

  let startRow = 0;
  let targetCol = 0;
  let detectedColumn: string | null = null;

  if (headerIndex >= 0) {
    startRow = 1;
    targetCol = headerIndex;
    detectedColumn = firstRow[headerIndex];
  } else if (firstRow.length > 1) {
    // Jika multi-kolom tanpa header standar, pilih kolom dengan rata-rata teks terpanjang
    let bestCol = 0;
    let bestAvg = -1;
    for (let col = 0; col < firstRow.length; col += 1) {
      const sample = rows.slice(0, 10);
      const totalLen = sample.reduce((acc, row) => acc + (row[col]?.length ?? 0), 0);
      const avg = totalLen / sample.length;
      if (avg > bestAvg) {
        bestAvg = avg;
        bestCol = col;
      }
    }
    targetCol = bestCol;
  }

  const rawCandidates: string[] = [];
  let skippedShortCount = 0;

  for (let r = startRow; r < rows.length; r += 1) {
    const candidate = (rows[r][targetCol] ?? '').trim();
    if (!candidate) continue;
    if (HEADER_CANDIDATES.has(candidate.toLowerCase())) continue;
    if (candidate.length < 3) {
      skippedShortCount += 1;
      continue;
    }
    rawCandidates.push(candidate.slice(0, 500));
  }

  const truncatedFromCount = rawCandidates.length > 100 ? rawCandidates.length : null;
  return {
    titles: rawCandidates.slice(0, 100),
    skippedShortCount,
    truncatedFromCount,
    detectedColumn,
  };
}

export function parseMultilineTitles(text: string): ParsedBatchTitles {
  const lines = text
    .replace(/\r\n/g, '\n')
    .split('\n')
    .map((line) => line.trim())
    .filter((line) => line.length > 0);

  const valid: string[] = [];
  let skippedShortCount = 0;

  for (const line of lines) {
    if (HEADER_CANDIDATES.has(line.toLowerCase())) continue;
    if (line.length < 3) {
      skippedShortCount += 1;
      continue;
    }
    valid.push(line.slice(0, 500));
  }

  const truncatedFromCount = valid.length > 100 ? valid.length : null;
  return {
    titles: valid.slice(0, 100),
    skippedShortCount,
    truncatedFromCount,
    detectedColumn: null,
  };
}

function escapeCsvCell(value: string | number): string {
  const str = String(value);
  if (/[",\n\r]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

export function downloadBatchResultsCsv(result: PredictBatchResponse): void {
  const headers = [
    'no',
    'judul',
    'label',
    'skor_clickbait_persen',
    'kategori_risiko',
    'kata_pemicu',
    'kemiripan_pola',
    'waktu_inferensi_ms',
  ];

  const lines = [headers.join(',')];
  for (const item of result.items) {
    lines.push(
      [
        item.index + 1,
        escapeCsvCell(item.title),
        escapeCsvCell(item.label),
        item.clickbait_score.toFixed(2),
        escapeCsvCell(item.risk_category),
        escapeCsvCell(item.trigger_words.join('; ')),
        item.pattern_similarity.toFixed(4),
        item.inference_time_ms.toFixed(2),
      ].join(','),
    );
  }

  const blob = new Blob([`\uFEFF${lines.join('\r\n')}`], {
    type: 'text/csv;charset=utf-8;',
  });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = `hasil-audit-clickbait-${new Date().toISOString().slice(0, 10)}.csv`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}
