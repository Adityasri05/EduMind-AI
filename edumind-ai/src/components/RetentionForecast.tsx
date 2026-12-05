'use client';

import React from 'react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip } from 'recharts';
import { Clock, Loader2, RefreshCw, Info, ArrowRight, Flame } from 'lucide-react';
import type { RetentionReport } from '@/types/cognitive';

interface RetentionForecastProps {
  report: RetentionReport | null;
  loading: boolean;
  error: string | null;
  onRetry: () => void;
  onStartRevision: (concept: string) => void;
}

export default function RetentionForecast({
  report,
  loading,
  error,
  onRetry,
  onStartRevision,
}: RetentionForecastProps) {
  const chartData =
    report?.concepts
      .filter((c) => c.retention_estimate !== null)
      .map((c) => ({
        concept: c.concept.length > 14 ? `${c.concept.slice(0, 14)}…` : c.concept,
        retention: c.retention_estimate ?? 0,
      })) ?? [];

  return (
    <section className="p-6 rounded-3xl bg-[#090d16]/85 border border-[#1f2937]/60 backdrop-blur-xl space-y-5 relative overflow-hidden">
      <div className="absolute top-0 left-0 w-full h-[2px] bg-gradient-to-r from-cyan-400 to-emerald-400" />

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="h-9 w-9 rounded-xl bg-cyan-500/15 border border-cyan-500/30 flex items-center justify-center text-cyan-400">
            <Clock className="h-5 w-5" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white">Predictive Retention Forecast</h3>
            <p className="text-xs text-gray-400">
              Exponential-decay memory estimates &amp; scheduled revision intervals
            </p>
          </div>
        </div>

        {report && report.high_priority_concepts.length > 0 && (
          <span className="text-[11px] font-bold px-3 py-1 rounded-full bg-red-500/10 border border-red-500/30 text-red-300 flex items-center gap-1">
            <Flame className="h-3.5 w-3.5" />
            {report.high_priority_concepts.length} High Priority
          </span>
        )}
      </div>

      {loading ? (
        <div className="py-10 flex flex-col items-center justify-center text-gray-400 gap-2">
          <Loader2 className="h-6 w-6 text-cyan-400 animate-spin" />
          <span className="text-xs font-medium">Calculating retention decay estimates...</span>
        </div>
      ) : error ? (
        <div className="p-4 rounded-2xl bg-red-500/10 border border-red-500/30 flex items-center justify-between gap-4">
          <div className="text-xs text-red-200">{error}</div>
          <button
            onClick={onRetry}
            className="px-3 py-1.5 rounded-xl bg-red-500/20 hover:bg-red-500/30 text-red-200 text-xs font-bold flex items-center gap-1.5 shrink-0"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Retry
          </button>
        </div>
      ) : !report || report.overall_status === 'insufficient_history' || report.concepts.length === 0 ? (
        <div className="p-5 rounded-2xl bg-gray-950/60 border border-gray-800/80 text-center space-y-2">
          <Clock className="h-7 w-7 text-cyan-400 mx-auto" />
          <p className="text-sm font-semibold text-white">Insufficient Recall History</p>
          <p className="text-xs text-gray-400 max-w-md mx-auto">
            No recall reviews recorded yet. Complete a quiz or flashcard review to generate
            evidence-based retention estimates.
          </p>
        </div>
      ) : (
        <>
          {chartData.length > 0 && (
            <div className="h-48 w-full p-3 rounded-2xl bg-gray-950/60 border border-gray-800/70">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <XAxis dataKey="concept" stroke="#6b7280" fontSize={10} />
                  <YAxis domain={[0, 100]} stroke="#6b7280" fontSize={10} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#090d16',
                      border: '1px solid #374151',
                      borderRadius: '12px',
                      fontSize: '12px',
                    }}
                  />
                  <Bar dataKey="retention" fill="#22d3ee" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}

          <div className="space-y-2.5">
            {report.concepts.map((item) => {
              const priorityCls =
                item.review_priority === 'high'
                  ? 'bg-red-500/15 text-red-300 border-red-500/30'
                  : item.review_priority === 'medium'
                  ? 'bg-amber-500/15 text-amber-300 border-amber-500/30'
                  : 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30';

              const nextDateStr = item.next_review
                ? new Date(item.next_review).toLocaleString([], {
                    month: 'short',
                    day: 'numeric',
                    hour: '2-digit',
                    minute: '2-digit',
                  })
                : 'Not scheduled';

              return (
                <button
                  key={item.concept}
                  type="button"
                  onClick={() => onStartRevision(item.concept)}
                  className="w-full p-3.5 rounded-2xl bg-gray-950/60 hover:bg-gray-900/70 border border-gray-800/80 hover:border-cyan-500/30 flex items-center justify-between gap-4 text-left transition-all"
                >
                  <div className="space-y-1">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-sm font-bold text-white">{item.concept}</span>
                      <span className={`text-[10px] font-bold px-2 py-0.5 rounded border uppercase ${priorityCls}`}>
                        {item.review_priority} priority
                      </span>
                    </div>
                    <p className="text-[11px] text-gray-400">
                      Stability: <strong className="text-gray-200">{item.memory_stability ?? '—'}d</strong> ·
                      Next revision: <strong className="text-cyan-300">{nextDateStr}</strong>{' '}
                      {item.recommended_interval_label ? `(${item.recommended_interval_label})` : ''}
                    </p>
                  </div>

                  <div className="flex items-center gap-3 shrink-0">
                    <div className="text-right">
                      <span className="text-base font-black text-cyan-400 block">
                        {item.retention_estimate !== null ? `${item.retention_estimate.toFixed(0)}%` : '—'}
                      </span>
                      <span className="text-[10px] text-gray-500">Est. Retention</span>
                    </div>
                    <ArrowRight className="h-4 w-4 text-gray-400" />
                  </div>
                </button>
              );
            })}
          </div>

          <div className="p-3 rounded-xl bg-cyan-500/5 border border-cyan-500/20 text-[11px] text-cyan-200/80 flex items-start gap-2">
            <Info className="h-4 w-4 text-cyan-400 shrink-0 mt-0.5" />
            <span>{report.estimate_disclaimer}</span>
          </div>
        </>
      )}
    </section>
  );
}
