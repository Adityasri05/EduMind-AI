'use client';

import React from 'react';
import { Check } from 'lucide-react';
import type { StudentProfilePayload } from '@/store/useStore';

interface ProfileSetupStepsProps {
  step: number; // 1..4
  form: StudentProfilePayload;
  onChange: (patch: Partial<StudentProfilePayload>) => void;
}

const EDUCATION_LEVELS = [
  'Middle School',
  'High School',
  'Undergraduate / College',
  'Postgraduate',
  'Self-Paced / Test Prep',
];

const SUBJECT_OPTIONS = [
  'Mathematics',
  'Physics',
  'Computer Science',
  'Chemistry',
  'Biology',
  'Economics',
  'English & Literature',
];

const LEARNING_STYLES = [
  { id: 'visual', label: 'Visual', desc: 'Concept maps, diagrams, and charts' },
  { id: 'auditory', label: 'Auditory', desc: 'Guided verbal explanations & voice review' },
  { id: 'reading_writing', label: 'Reading & Writing', desc: 'Structured notes, proofs & formulas' },
  { id: 'kinesthetic', label: 'Practice-First', desc: 'Interactive quizzes & problem solving' },
];

const LANGUAGES = [
  { id: 'english', label: 'English' },
  { id: 'hindi', label: 'Hindi (हिंदी)' },
  { id: 'spanish', label: 'Spanish (Español)' },
  { id: 'marathi', label: 'Marathi (मराठी)' },
  { id: 'bengali', label: 'Bengali (বাংলা)' },
];

const DAILY_AVAILABILITY_OPTIONS = ['< 1 hour/day', '1-2 hours/day', '2-4 hours/day', '4+ hours/day'];
const SESSION_DURATION_OPTIONS = ['15 mins', '30 mins', '45 mins', '60+ mins'];

const LEARNING_GOALS = [
  'Academic improvement',
  'Exam preparation',
  'Conceptual understanding',
  'Competitive examination preparation',
  'Skill development',
  'Other goals',
];

export default function ProfileSetupSteps({ step, form, onChange }: ProfileSetupStepsProps) {
  const toggleMulti = (field: 'primary_subjects' | 'learning_goals', value: string) => {
    const current = form[field];
    const next = current.includes(value)
      ? current.filter((item) => item !== value)
      : [...current, value];
    onChange({ [field]: next });
  };

  if (step === 1) {
    return (
      <div className="space-y-4">
        <div>
          <h2 className="text-xl font-black text-white">A. Personal Information</h2>
          <p className="text-xs text-gray-400 mt-1">
            Tell us who you are. Optional fields can be skipped anytime.
          </p>
        </div>

        <div className="space-y-1.5">
          <label className="text-xs font-semibold text-gray-300 block">
            Full Name <span className="text-red-400">*</span>
          </label>
          <input
            type="text"
            placeholder="e.g. Aditya Srivastav"
            value={form.full_name}
            onChange={(e) => onChange({ full_name: e.target.value })}
            className="w-full bg-gray-950/70 border border-gray-800 focus:border-purple-500 rounded-xl py-3 px-4 text-sm text-white outline-none"
          />
        </div>

        <div className="space-y-1.5">
          <label className="text-xs font-semibold text-gray-300 block">
            Profile Picture URL <span className="text-gray-500">(optional)</span>
          </label>
          <input
            type="url"
            placeholder="https://example.com/avatar.png"
            value={form.profile_picture || ''}
            onChange={(e) => onChange({ profile_picture: e.target.value || null })}
            className="w-full bg-gray-950/70 border border-gray-800 focus:border-purple-500 rounded-xl py-3 px-4 text-sm text-white outline-none"
          />
        </div>

        <div className="space-y-1.5">
          <label className="text-xs font-semibold text-gray-300 block">
            Age or Age Range <span className="text-gray-500">(optional)</span>
          </label>
          <select
            value={form.age_range || ''}
            onChange={(e) => onChange({ age_range: e.target.value || null })}
            className="w-full bg-gray-950/70 border border-gray-800 focus:border-purple-500 rounded-xl py-3 px-4 text-sm text-white outline-none"
          >
            <option value="">Prefer not to say</option>
            <option value="13-15">13–15</option>
            <option value="16-18">16–18</option>
            <option value="19-22">19–22</option>
            <option value="23+">23+</option>
          </select>
        </div>
      </div>
    );
  }

  if (step === 2) {
    return (
      <div className="space-y-4">
        <div>
          <h2 className="text-xl font-black text-white">B. Academic Information</h2>
          <p className="text-xs text-gray-400 mt-1">
            Helps EduMind tailor prerequisite depth and difficulty calibration.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-gray-300 block">
              Education Level <span className="text-red-400">*</span>
            </label>
            <select
              value={form.education_level}
              onChange={(e) => onChange({ education_level: e.target.value })}
              className="w-full bg-gray-950/70 border border-gray-800 focus:border-purple-500 rounded-xl py-3 px-3 text-sm text-white outline-none"
            >
              <option value="">Select level</option>
              {EDUCATION_LEVELS.map((lvl) => (
                <option key={lvl} value={lvl}>
                  {lvl}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-gray-300 block">
              School / College Name <span className="text-gray-500">(optional)</span>
            </label>
            <input
              type="text"
              placeholder="e.g. Delhi Public School"
              value={form.institution_name || ''}
              onChange={(e) => onChange({ institution_name: e.target.value || null })}
              className="w-full bg-gray-950/70 border border-gray-800 focus:border-purple-500 rounded-xl py-3 px-3 text-sm text-white outline-none"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-gray-300 block">
              Course / Class <span className="text-red-400">*</span>
            </label>
            <input
              type="text"
              placeholder="e.g. Grade 12 / B.Tech CSE"
              value={form.class_level}
              onChange={(e) => onChange({ class_level: e.target.value })}
              className="w-full bg-gray-950/70 border border-gray-800 focus:border-purple-500 rounded-xl py-3 px-3 text-sm text-white outline-none"
            />
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-gray-300 block">
              Academic Year / Semester <span className="text-red-400">*</span>
            </label>
            <input
              type="text"
              placeholder="e.g. 2026 / Semester 4"
              value={form.academic_year}
              onChange={(e) => onChange({ academic_year: e.target.value })}
              className="w-full bg-gray-950/70 border border-gray-800 focus:border-purple-500 rounded-xl py-3 px-3 text-sm text-white outline-none"
            />
          </div>
        </div>

        <div className="space-y-2">
          <label className="text-xs font-semibold text-gray-300 block">
            Primary Subjects (select one or more) <span className="text-red-400">*</span>
          </label>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {SUBJECT_OPTIONS.map((subj) => {
              const active = form.primary_subjects.includes(subj);
              return (
                <button
                  key={subj}
                  type="button"
                  onClick={() => toggleMulti('primary_subjects', subj)}
                  className={`p-3 rounded-xl border text-left text-xs font-semibold flex items-center justify-between transition-all ${
                    active
                      ? 'border-purple-500 bg-purple-500/15 text-white'
                      : 'border-gray-800 bg-gray-950/40 text-gray-400 hover:border-gray-700'
                  }`}
                >
                  <span>{subj}</span>
                  {active && <Check className="h-3.5 w-3.5 text-cyan-400" />}
                </button>
              );
            })}
          </div>
        </div>
      </div>
    );
  }

  if (step === 3) {
    return (
      <div className="space-y-4">
        <div>
          <h2 className="text-xl font-black text-white">C. Learning Preferences</h2>
          <p className="text-xs text-gray-400 mt-1">
            Customize how your AI Tutor explains concepts and schedules sessions.
          </p>
        </div>

        <div className="space-y-2">
          <label className="text-xs font-semibold text-gray-300 block">
            Preferred Learning Style <span className="text-red-400">*</span>
          </label>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            {LEARNING_STYLES.map((style) => {
              const active = form.learning_style === style.id;
              return (
                <button
                  key={style.id}
                  type="button"
                  onClick={() => onChange({ learning_style: style.id })}
                  className={`p-3 rounded-xl border text-left transition-all ${
                    active
                      ? 'border-purple-500 bg-purple-500/15 text-white'
                      : 'border-gray-800 bg-gray-950/40 text-gray-400 hover:border-gray-700'
                  }`}
                >
                  <div className="text-xs font-bold text-white">{style.label}</div>
                  <div className="text-[11px] text-gray-400 mt-0.5">{style.desc}</div>
                </button>
              );
            })}
          </div>
        </div>

        <div className="space-y-1.5">
          <label className="text-xs font-semibold text-gray-300 block">
            Preferred Explanation Language <span className="text-red-400">*</span>
          </label>
          <select
            value={form.preferred_language}
            onChange={(e) => onChange({ preferred_language: e.target.value })}
            className="w-full bg-gray-950/70 border border-gray-800 focus:border-purple-500 rounded-xl py-3 px-3 text-sm text-white outline-none"
          >
            {LANGUAGES.map((lang) => (
              <option key={lang.id} value={lang.id}>
                {lang.label}
              </option>
            ))}
          </select>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-gray-300 block">
              Daily Study Availability <span className="text-red-400">*</span>
            </label>
            <select
              value={form.daily_study_availability}
              onChange={(e) => onChange({ daily_study_availability: e.target.value })}
              className="w-full bg-gray-950/70 border border-gray-800 focus:border-purple-500 rounded-xl py-3 px-3 text-sm text-white outline-none"
            >
              <option value="">Select availability</option>
              {DAILY_AVAILABILITY_OPTIONS.map((opt) => (
                <option key={opt} value={opt}>
                  {opt}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-gray-300 block">
              Preferred Session Duration <span className="text-red-400">*</span>
            </label>
            <select
              value={form.session_duration}
              onChange={(e) => onChange({ session_duration: e.target.value })}
              className="w-full bg-gray-950/70 border border-gray-800 focus:border-purple-500 rounded-xl py-3 px-3 text-sm text-white outline-none"
            >
              <option value="">Select duration</option>
              {SESSION_DURATION_OPTIONS.map((opt) => (
                <option key={opt} value={opt}>
                  {opt}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-xl font-black text-white">D. Learning Goals</h2>
        <p className="text-xs text-gray-400 mt-1">
          Select one or more goals to guide your Next Best Action Engine.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
        {LEARNING_GOALS.map((goal) => {
          const active = form.learning_goals.includes(goal);
          return (
            <button
              key={goal}
              type="button"
              onClick={() => toggleMulti('learning_goals', goal)}
              className={`p-3.5 rounded-xl border text-left text-xs font-semibold flex items-center justify-between transition-all ${
                active
                  ? 'border-cyan-400 bg-cyan-500/15 text-white'
                  : 'border-gray-800 bg-gray-950/40 text-gray-400 hover:border-gray-700'
              }`}
            >
              <span>{goal}</span>
              {active && <Check className="h-4 w-4 text-cyan-400 shrink-0" />}
            </button>
          );
        })}
      </div>
    </div>
  );
}
