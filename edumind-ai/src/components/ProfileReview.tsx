'use client';

import React from 'react';
import { Edit2, CheckCircle2, Loader2 } from 'lucide-react';
import type { StudentProfilePayload } from '@/store/useStore';

interface ProfileReviewProps {
  form: StudentProfilePayload;
  onEditStep: (step: number) => void;
  onComplete: () => void;
  loading: boolean;
  error: string | null;
}

export default function ProfileReview({
  form,
  onEditStep,
  onComplete,
  loading,
  error,
}: ProfileReviewProps) {
  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-xl font-black text-white">Review &amp; Complete Profile</h2>
        <p className="text-xs text-gray-400 mt-1">
          Confirm your details below. You can edit any section before launching your dashboard.
        </p>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-xs text-red-200">
          {error}
        </div>
      )}

      <div className="space-y-3">
        {/* Personal */}
        <div className="p-4 rounded-2xl bg-gray-950/60 border border-gray-800/80 flex items-start justify-between gap-3">
          <div className="space-y-1 text-xs">
            <span className="text-[10px] font-bold uppercase tracking-wider text-purple-400 block">
              Personal Information
            </span>
            <p className="text-white font-semibold">{form.full_name}</p>
            <p className="text-gray-400">
              Age Range: {form.age_range || 'Not specified'} · Avatar:{' '}
              {form.profile_picture ? 'Provided' : 'Default'}
            </p>
          </div>
          <button
            type="button"
            onClick={() => onEditStep(1)}
            className="text-xs font-bold text-cyan-400 hover:underline flex items-center gap-1 shrink-0"
          >
            <Edit2 className="h-3.5 w-3.5" /> Edit
          </button>
        </div>

        {/* Academic */}
        <div className="p-4 rounded-2xl bg-gray-950/60 border border-gray-800/80 flex items-start justify-between gap-3">
          <div className="space-y-1 text-xs">
            <span className="text-[10px] font-bold uppercase tracking-wider text-purple-400 block">
              Academic Information
            </span>
            <p className="text-white font-semibold">
              {form.education_level} · {form.class_level} ({form.academic_year})
            </p>
            <p className="text-gray-400">
              Institution: {form.institution_name || 'Not specified'}
            </p>
            <p className="text-cyan-300">Subjects: {form.primary_subjects.join(', ')}</p>
          </div>
          <button
            type="button"
            onClick={() => onEditStep(2)}
            className="text-xs font-bold text-cyan-400 hover:underline flex items-center gap-1 shrink-0"
          >
            <Edit2 className="h-3.5 w-3.5" /> Edit
          </button>
        </div>

        {/* Preferences */}
        <div className="p-4 rounded-2xl bg-gray-950/60 border border-gray-800/80 flex items-start justify-between gap-3">
          <div className="space-y-1 text-xs">
            <span className="text-[10px] font-bold uppercase tracking-wider text-purple-400 block">
              Learning Preferences
            </span>
            <p className="text-white font-semibold capitalize">
              Style: {form.learning_style.replace('_', ' ')} · Language: {form.preferred_language}
            </p>
            <p className="text-gray-400">
              Availability: {form.daily_study_availability} · Session: {form.session_duration}
            </p>
          </div>
          <button
            type="button"
            onClick={() => onEditStep(3)}
            className="text-xs font-bold text-cyan-400 hover:underline flex items-center gap-1 shrink-0"
          >
            <Edit2 className="h-3.5 w-3.5" /> Edit
          </button>
        </div>

        {/* Goals */}
        <div className="p-4 rounded-2xl bg-gray-950/60 border border-gray-800/80 flex items-start justify-between gap-3">
          <div className="space-y-1 text-xs">
            <span className="text-[10px] font-bold uppercase tracking-wider text-purple-400 block">
              Learning Goals
            </span>
            <p className="text-emerald-300 font-semibold">{form.learning_goals.join(', ')}</p>
          </div>
          <button
            type="button"
            onClick={() => onEditStep(4)}
            className="text-xs font-bold text-cyan-400 hover:underline flex items-center gap-1 shrink-0"
          >
            <Edit2 className="h-3.5 w-3.5" /> Edit
          </button>
        </div>
      </div>

      <button
        type="button"
        onClick={onComplete}
        disabled={loading}
        className="w-full py-4 rounded-2xl bg-gradient-to-r from-purple-600 to-cyan-500 hover:from-purple-700 hover:to-cyan-600 text-white font-bold text-sm flex items-center justify-center gap-2 shadow-xl shadow-purple-500/20 transition-all disabled:opacity-50"
      >
        {loading ? (
          <>
            <Loader2 className="h-4 w-4 animate-spin" />
            <span>Saving Profile...</span>
          </>
        ) : (
          <>
            <CheckCircle2 className="h-4 w-4" />
            <span>Complete Setup</span>
          </>
        )}
      </button>
    </div>
  );
}
