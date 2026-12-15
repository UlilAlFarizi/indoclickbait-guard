import { type ReactNode, useRef, useState } from 'react';

interface SpotlightCardProps {
  as?: 'div' | 'section';
  ariaLabel?: string;
  ariaLabelledBy?: string;
  spotlightColor?: string;
  spotlightRadiusPx?: number;
  className?: string;
  contentClassName?: string;
  children: ReactNode;
}

export function SpotlightCard({
  as = 'div',
  ariaLabel,
  ariaLabelledBy,
  spotlightColor = 'rgba(30, 58, 138, 0.065)',
  spotlightRadiusPx = 380,
  className = '',
  contentClassName = '',
  children,
}: SpotlightCardProps) {
  const containerRef = useRef<HTMLElement | null>(null);
  const [isHovered, setIsHovered] = useState(false);

  function handleMouseMove(e: React.MouseEvent<HTMLElement>) {
    const el = containerRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    el.style.setProperty('--spot-x', `${e.clientX - rect.left}px`);
    el.style.setProperty('--spot-y', `${e.clientY - rect.top}px`);
  }

  const Tag = as;

  return (
    <Tag
      ref={(node: HTMLElement | null) => {
        containerRef.current = node;
      }}
      aria-label={ariaLabel}
      aria-labelledby={ariaLabelledBy}
      onMouseMove={handleMouseMove}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      className={`relative overflow-hidden transition-colors duration-200 ${className}`.trim()}
    >
      <div
        aria-hidden="true"
        className={`pointer-events-none absolute inset-0 transition-opacity duration-300 motion-reduce:hidden ${
          isHovered ? 'opacity-100' : 'opacity-0'
        }`}
        style={{
          background: `radial-gradient(${spotlightRadiusPx}px circle at var(--spot-x, 50%) var(--spot-y, 50%), ${spotlightColor}, transparent 72%)`,
        }}
      />
      <div className={`relative ${contentClassName}`.trim()}>{children}</div>
    </Tag>
  );
}
