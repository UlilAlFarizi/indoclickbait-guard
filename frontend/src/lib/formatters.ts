export const pct = (value: number, digits = 2): string =>
  `${(value * 100).toLocaleString('id-ID', { minimumFractionDigits: digits, maximumFractionDigits: digits })}%`;

export const ms = (value: number, digits = 2): string =>
  `${value.toLocaleString('id-ID', { minimumFractionDigits: digits, maximumFractionDigits: digits })} ms`;
