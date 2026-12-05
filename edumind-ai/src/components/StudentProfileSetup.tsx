'use client';

import React, { useState } from 'react';
import { Brain, ArrowLeft, ArrowRight, CheckCircle2, AlertCircle } from 'lucide-react';
import { useStore, type StudentProfilePayload } from '@/store/useStore';
import ProfileSetupSteps from './ProfileSetupSteps';
import ProfileReview from './ProfileReview';

interface StudentProfileSetupProps {
  onCompleted: () => void;
}

const STEP_LABELS = ['Personal', 'Academic', 'Preferences', 'Goals', 'Review'];

export default function StudentProfileSetup({ onCompleted }: StudentProfileSetupProps) {
  const {
    studentName,
    profilePicture,
    ageRange,
    educationLevel,
    institutionName,
    classLevel,
    academicYear,
    selectedSubjects,
    learningStyle,
    language,
    dailyStudyAvailability,
    sessionDuration,
    learningGoals,
    completeProfileSetup,
  } = useStore();

  const [step, setStep] = useState(1);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [doneBanner, setDoneBanner] = useState(false);

  const [form, setForm] = useState<StudentProfilePayload>({
    full_name: studentName || '',
    profile_picture: profilePicture,
    age_range: ageRange,
    education_level: educationLevel || '',
    institution_name: institutionName,
    class_level: classLevel || '',
    academic_year: academicYear || '',
    primary_subjects: selectedSubjects.length > 0 ? selectedSubjects : ['Mathematics'],
    learning_style: learningStyle || 'visual',
    preferred_language: language || 'english',
    daily_study_availability: dailyStudyAvailability || '1-2 hours/day',
    session_duration: sessionDuration || '30 mins',
    learning_goals: learningGoals.length > 0 ? learningGoals : ['Conceptual understanding'],
  });

  const handlePatch = (patch: Partial<StudentProfilePayload>) => {
    setForm((prev) => ({ ...prev, ...patch }));
    setValidationError(null);
  };

  const validateStep = (s: number): string | null => {
    if (s === 1 && !form.full_name.trim()) {
      return 'Full name is required.';
    }
    if (s === 2) {
      if (!form.education_level.trim()) return 'Please select your education level.';
      if (!form.class_level.trim()) return 'Please enter your course or class.';
      if (!form.academic_year.trim()) return 'Please enter your academic year or semester.';
      if (form.primary_subjects.length === 0) return 'Please select at least one primary subject.';
    }
    if (s === 3) {
      if (!form.learning_style) return 'Please select a learning style.';
      if (!form.preferred_language) return 'Please select a preferred language.';
      if (!form.daily_study_availability) return 'Please select daily study availability.';
      if (!form.session_duration) return 'Please select preferred session duration.';
    }
    if (s === 4 && form.learning_goals.length === 0) {
      return 'Please select at least one learning goal.';
    }
    return null;
  };

  const handleNext = () => {
    const err = validateStep(step);
    if (err) {
      setValidationError(err);
      return;
    }
    setValidationError(null);
    setStep((prev) => Math.min(5, prev + 1));
  };

  const handleComplete = async () => {
    for (let s = 1; s <= 4; s += 1) {
      const err = validateStep(s);
      if (err) {
        setStep(s);
        setValidationError(err);
        return;
      }
    }

    setSaving(true);
    setSubmitError(null);
    try {
      await completeProfileSetup(form);
      setDoneBanner(true);
      setTimeout(() => {
        onCompleted();
      }, 600);
    } catch (err: any) {
      setSubmitError(err?.message || 'Failed to save your profile. Please try again.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-center p-4 bg-[#030712] text-[#f8fafc] relative">
      <div className="absolute top-1/4 left-1/4 w-[400px] h-[400px] rounded-full bg-purple-600/5 blur-[120px] pointer-events-none" />
      <div className="absolute bottom-1/4 right-1/4 w-[400px] h-[400px] rounded-full bg-cyan-500/5 blur-[120px] pointer-events-none" />

      <div className="w-full max-w-2xl bg-[#090d16]/90 border border-[#1f2937]/60 rounded-[2rem] p-6 sm:p-8 shadow-2xl backdrop-blur-2xl relative z-10 overflow-hidden space-y-6">
        <div className="absolute top-0 left-0 w-full h-[3px] bg-gradient-to-r from-purple-500 to-cyan-400" />

        {/* Progress Header */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Brain className="h-5 w-5 text-purple-400" />
              <span className="text-xs font-extrabold uppercase tracking-widest text-purple-300">
                Student Profile Setup · Step {step} of 5
              </span>
            </div>
            <span className="text-xs font-semibold text-gray-400">{STEP_LABELS[step - 1]}</span>
          </div>

          <div className="grid grid-cols-5 gap-2">
            {STEP_LABELS.map((label, idx) => {
              const num = idx + 1;
              const active = num <= step;
              return (
                <div key={label} className="space-y-1">
                  <div
                    className={`h-1.5 rounded-full transition-all ${
                      active ? 'bg-gradient-to-r from-purple-500 to-cyan-400' : 'bg-gray-800'
                    }`}
                  />
                  <span className="text-[10px] text-gray-400 hidden sm:block text-center">
                    {label}
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        {doneBanner && (
          <div className="p-3.5 rounded-xl bg-emerald-500/15 border border-emerald-500/30 text-xs text-emerald-200 flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
            <span>Profile saved! Launching your EduMind AI Dashboard...</span>
          </div>
        )}

        {validationError && (
          <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-xs text-amber-200 flex items-center gap-2">
            <AlertCircle className="h-4 w-4 text-amber-400 shrink-0" />
            <span>{validationError}</span>
          </div>
        )}

        {step <= 4 ? (
          <ProfileSetupSteps step={step} form={form} onChange={handlePatch} />
        ) : (
          <ProfileReview
            form={form}
            onEditStep={(s) => setStep(s)}
            onComplete={handleComplete}
            loading={saving}
            error={submitError}
          />
        )}

        {step <= 4 && (
          <div className="flex items-center justify-between gap-4 pt-4 border-t border-gray-800/60">
            <button
              type="button"
              onClick={() => {
                setValidationError(null);
                setStep((prev) => Math.max(1, prev - 1));
              }}
              disabled={step === 1}
              className="px-5 py-3 rounded-xl border border-gray-800 bg-gray-900/60 text-xs font-bold text-gray-300 hover:text-white disabled:opacity-40 flex items-center gap-1.5"
            >
              <ArrowLeft className="h-4 w-4" />
              Back
            </button>

            <button
              type="button"
              onClick={handleNext}
              className="px-6 py-3 rounded-xl bg-gradient-to-r from-purple-600 to-cyan-500 hover:from-purple-700 hover:to-cyan-600 text-white text-xs font-bold flex items-center gap-1.5 shadow-lg shadow-purple-500/20"
            >
              <span>{step === 4 ? 'Review Profile' : 'Continue'}</span>
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
