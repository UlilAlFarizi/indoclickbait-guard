import { AlertCircle, AlertTriangle, CheckCircle2 } from 'lucide-react';
import type { RiskCategory } from '../types/api';

export interface RiskVisualTone {
  badgeClass: string;
  barClass: string;
  accentBorderClass: string;
  topBorderClass: string;
  scoreTextClass: string;
}

export function getRiskVisualTone(category: RiskCategory): RiskVisualTone {
  switch (category) {
    case 'Informatif':
      return {
        badgeClass: 'bg-emerald-50 text-emerald-900 border-emerald-300',
        barClass: 'bg-emerald-700',
        accentBorderClass: 'border-l-emerald-700',
        topBorderClass: 'border-t-emerald-700',
        scoreTextClass: 'text-emerald-900',
      };
    case 'Clickbait Ringan':
      return {
        badgeClass: 'bg-amber-50 text-amber-900 border-amber-300',
        barClass: 'bg-amber-600',
        accentBorderClass: 'border-l-amber-600',
        topBorderClass: 'border-t-amber-600',
        scoreTextClass: 'text-amber-900',
      };
    case 'Clickbait Tinggi':
      return {
        badgeClass: 'bg-red-50 text-red-900 border-red-300',
        barClass: 'bg-red-700',
        accentBorderClass: 'border-l-red-700',
        topBorderClass: 'border-t-red-700',
        scoreTextClass: 'text-red-900',
      };
  }
}

interface RiskBadgeProps {
  category: RiskCategory;
  size?: 'sm' | 'md';
}

export function RiskBadge({ category, size = 'md' }: RiskBadgeProps) {
  const tone = getRiskVisualTone(category);
  const paddingClass = size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-3 py-1 text-xs sm:text-sm';
  const iconClass = size === 'sm' ? 'h-3.5 w-3.5' : 'h-4 w-4';

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded border font-semibold ${paddingClass} ${tone.badgeClass}`}
    >
      {category === 'Informatif' && <CheckCircle2 className={iconClass} aria-hidden="true" />}
      {category === 'Clickbait Ringan' && (
        <AlertTriangle className={iconClass} aria-hidden="true" />
      )}
      {category === 'Clickbait Tinggi' && <AlertCircle className={iconClass} aria-hidden="true" />}
      <span>{category}</span>
    </span>
  );
}
