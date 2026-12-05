'use client';

import React, { useState } from 'react';
import {
  AlertOctagon,
  ChevronDown,
  ChevronUp,
  Loader2,
  RefreshCw,
  CheckCircle,
  Sparkles,
  MessageSquare,
} from 'lucide-react';
import type { MisconceptionReport as MisconceptionReportType } from '@/types/cognitive';

interface MisconceptionReportProps {
  report: MisconceptionReportType | null;
  loading: boolean;
  error: string | null;
  onRetry: () => void;
  onOpenTutorForConcept: (concept: string, misconception: string) => void;
}

export default function MisconceptionReport({
  report,
  loading,
  error,
  onRetry,
  onOpenTutorForConcept,
}: MisconceptionReportProps) {
  const [expandedConcept, setExpandedConcept] = useState<string | null>(null);

  return (
    <section className="p-6 rounded-3xl bg-[#090d16]/85 border border-[#1f2937]/60 backdrop-blur-xl space-y-5 relative overflow-hidden">
      <div className="absolute top-0 left-0 w-full h-[2px] bg-gradient-to-r from-amber-500 to-purple-500" />

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="h-9 w-9 rounded-xl bg-amber-500/15 border border-amber-500/30 flex items-center justify-center text-amber-400">
            <AlertOctagon className="h-5 w-5" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white">Misconception Detective</h3>
            <p className="text-xs text-gray-400">
              Recurring conceptual errors &amp; confidence-mismatch diagnostics
            </p>
          </div>
        </div>

        {report && (
          <span className="text-[11px] font-bold px-3 py-1 rounded-full bg-gray-900 border border-gray-700 text-gray-300">
            {report.total_incorrect_attempts} incorrect / {report.total_attempts_analyzed} analyzed
          </span>
        )}
      </div>

      {loading ? (
        <div className="py-10 flex flex-col items-center justify-center text-gray-400 gap-2">
          <Loader2 className="h-6 w-6 text-amber-400 animate-spin" />
          <span className="text-xs font-medium">Analyzing misconception evidence...</span>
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
      ) : !report || report.misconceptions.length === 0 ? (
        <div className="p-5 rounded-2xl bg-gray-950/60 border border-gray-800/80 text-center space-y-2">
          <CheckCircle className="h-7 w-7 text-emerald-400 mx-auto" />
          <p className="text-sm font-semibold text-white">
            {report?.total_attempts_analyzed
              ? 'No Misconceptions Detected'
              : 'Insufficient Evidence for Misconception Detection'}
          </p>
          <p className="text-xs text-gray-400">
            {report?.total_attempts_analyzed
              ? 'Your recorded attempts do not show recurring conceptual error patterns.'
              : 'Submit quiz answers to enable evidence-backed misconception analysis.'}
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {report.misconceptions.map((item) => {
            const isExpanded = expandedConcept === item.concept;
            const severityBadge =
              item.severity === 'high'
                ? 'bg-red-500/15 text-red-300 border-red-500/30'
                : item.severity === 'medium'
                ? 'bg-amber-500/15 text-amber-300 border-amber-500/30'
                : 'bg-gray-800 text-gray-300 border-gray-700';

            return (
              <div
                key={item.concept}
                className="rounded-2xl bg-gray-950/60 border border-gray-800/80 overflow-hidden transition-colors hover:border-purple-500/30"
              >
                <button
                  type="button"
                  onClick={() => setExpandedConcept(isExpanded ? null : item.concept)}
                  className="w-full p-4 text-left flex items-start justify-between gap-4"
                >
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-bold text-white">{item.concept}</span>
                      <span className={`text-[10px] font-bold px-2 py-0.5 rounded border uppercase ${severityBadge}`}>
                        {item.severity}
                      </span>
                      <span
                        className={`text-[10px] font-bold px-2 py-0.5 rounded border ${
                          item.evidence_sufficient
                            ? 'bg-purple-500/10 text-purple-300 border-purple-500/30'
                            : 'bg-gray-800 text-gray-400 border-gray-700'
                        }`}
                      >
                        {item.evidence_sufficient ? 'Verified Pattern' : 'Insufficient Evidence'}
                      </span>
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-300 border border-cyan-500/25">
                        {item.analysis_source}
                      </span>
                    </div>

                    <p className="text-xs text-amber-200 font-medium">{item.suspected_misconception}</p>
                    <p className="text-[11px] text-gray-400">
                      Evidence: {item.evidence_count} incorrect of {item.total_attempts} attempts ·
                      Latest error: <span className="text-gray-300">{item.example_incorrect_response}</span>
                    </p>
                  </div>

                  <div className="text-gray-400 shrink-0 mt-1">
                    {isExpanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                  </div>
                </button>

                {isExpanded && (
                  <div className="px-4 pb-4 pt-2 border-t border-gray-800/70 space-y-3 bg-gray-950/40">
                    <div className="space-y-1">
                      <span className="text-[10px] font-bold uppercase tracking-wider text-cyan-400">
                        Corrective Explanation
                      </span>
                      <p className="text-xs text-gray-200 leading-relaxed">
                        {item.explanation.simple_explanation}
                      </p>
                    </div>

                    <div className="space-y-1">
                      <span className="text-[10px] font-bold uppercase tracking-wider text-purple-300">
                        Step-by-Step Correction
                      </span>
                      <ul className="space-y-1 text-xs text-gray-300 list-disc pl-4">
                        {item.explanation.step_by_step_correction.map((step, i) => (
                          <li key={i}>{step}</li>
                        ))}
                      </ul>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                      <div className="p-3 rounded-xl bg-gray-900/70 border border-gray-800">
                        <span className="text-[10px] font-bold uppercase text-gray-400 block">
                          Recommended Action
                        </span>
                        <span className="text-gray-200 mt-0.5 block">
                          {item.recommended_corrective_action}
                        </span>
                      </div>
                      <div className="p-3 rounded-xl bg-gray-900/70 border border-gray-800">
                        <span className="text-[10px] font-bold uppercase text-gray-400 block">
                          Verification Requirement
                        </span>
                        <span className="text-gray-200 mt-0.5 block">
                          {item.verification_question_requirement}
                        </span>
                      </div>
                    </div>

                    <div className="flex items-center justify-between pt-1">
                      <span className="text-[11px] text-gray-400 flex items-center gap-1">
                        <Sparkles className="h-3.5 w-3.5 text-cyan-400" />
                        Prerequisite gap: <strong className="text-gray-200">{item.prerequisite_gap}</strong>
                      </span>
                      <button
                        type="button"
                        onClick={() => onOpenTutorForConcept(item.concept, item.suspected_misconception)}
                        className="px-3.5 py-2 rounded-xl bg-purple-600 hover:bg-purple-700 text-white text-xs font-bold flex items-center gap-1.5 transition-colors"
                      >
                        <MessageSquare className="h-3.5 w-3.5" />
                        Fix with AI Tutor
                      </button>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
