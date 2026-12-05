'use client';

import React from 'react';
import { Target, Loader2, RefreshCw, Play, ShieldCheck } from 'lucide-react';
import type { NextBestActionItem, NextBestActionReport } from '@/types/cognitive';

interface NextBestActionProps {
  report: NextBestActionReport | null;
  loading: boolean;
  error: string | null;
  onRetry: () => void;
  onStartActivity: (action: NextBestActionItem) => void;
}

export default function NextBestAction({
  report,
  loading,
  error,
  onRetry,
  onStartActivity,
}: NextBestActionProps) {
  return (
    <section className="p-6 rounded-3xl bg-[#090d16]/85 border border-[#1f2937]/60 backdrop-blur-xl space-y-5 relative overflow-hidden">
      <div className="absolute top-0 left-0 w-full h-[2px] bg-gradient-to-r from-purple-500 via-indigo-500 to-cyan-400" />

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="h-9 w-9 rounded-xl bg-purple-500/15 border border-purple-500/30 flex items-center justify-center text-purple-400">
            <Target className="h-5 w-5" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white">Next Best Action Engine</h3>
            <p className="text-xs text-gray-400">
              Priority-ranked learning interventions from your real evidence
            </p>
          </div>
        </div>

        {report && (
          <span className="text-[10px] font-bold px-2.5 py-1 rounded-full bg-cyan-500/10 border border-cyan-500/25 text-cyan-300">
            {report.response_source}
          </span>
        )}
      </div>

      {loading ? (
        <div className="py-10 flex flex-col items-center justify-center text-gray-400 gap-2">
          <Loader2 className="h-6 w-6 text-purple-400 animate-spin" />
          <span className="text-xs font-medium">Ranking personalized interventions...</span>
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
      ) : !report ? (
        <div className="p-5 rounded-2xl bg-gray-950/60 border border-gray-800/80 text-center text-xs text-gray-400">
          No recommendations available yet.
        </div>
      ) : (
        <div className="space-y-4">
          {/* Primary Action */}
          <div className="p-5 rounded-2xl bg-gradient-to-br from-purple-950/40 to-cyan-950/20 border border-purple-500/30 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="text-[10px] font-extrabold uppercase px-2.5 py-0.5 rounded-md bg-purple-600 text-white">
                  Priority {report.primary_action.priority}
                </span>
                <span className="text-xs font-bold text-cyan-300 uppercase tracking-wider">
                  {report.primary_action.action_type.replace(/_/g, ' ')}
                </span>
              </div>
              {report.primary_action.verification_required && (
                <span className="text-[10px] font-bold text-amber-300 flex items-center gap-1">
                  <ShieldCheck className="h-3.5 w-3.5" /> Verification Required
                </span>
              )}
            </div>

            <div>
              <h4 className="text-base font-black text-white">{report.primary_action.concept}</h4>
              <p className="text-xs text-gray-200 mt-1">{report.primary_action.recommended_activity}</p>
              <p className="text-[11px] text-gray-400 mt-1">{report.primary_action.reason}</p>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
              <span className="text-[11px] text-emerald-300">
                Outcome: {report.primary_action.expected_learning_outcome}
              </span>
              <button
                type="button"
                onClick={() => onStartActivity(report.primary_action)}
                className="px-4 py-2 rounded-xl bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-700 hover:to-indigo-700 text-white text-xs font-bold flex items-center gap-1.5 transition-all"
              >
                <Play className="h-3.5 w-3.5" />
                Start Activity
              </button>
            </div>
          </div>

          {/* Secondary Ranked Actions */}
          {report.recommendations.length > 1 && (
            <div className="space-y-2">
              {report.recommendations.slice(1, 4).map((rec, idx) => (
                <div
                  key={`${rec.action_type}-${rec.concept}-${idx}`}
                  className="p-3.5 rounded-2xl bg-gray-950/60 border border-gray-800/80 flex items-center justify-between gap-3"
                >
                  <div className="space-y-0.5">
                    <div className="flex items-center gap-2">
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-gray-800 text-gray-300">
                        P{rec.priority}
                      </span>
                      <span className="text-xs font-bold text-white">{rec.concept}</span>
                      <span className="text-[10px] text-purple-300 uppercase font-semibold">
                        {rec.action_type.replace(/_/g, ' ')}
                      </span>
                    </div>
                    <p className="text-[11px] text-gray-400">{rec.recommended_activity}</p>
                  </div>
                  <button
                    type="button"
                    onClick={() => onStartActivity(rec)}
                    className="px-3 py-1.5 rounded-xl bg-gray-900 hover:bg-purple-600/20 border border-gray-700 hover:border-purple-500/40 text-xs font-bold text-gray-200 shrink-0 transition-colors"
                  >
                    Start
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
