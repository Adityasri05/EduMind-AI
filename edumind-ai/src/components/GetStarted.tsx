'use client';

import React from 'react';
import { Brain, Sparkles, ArrowRight, LogOut } from 'lucide-react';
import { useStore } from '@/store/useStore';

interface GetStartedProps {
  onGetStarted: () => void;
  onLogout: () => void;
}

export default function GetStarted({ onGetStarted, onLogout }: GetStartedProps) {
  const studentName = useStore((s) => s.studentName);

  return (
    <div className="min-h-screen flex flex-col items-center justify-center p-4 bg-[#030712] text-[#f8fafc] relative">
      <div className="absolute top-1/4 left-1/4 w-[420px] h-[420px] rounded-full bg-purple-600/10 blur-[140px] pointer-events-none" />
      <div className="absolute bottom-1/4 right-1/4 w-[420px] h-[420px] rounded-full bg-cyan-500/10 blur-[140px] pointer-events-none" />

      <div className="w-full max-w-xl bg-[#090d16]/90 border border-[#1f2937]/60 rounded-[2rem] p-8 sm:p-10 shadow-2xl backdrop-blur-2xl relative z-10 text-center space-y-6 overflow-hidden">
        <div className="absolute top-0 left-0 w-full h-[3px] bg-gradient-to-r from-purple-500 to-cyan-400" />

        <div className="flex justify-end">
          <button
            type="button"
            onClick={onLogout}
            className="text-xs font-semibold text-gray-400 hover:text-red-300 flex items-center gap-1.5 transition-colors"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out
          </button>
        </div>

        <div className="mx-auto h-16 w-16 rounded-2xl bg-gradient-to-tr from-purple-600 to-cyan-400 flex items-center justify-center shadow-xl shadow-purple-500/20">
          <Brain className="h-8 w-8 text-white" />
        </div>

        <div className="space-y-3">
          <div className="inline-flex items-center gap-1.5 px-3.5 py-1 rounded-full border border-purple-500/30 bg-purple-500/10 text-purple-300 text-xs font-bold uppercase tracking-wider">
            <Sparkles className="h-3.5 w-3.5 text-cyan-400" />
            <span>EduMind AI · Personalized Setup</span>
          </div>

          <h1 className="text-3xl sm:text-4xl font-black text-white">
            Welcome to EduMind AI{studentName ? `, ${studentName}` : ''}
          </h1>

          <p className="text-sm sm:text-base text-gray-300 font-medium">
            Your learning journey starts here.
          </p>

          <p className="text-xs sm:text-sm text-gray-400 max-w-md mx-auto leading-relaxed">
            Let&apos;s understand your academic background, learning goals, and preferences so
            EduMind AI can create a personalized cognitive learning experience tailored to how you
            learn best.
          </p>
        </div>

        <button
          type="button"
          onClick={onGetStarted}
          className="w-full sm:w-auto px-8 py-4 rounded-2xl bg-gradient-to-r from-purple-600 to-cyan-500 hover:from-purple-700 hover:to-cyan-600 text-white font-bold text-sm inline-flex items-center justify-center gap-2 shadow-xl shadow-purple-500/20 hover:scale-[1.02] active:scale-95 transition-all"
        >
          <span>Get Started</span>
          <ArrowRight className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}
