import {
  Activity,
  Cpu,
  FlaskConical,
  GitCompareArrows,
  Radio,
  ShieldCheck,
  X,
  type LucideIcon,
} from 'lucide-react';
import { useEffect, useRef, useState, type KeyboardEvent, type ReactNode } from 'react';
import { AlgorithmAnalysisTab } from './AlgorithmAnalysisTab';
import { LiveTrainingTab } from './LiveTrainingTab';
import { MetricsErrorTab } from './MetricsErrorTab';
import { PreprocessingFlowTab } from './PreprocessingFlowTab';
import { SoftwareTestingTab } from './SoftwareTestingTab';

interface EpochEvaluationModalProps {
  open: boolean;
  onClose: () => void;
}

interface TabDef {
  id: string;
  label: string;
  icon: LucideIcon;
  render: () => ReactNode;
}

const TABS: TabDef[] = [
  { id: 'live', label: 'Live Training (Epoch)', icon: Radio, render: () => <LiveTrainingTab /> },
  { id: 'preprocessing', label: 'NLP Preprocessing', icon: GitCompareArrows, render: () => <PreprocessingFlowTab /> },
  { id: 'metrics', label: 'Metrics & Error Analysis', icon: FlaskConical, render: () => <MetricsErrorTab /> },
  { id: 'algorithm', label: 'Algorithm & Big-O (Live)', icon: Cpu, render: () => <AlgorithmAnalysisTab /> },
  { id: 'testing', label: 'Software Testing (Live)', icon: ShieldCheck, render: () => <SoftwareTestingTab /> },
];

export function EpochEvaluationModal({ open, onClose }: EpochEvaluationModalProps) {
  const [active, setActive] = useState(0);
  const [visited, setVisited] = useState<Set<number>>(() => new Set([0]));
  const closeRef = useRef<HTMLButtonElement>(null);
  const tabRefs = useRef<(HTMLButtonElement | null)[]>([]);

  useEffect(() => {
    if (!open) return;
    closeRef.current?.focus();
    const onKeyDown = (event: globalThis.KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
    };
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    window.addEventListener('keydown', onKeyDown);
    return () => {
      window.removeEventListener('keydown', onKeyDown);
      document.body.style.overflow = previousOverflow;
    };
  }, [open, onClose]);

  if (!open) return null;

  const select = (index: number) => {
    setActive(index);
    setVisited((prev) => new Set(prev).add(index));
    tabRefs.current[index]?.focus();
  };

  const onTabKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    const last = TABS.length - 1;
    const moves: Record<string, number> = {
      ArrowRight: active === last ? 0 : active + 1,
      ArrowLeft: active === 0 ? last : active - 1,
      Home: 0,
      End: last,
    };
    if (event.key in moves) {
      event.preventDefault();
      select(moves[event.key]);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/60" onClick={onClose}>
      <aside
        role="dialog"
        aria-modal="true"
        aria-labelledby="epoch-modal-title"
        onClick={(event) => event.stopPropagation()}
        className="flex h-full w-full max-w-6xl flex-col overflow-y-auto border-l border-slate-300 bg-[#F8FAFC] font-mono text-slate-900 shadow-2xl"
      >
        <div className="sticky top-0 z-10 border-b border-slate-300 bg-[#F8FAFC] px-5 pt-4">
          <div className="flex items-start justify-between gap-4">
            <div className="space-y-1">
              <h2 id="epoch-modal-title" className="inline-flex items-center gap-2 text-base font-bold text-slate-900">
                <Activity className="h-5 w-5 text-[#1E3A8A]" aria-hidden="true" />
                NLP, Algorithm &amp; Testing Inspector
              </h2>
              <p className="text-xs text-slate-600">
                Inspeksi Live Training (Epoch), NLP Preprocessing, metrik Machine Learning, Big-O Complexity &amp; Latency, serta Live Pytest Suite via SSE Streaming.
              </p>
            </div>
            <button
              ref={closeRef}
              type="button"
              onClick={onClose}
              aria-label="Tutup NLP, Algorithm & Testing Inspector"
              className="rounded border border-slate-300 bg-white p-1.5 text-slate-700 transition hover:bg-slate-100"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
          <div role="tablist" aria-label="Tab NLP, Algorithm & Testing Inspector" className="mt-3 flex gap-1 overflow-x-auto">
            {TABS.map((tab, index) => {
              const selected = index === active;
              return (
                <button
                  key={tab.id}
                  ref={(node) => {
                    tabRefs.current[index] = node;
                  }}
                  role="tab"
                  type="button"
                  id={`eval-tab-${tab.id}`}
                  aria-selected={selected}
                  aria-controls={`eval-panel-${tab.id}`}
                  tabIndex={selected ? 0 : -1}
                  onClick={() => select(index)}
                  onKeyDown={onTabKeyDown}
                  className={`inline-flex shrink-0 items-center gap-1.5 rounded-t border border-b-0 px-3 py-2 text-xs font-semibold transition ${
                    selected
                      ? 'border-slate-300 bg-white text-[#1E3A8A]'
                      : 'border-transparent text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                  }`}
                >
                  <tab.icon className="h-4 w-4" aria-hidden="true" />
                  {tab.label}
                </button>
              );
            })}
          </div>
        </div>

        <div className="px-5 py-5">
          {TABS.map((tab, index) => (
            <div
              key={tab.id}
              role="tabpanel"
              id={`eval-panel-${tab.id}`}
              aria-labelledby={`eval-tab-${tab.id}`}
              hidden={index !== active}
              tabIndex={0}
            >
              {visited.has(index) ? tab.render() : null}
            </div>
          ))}
        </div>
      </aside>
    </div>
  );
}
