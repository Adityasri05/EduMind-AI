'use client';

import React from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
} from 'recharts';
import { Brain, AlertTriangle, Target, RefreshCw } from 'lucide-react';
import { useStore } from '@/store/useStore';
import MisconceptionReport from './MisconceptionReport';
import RetentionForecast from './RetentionForecast';

interface AnalyticsDashboardProps {
  onNavigate?: (tab: string) => void;
}

export default function AnalyticsDashboard({ onNavigate }: AnalyticsDashboardProps) {
  const {
    studentId,
    cognitiveProfile,
    misconceptionReport,
    retentionReport,
    cognitiveLoading,
    cognitiveError,
    refreshCognitiveState,
    setActiveTutorPrompt,
    setActiveQuizConcept,
  } = useStore();

  const masteryVsConfidenceData =
    cognitiveProfile?.concepts.map((c) => ({
      concept: c.concept.length > 14 ? `${c.concept.slice(0, 14)}…` : c.concept,
      mastery: Number(c.mastery_score.toFixed(1)),
      confidence: Number((c.confidence_score * 100).toFixed(1)),
    })) ?? [];

  const handleOpenTutorForConcept = (concept: string, misconception: string) => {
    setActiveTutorPrompt(
      `Help me correct my misconception on "${concept}" (${misconception}). Explain with a fresh analogy and verify my understanding.`
    );
    onNavigate?.('tutor');
  };

  const handleStartRevision = (concept: string) => {
    setActiveQuizConcept(concept);
    onNavigate?.('quiz');
  };

  return (
    <div className="space-y-6">
      {/* Header & Refresh */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-black text-white">Cognitive Insights Center</h2>
          <p className="text-xs text-gray-400">
            100% API-backed mastery, confidence calibration, misconceptions, and retention estimates
          </p>
        </div>
        <button
          type="button"
          onClick={() => refreshCognitiveState(studentId || 1)}
          disabled={cognitiveLoading}
          className="px-4 py-2 rounded-xl bg-purple-600/20 hover:bg-purple-600/30 border border-purple-500/30 text-purple-200 text-xs font-bold flex items-center gap-2 transition-colors"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${cognitiveLoading ? 'animate-spin' : ''}`} />
          <span>Refresh Evidence</span>
        </button>
      </div>

      {/* Top Metrics Row */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="p-6 rounded-3xl bg-[#090d16]/85 border border-[#1f2937]/60 flex items-center justify-between relative overflow-hidden">
          <div className="absolute top-0 left-0 w-full h-[2px] bg-cyan-400" />
          <div className="space-y-1">
            <span className="text-[10px] font-extrabold text-gray-400 tracking-widest uppercase">
              Overall Concept Mastery
            </span>
            <span className="block text-3xl font-black text-white">
              {cognitiveProfile ? `${cognitiveProfile.overall_mastery.toFixed(1)}%` : '—'}
            </span>
            <span className="text-[11px] text-cyan-300 font-semibold">
              {cognitiveProfile
                ? `${cognitiveProfile.total_attempts} recorded attempt(s)`
                : 'Waiting for data'}
            </span>
          </div>
          <div className="h-11 w-11 rounded-xl bg-cyan-500/10 border border-cyan-500/25 flex items-center justify-center text-cyan-400">
            <Target className="h-5 w-5" />
          </div>
        </div>

        <div className="p-6 rounded-3xl bg-[#090d16]/85 border border-[#1f2937]/60 flex items-center justify-between relative overflow-hidden">
          <div className="absolute top-0 left-0 w-full h-[2px] bg-purple-500" />
          <div className="space-y-1">
            <span className="text-[10px] font-extrabold text-gray-400 tracking-widest uppercase">
              Confidence Calibration Error
            </span>
            <span className="block text-3xl font-black text-white">
              {cognitiveProfile
                ? `${(cognitiveProfile.calibration_error * 100).toFixed(1)}%`
                : '—'}
            </span>
            <span className="text-[11px] text-purple-300 font-semibold capitalize">
              {cognitiveProfile
                ? cognitiveProfile.calibration_status.replace(/_/g, ' ')
                : 'Waiting for data'}
            </span>
          </div>
          <div className="h-11 w-11 rounded-xl bg-purple-500/10 border border-purple-500/25 flex items-center justify-center text-purple-400">
            <Brain className="h-5 w-5" />
          </div>
        </div>

        <div className="p-6 rounded-3xl bg-[#090d16]/85 border border-[#1f2937]/60 flex items-center justify-between relative overflow-hidden">
          <div className="absolute top-0 left-0 w-full h-[2px] bg-amber-500" />
          <div className="space-y-1">
            <span className="text-[10px] font-extrabold text-gray-400 tracking-widest uppercase">
              Active Learning Gaps
            </span>
            <span className="block text-3xl font-black text-white">
              {misconceptionReport ? misconceptionReport.misconceptions.length : '—'}
            </span>
            <span className="text-[11px] text-amber-300 font-semibold">
              {retentionReport
                ? `${retentionReport.high_priority_concepts.length} high-priority revision(s)`
                : 'Waiting for data'}
            </span>
          </div>
          <div className="h-11 w-11 rounded-xl bg-amber-500/10 border border-amber-500/25 flex items-center justify-center text-amber-400">
            <AlertTriangle className="h-5 w-5" />
          </div>
        </div>
      </div>

      {/* Mastery vs Confidence Chart (Real Data Only) */}
      <div className="p-6 rounded-3xl bg-[#090d16]/85 border border-[#1f2937]/60 space-y-4">
        <div>
          <h3 className="text-base font-bold text-white">Concept Mastery vs Confidence</h3>
          <p className="text-xs text-gray-400">
            Comparing weighted mastery (%) against average self-reported confidence (%)
          </p>
        </div>

        {masteryVsConfidenceData.length === 0 ? (
          <div className="p-6 rounded-2xl bg-gray-950/60 border border-gray-800/70 text-center text-xs text-gray-400">
            No concept mastery records yet. Answer questions in Adaptive Quizzes to populate this
            chart with real learning evidence.
          </div>
        ) : (
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={masteryVsConfidenceData}>
                <XAxis dataKey="concept" stroke="#6b7280" fontSize={11} />
                <YAxis domain={[0, 100]} stroke="#6b7280" fontSize={11} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#090d16',
                    border: '1px solid #374151',
                    borderRadius: '12px',
                    fontSize: '12px',
                  }}
                />
                <Legend />
                <Bar dataKey="mastery" name="Mastery %" fill="#8b5cf6" radius={[6, 6, 0, 0]} />
                <Bar dataKey="confidence" name="Confidence %" fill="#22d3ee" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* Misconception Detective & Retention Forecast */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <MisconceptionReport
          report={misconceptionReport}
          loading={cognitiveLoading}
          error={cognitiveError}
          onRetry={() => refreshCognitiveState(studentId || 1)}
          onOpenTutorForConcept={handleOpenTutorForConcept}
        />
        <RetentionForecast
          report={retentionReport}
          loading={cognitiveLoading}
          error={cognitiveError}
          onRetry={() => refreshCognitiveState(studentId || 1)}
          onStartRevision={handleStartRevision}
        />
      </div>
    </div>
  );
}
