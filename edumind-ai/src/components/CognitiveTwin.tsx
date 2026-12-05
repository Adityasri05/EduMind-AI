'use client';

import React from 'react';
import {
  Brain,
  CheckCircle2,
  AlertTriangle,
  HelpCircle,
  Loader2,
  RefreshCw,
  Gauge,
  ArrowUpRight,
} from 'lucide-react';
import type { CognitiveProfile } from '@/types/cognitive';

interface CognitiveTwinProps {
  profile: CognitiveProfile | null;
  loading: boolean;
  error: string | null;
  onRetry: () => void;
  onSelectWeakConcept: (concept: string) => void;
}

const CALIBRATION_STYLES: Record<string, { label: string; cls: string }> = {
  calibrated: {
    label: 'Well Calibrated',
    cls: 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30',
  },
  overconfident: {
    label: 'Overconfident',
    cls: 'bg-red-500/10 text-red-300 border-red-500/30',
  },
  underconfident: {
    label: 'Underconfident',
    cls: 'bg-amber-500/10 text-amber-300 border-amber-500/30',
  },
  insufficient_evidence: {
    label: 'Insufficient Evidence',
    cls: 'bg-gray-800/80 text-gray-300 border-gray-700',
  },
};

export default function CognitiveTwin({
  profile,
  loading,
  error,
  onRetry,
  onSelectWeakConcept,
}: CognitiveTwinProps) {
  return (
    <section className="p-6 rounded-3xl bg-[#090d16]/85 border border-[#1f2937]/60 backdrop-blur-xl space-y-5 relative overflow-hidden">
      <div className="absolute top-0 left-0 w-full h-[2px] bg-gradient-to-r from-purple-500 to-cyan-400" />

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="h-9 w-9 rounded-xl bg-purple-500/15 border border-purple-500/30 flex items-center justify-center text-purple-400">
            <Brain className="h-5 w-5" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white">Student Cognitive Twin</h3>
            <p className="text-xs text-gray-400">
              Evidence-backed mastery, sufficiency & confidence calibration
            </p>
          </div>
        </div>

        {profile && (
          <span
            className={`text-[11px] font-bold px-3 py-1 rounded-full border ${
              profile.evidence_sufficiency.sufficient
                ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30'
                : 'bg-amber-500/10 text-amber-300 border-amber-500/30'
            }`}
          >
            {profile.evidence_sufficiency.sufficient
              ? `Sufficient Evidence (${profile.evidence_sufficiency.attempt_count} attempts)`
              : `Insufficient Evidence (${profile.evidence_sufficiency.attempt_count}/${profile.evidence_sufficiency.minimum_required} min attempts)`}
          </span>
        )}
      </div>

      {loading ? (
        <div className="py-10 flex flex-col items-center justify-center text-gray-400 gap-2">
          <Loader2 className="h-6 w-6 text-purple-400 animate-spin" />
          <span className="text-xs font-medium">Loading cognitive profile from backend...</span>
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
      ) : !profile || profile.total_attempts === 0 ? (
        <div className="p-5 rounded-2xl bg-gray-950/60 border border-gray-800/80 text-center space-y-2">
          <HelpCircle className="h-7 w-7 text-cyan-400 mx-auto" />
          <p className="text-sm font-semibold text-white">No Learning Evidence Recorded Yet</p>
          <p className="text-xs text-gray-400 max-w-md mx-auto">
            Complete an Adaptive Quiz question with a confidence rating so your Cognitive Twin can
            measure real mastery and calibration without guessing.
          </p>
        </div>
      ) : (
        <>
          {/* Core Metrics */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            <div className="p-4 rounded-2xl bg-gray-950/60 border border-gray-800/70">
              <span className="text-[10px] font-bold uppercase tracking-wider text-gray-400 block">
                Overall Mastery
              </span>
              <span className="text-2xl font-black text-white mt-1 block">
                {profile.overall_mastery.toFixed(1)}%
              </span>
            </div>

            <div className="p-4 rounded-2xl bg-gray-950/60 border border-gray-800/70">
              <span className="text-[10px] font-bold uppercase tracking-wider text-gray-400 block">
                Concepts Tracked
              </span>
              <span className="text-2xl font-black text-cyan-400 mt-1 block">
                {profile.concepts.length}
              </span>
            </div>

            <div className="p-4 rounded-2xl bg-gray-950/60 border border-gray-800/70">
              <span className="text-[10px] font-bold uppercase tracking-wider text-gray-400 block">
                Confidence vs Accuracy
              </span>
              <span className="text-sm font-bold text-white mt-1.5 block">
                {(profile.average_confidence * 100).toFixed(0)}% conf /{' '}
                {(profile.overall_accuracy * 100).toFixed(0)}% acc
              </span>
              <span className="text-[11px] text-gray-400">
                Error: {(profile.calibration_error * 100).toFixed(1)}%
              </span>
            </div>

            <div className="p-4 rounded-2xl bg-gray-950/60 border border-gray-800/70 flex flex-col justify-between">
              <span className="text-[10px] font-bold uppercase tracking-wider text-gray-400 flex items-center gap-1">
                <Gauge className="h-3 w-3" /> Calibration
              </span>
              <span
                className={`mt-2 inline-block text-center text-[11px] font-bold px-2.5 py-1 rounded-lg border ${
                  (CALIBRATION_STYLES[profile.calibration_status] ||
                    CALIBRATION_STYLES.insufficient_evidence).cls
                }`}
              >
                {
                  (CALIBRATION_STYLES[profile.calibration_status] ||
                    CALIBRATION_STYLES.insufficient_evidence).label
                }
              </span>
            </div>
          </div>

          {/* Strong & Weak Concepts */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 rounded-2xl bg-gray-950/50 border border-gray-800/70 space-y-2.5">
              <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-emerald-400">
                <CheckCircle2 className="h-4 w-4" />
                <span>Strong Concepts ({profile.strengths.length})</span>
              </div>
              {profile.strengths.length === 0 ? (
                <p className="text-xs text-gray-400">
                  No concepts have reached ≥75% mastery with sufficient evidence yet.
                </p>
              ) : (
                <div className="flex flex-wrap gap-2">
                  {profile.strengths.map((concept) => (
                    <span
                      key={concept}
                      className="text-xs font-semibold px-3 py-1.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300"
                    >
                      {concept}
                    </span>
                  ))}
                </div>
              )}
            </div>

            <div className="p-4 rounded-2xl bg-gray-950/50 border border-gray-800/70 space-y-2.5">
              <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-red-400">
                <AlertTriangle className="h-4 w-4" />
                <span>Weak Concepts ({profile.weaknesses.length})</span>
              </div>
              {profile.weaknesses.length === 0 ? (
                <p className="text-xs text-gray-400">No verified weak concepts detected.</p>
              ) : (
                <div className="flex flex-wrap gap-2">
                  {profile.weaknesses.map((concept) => (
                    <button
                      key={concept}
                      type="button"
                      onClick={() => onSelectWeakConcept(concept)}
                      className="text-xs font-semibold px-3 py-1.5 rounded-xl bg-red-500/10 hover:bg-red-500/20 border border-red-500/30 text-red-300 flex items-center gap-1 transition-colors"
                      title={`Open AI Tutor for ${concept}`}
                    >
                      <span>{concept}</span>
                      <ArrowUpRight className="h-3.5 w-3.5" />
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>

          {profile.insufficient_evidence_concepts.length > 0 && (
            <div className="p-3 rounded-xl bg-amber-500/5 border border-amber-500/20 text-xs text-amber-200/90">
              <strong>Insufficient Evidence (&lt;3 attempts):</strong>{' '}
              {profile.insufficient_evidence_concepts.join(', ')} — keep practicing before treating
              these scores as final.
            </div>
          )}
        </>
      )}
    </section>
  );
}
