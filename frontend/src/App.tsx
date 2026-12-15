import { useCallback, useEffect, useState } from 'react';
import { BatchResultsView } from './components/BatchResultsView';
import { DeskGuideCard } from './components/DeskGuideCard';
import { EditorialHeader } from './components/EditorialHeader';
import { HistoryTable } from './components/HistoryTable';
import { InspectionDesk, type InspectionMode } from './components/InspectionDesk';
import { ResultCard } from './components/ResultCard';
import {
  ApiRequestError,
  fetchHealth,
  getApiAccessMode,
  getLatestRateLimitQuota,
  predictBatch,
  predictHeadline,
  predictUrl,
  setApiAccessMode,
  subscribeRateLimitQuota,
} from './lib/api';
import type {
  ApiAccessMode,
  HealthResponse,
  HistoryItem,
  PredictBatchResponse,
  RateLimitQuota,
  SingleAnalysisResult,
} from './types/api';

export function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [isCheckingHealth, setIsCheckingHealth] = useState(true);
  const [healthError, setHealthError] = useState<string | null>(null);

  const [apiMode, setApiModeState] = useState<ApiAccessMode>(() => getApiAccessMode());
  const [rateLimitQuota, setRateLimitQuota] = useState<RateLimitQuota | null>(() =>
    getLatestRateLimitQuota(),
  );

  const [mode, setMode] = useState<InspectionMode>('title');
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisError, setAnalysisError] = useState<string | null>(null);

  const [singleResult, setSingleResult] = useState<SingleAnalysisResult | null>(null);
  const [batchResult, setBatchResult] = useState<PredictBatchResponse | null>(null);
  const [historyRefreshTick, setHistoryRefreshTick] = useState(0);

  useEffect(() => subscribeRateLimitQuota(setRateLimitQuota), []);

  const loadHealth = useCallback(() => {
    setIsCheckingHealth(true);
    setHealthError(null);
    fetchHealth()
      .then((data) => setHealth(data))
      .catch((err) => {
        setHealth(null);
        setHealthError(
          err instanceof ApiRequestError
            ? err.message
            : 'Tidak dapat memeriksa status layanan backend.',
        );
      })
      .finally(() => setIsCheckingHealth(false));
  }, []);

  useEffect(() => {
    loadHealth();
  }, [loadHealth]);

  function handleApiModeChange(nextMode: ApiAccessMode) {
    setApiAccessMode(nextMode);
    setApiModeState(nextMode);
    setAnalysisError(null);
  }

  async function handleAnalyzeHeadline(title: string, body: string | null) {
    setIsAnalyzing(true);
    setAnalysisError(null);
    try {
      const res = await predictHeadline({ title, body });
      setBatchResult(null);
      setSingleResult(res);
      setHistoryRefreshTick((n) => n + 1);
    } catch (err) {
      setAnalysisError(
        err instanceof ApiRequestError ? err.message : 'Gagal menganalisis judul berita.',
      );
    } finally {
      setIsAnalyzing(false);
    }
  }

  async function handleAnalyzeUrl(url: string) {
    setIsAnalyzing(true);
    setAnalysisError(null);
    try {
      const res = await predictUrl({ url });
      setBatchResult(null);
      setSingleResult(res);
      setHistoryRefreshTick((n) => n + 1);
    } catch (err) {
      setAnalysisError(
        err instanceof ApiRequestError ? err.message : 'Gagal mengekstrak tautan berita.',
      );
    } finally {
      setIsAnalyzing(false);
    }
  }

  async function handleAnalyzeBatch(titles: string[], saveHistory: boolean) {
    setIsAnalyzing(true);
    setAnalysisError(null);
    try {
      const res = await predictBatch({ titles, save_history: saveHistory });
      setSingleResult(null);
      setBatchResult(res);
      if (saveHistory) setHistoryRefreshTick((n) => n + 1);
    } catch (err) {
      setAnalysisError(
        err instanceof ApiRequestError ? err.message : 'Gagal memproses pemeriksaan batch.',
      );
    } finally {
      setIsAnalyzing(false);
    }
  }

  function handleSelectHistoryItem(item: HistoryItem) {
    setBatchResult(null);
    setSingleResult(item);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  return (
    <div className="flex min-h-screen flex-col bg-[#F8FAFC] text-slate-900">
      <EditorialHeader
        health={health}
        isCheckingHealth={isCheckingHealth}
        healthError={healthError}
        onRefreshHealth={loadHealth}
        apiMode={apiMode}
        rateLimitQuota={rateLimitQuota}
        onApiModeChange={handleApiModeChange}
      />

      <main className="mx-auto w-full max-w-7xl flex-1 space-y-8 px-4 py-6 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12 lg:items-start">
          <div className="lg:col-span-5">
            <InspectionDesk
              mode={mode}
              onModeChange={(next) => {
                setAnalysisError(null);
                setMode(next);
              }}
              isLoading={isAnalyzing}
              errorMessage={analysisError}
              onSubmitHeadline={handleAnalyzeHeadline}
              onSubmitUrl={handleAnalyzeUrl}
              onSubmitBatch={handleAnalyzeBatch}
            />
          </div>

          <div className="lg:col-span-7">
            {singleResult ? (
              <ResultCard result={singleResult} />
            ) : batchResult ? (
              <BatchResultsView batchResult={batchResult} />
            ) : (
              <DeskGuideCard />
            )}
          </div>
        </div>

        <HistoryTable
          refreshTrigger={historyRefreshTick}
          selectedId={singleResult?.id ?? null}
          onSelectHistoryItem={handleSelectHistoryItem}
        />
      </main>

      <footer className="border-t border-slate-200 bg-white py-4 text-xs text-slate-500">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-2 px-4 sm:flex-row sm:px-6 lg:px-8">
          <span>IndoClickbait Guard &mdash; Meja Verifikasi Redaksi Berita Online Indonesia</span>
          <span className="font-mono tabular-nums">Kontrak REST API v1 (/api/v1)</span>
        </div>
      </footer>
    </div>
  );
}

export default App;
