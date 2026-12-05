'use client';

import React, { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useStore } from '@/store/useStore';
import { api } from '@/utils/api';
import {
  Award,
  CheckCircle,
  XCircle,
  ArrowRight,
  Lightbulb,
  Loader2,
  RefreshCw,
  AlertCircle,
  Sparkles,
  Clock,
  Brain,
  Target,
  BarChart3,
} from 'lucide-react';
import confetti from 'canvas-confetti';

interface QuizQuestion {
  id: number;
  question: string;
  options: string[];
  correctAnswer: number;
  explanation: string;
  hint: string;
  subject: string;
  chapter: string;
  difficulty: 'easy' | 'medium' | 'hard';
}

interface SessionAttemptRecord {
  concept: string;
  isCorrect: boolean;
  confidenceLevel: 1 | 2 | 3 | 4;
  responseTimeSeconds: number;
  difficulty: string;
  masteryAfter: number;
}

const CONFIDENCE_OPTIONS: { level: 1 | 2 | 3 | 4; label: string; value: number }[] = [
  { level: 1, label: '1 · Guessing', value: 0.25 },
  { level: 2, label: '2 · Unsure', value: 0.5 },
  { level: 3, label: '3 · Fairly Sure', value: 0.75 },
  { level: 4, label: '4 · Very Sure', value: 1.0 },
];

const SESSION_LENGTH = 5;

export default function AdaptiveQuiz() {
  const {
    addXp,
    incrementStreak,
    studentId,
    revisionQueue,
    reviewSpacedCard,
    refreshCognitiveState,
    activeQuizConcept,
    setActiveQuizConcept,
  } = useStore();
  const activeStudentId = studentId || 1;

  const [activeTab, setActiveTab] = useState<'quiz' | 'flashcards'>('quiz');

  // Quiz States
  const [currentQuestion, setCurrentQuestion] = useState<QuizQuestion | null>(null);
  const [quizLoading, setQuizLoading] = useState(true);
  const [quizError, setQuizError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const [selectedOption, setSelectedOption] = useState<number | null>(null);
  const [confidenceLevel, setConfidenceLevel] = useState<1 | 2 | 3 | 4 | null>(null);
  const [isAnswered, setIsAnswered] = useState(false);
  const [showHint, setShowHint] = useState(false);

  const [diagnostics, setDiagnostics] = useState<any>(null);
  const [learningInsight, setLearningInsight] = useState<string | null>(null);
  const [misconceptionReport, setMisconceptionReport] = useState<any>(null);
  const [nextActionReport, setNextActionReport] = useState<any>(null);

  // Session Tracking
  const [sessionAttempts, setSessionAttempts] = useState<SessionAttemptRecord[]>([]);
  const [baselineMastery, setBaselineMastery] = useState<Record<string, number>>({});
  const [latestMastery, setLatestMastery] = useState<Record<string, number>>({});
  const [showSummary, setShowSummary] = useState(false);
  const [targetChapter, setTargetChapter] = useState<string>('Taylor Series');
  const [targetDifficulty, setTargetDifficulty] = useState<'easy' | 'medium' | 'hard'>('medium');
  const [adaptationNote, setAdaptationNote] = useState<string>('Baseline adaptive calibration');

  const questionStartRef = useRef<number>(0);

  // Flashcard States
  const [currentCardIndex, setCurrentCardIndex] = useState(0);
  const [isFlipped, setIsFlipped] = useState(false);

  const loadBaselineMastery = async () => {
    try {
      const list = await api.getStudentMastery(activeStudentId);
      if (Array.isArray(list)) {
        const map: Record<string, number> = {};
        for (const item of list) {
          map[item.concept] = item.mastery_score;
        }
        setBaselineMastery(map);
        setLatestMastery(map);
      }
    } catch {
      // Baseline may not exist yet for brand-new students; ignore silently
    }
  };

  const fetchQuestion = async (chapterOverride?: string, difficultyOverride?: 'easy' | 'medium' | 'hard') => {
    setQuizLoading(true);
    setQuizError(null);
    setSubmitError(null);
    const ch = chapterOverride || targetChapter;
    const diff = difficultyOverride || targetDifficulty;

    try {
      const q = await api.getQuizQuestion(ch, diff, activeStudentId);
      let parsedOptions = q.options;
      if (typeof q.options === 'string') {
        try {
          parsedOptions = JSON.parse(q.options);
        } catch {
          parsedOptions = q.options.split(',');
        }
      }

      const normalizedDiff = (['easy', 'medium', 'hard'].includes(q.difficulty_level)
        ? q.difficulty_level
        : diff) as 'easy' | 'medium' | 'hard';

      setCurrentQuestion({
        id: Number(q.id),
        question: q.question_text,
        options: parsedOptions,
        correctAnswer: q.correct_option,
        explanation: q.explanation_text,
        hint:
          q.importance_tag === 'critical'
            ? `Focus on the core principles of ${q.chapter}.`
            : 'Double-check formula relationships and boundary cases.',
        subject: q.subject,
        chapter: q.chapter,
        difficulty: normalizedDiff,
      });
      setTargetChapter(q.chapter);
      setTargetDifficulty(normalizedDiff);
      setDiagnostics(null);
      setLearningInsight(null);
      questionStartRef.current = Date.now();
    } catch (err: any) {
      setQuizError(
        err?.message
          ? `Could not load adaptive question from backend (${err.message}). Please verify the backend server is running.`
          : 'Could not load adaptive question. Please check your connection and try again.'
      );
      setCurrentQuestion(null);
    } finally {
      setQuizLoading(false);
    }
  };

  useEffect(() => {
    loadBaselineMastery();
    const initialConcept = activeQuizConcept || 'Taylor Series';
    if (activeQuizConcept) {
      setTargetChapter(activeQuizConcept);
      setActiveQuizConcept(null);
    }
    fetchQuestion(initialConcept, 'medium');
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeStudentId]);

  const handleOptionSelect = (optionIndex: number) => {
    if (isAnswered) return;
    setSelectedOption(optionIndex);
  };

  const computeNextAdaptation = (
    isCorrect: boolean,
    confValue: number,
    concept: string,
    currentDiff: 'easy' | 'medium' | 'hard',
    masteryScore: number,
    attemptCount: number,
    misconceptionsData: any,
    nextActionData: any
  ): { chapter: string; difficulty: 'easy' | 'medium' | 'hard'; note: string } => {
    const levels: ('easy' | 'medium' | 'hard')[] = ['easy', 'medium', 'hard'];
    const diffIdx = levels.indexOf(currentDiff);

    const hasRepeatedError = misconceptionsData?.misconceptions?.some(
      (m: any) => m.concept === concept && m.evidence_sufficient
    );

    if (hasRepeatedError) {
      const prereq = nextActionData?.recommendations?.find(
        (r: any) => r.action_type === 'prerequisite_learning'
      )?.concept;
      return {
        chapter: prereq || concept,
        difficulty: levels[Math.max(0, diffIdx - 1)],
        note: `Reduced difficulty & targeting prerequisite (${prereq || concept}) after repeated errors`,
      };
    }

    if (isCorrect && confValue < 0.45) {
      return {
        chapter: concept,
        difficulty: currentDiff,
        note: `Reinforcing ${concept} at ${currentDiff} difficulty due to low confidence`,
      };
    }

    if (masteryScore >= 75 && attemptCount >= 3) {
      return {
        chapter: concept,
        difficulty: 'hard',
        note: `Strong mastery (${masteryScore.toFixed(0)}%) — advancing to harder concept`,
      };
    }

    if (isCorrect && confValue >= 0.75) {
      const nextDiff = levels[Math.min(2, diffIdx + 1)];
      return {
        chapter: concept,
        difficulty: nextDiff,
        note: `Correct with high confidence — stepping difficulty to ${nextDiff}`,
      };
    }

    return {
      chapter: concept,
      difficulty: currentDiff,
      note: `Continuing adaptive calibration on ${concept}`,
    };
  };

  const handleQuizSubmit = async () => {
    if (selectedOption === null || confidenceLevel === null || isAnswered || !currentQuestion) return;

    const confObj = CONFIDENCE_OPTIONS.find((c) => c.level === confidenceLevel)!;
    const responseTimeSeconds = Number(((Date.now() - questionStartRef.current) / 1000).toFixed(2));
    const isCorrect = selectedOption === currentQuestion.correctAnswer;

    setIsSubmitting(true);
    setSubmitError(null);

    try {
      // 1. Save individual attempt to Cognitive Learning Engine
      const attemptRes = await api.recordCognitiveAttempt({
        student_id: activeStudentId,
        question_id: currentQuestion.id,
        selected_option: selectedOption,
        subject: currentQuestion.subject,
        concept: currentQuestion.chapter,
        is_correct: isCorrect,
        confidence: confObj.value,
        response_time_seconds: responseTimeSeconds,
        difficulty: currentQuestion.difficulty,
        question_text: currentQuestion.question,
        expected_answer: currentQuestion.options[currentQuestion.correctAnswer],
        student_answer: currentQuestion.options[selectedOption],
      });

      const updatedMastery = attemptRes?.concept_mastery?.mastery_score ?? 0;
      const attemptCount = attemptRes?.concept_mastery?.attempt_count ?? 1;

      setBaselineMastery((prev) =>
        prev[currentQuestion.chapter] !== undefined
          ? prev
          : { ...prev, [currentQuestion.chapter]: 0 }
      );
      setLatestMastery((prev) => ({ ...prev, [currentQuestion.chapter]: updatedMastery }));

      // 2. Preserve legacy quiz submission compatibility
      const legacyRes = await api.submitQuizScore(
        activeStudentId,
        currentQuestion.subject,
        currentQuestion.chapter,
        isCorrect ? 100 : 0
      );
      setDiagnostics(legacyRes.diagnostic_assessment);

      // 3. Fetch latest misconception info & Next Best Action recommendation
      const [miscData, actionData] = await Promise.all([
        api.getStudentMisconceptions(activeStudentId),
        api.getNextBestAction(activeStudentId),
      ]);
      setMisconceptionReport(miscData);
      setNextActionReport(actionData);
      refreshCognitiveState(activeStudentId);

      // 4. Build concise learning insight from actual evidence
      let insight = '';
      if (isCorrect && confObj.value >= 0.75) {
        insight = `Strong calibrated recall in ${responseTimeSeconds}s. Mastery on ${currentQuestion.chapter} updated to ${updatedMastery.toFixed(1)}% (${attemptCount} attempt${attemptCount === 1 ? '' : 's'}).`;
      } else if (isCorrect && confObj.value < 0.45) {
        insight = `You answered correctly in ${responseTimeSeconds}s, but with low confidence. We'll reinforce ${currentQuestion.chapter} to build certainty.`;
      } else if (!isCorrect && confObj.value >= 0.75) {
        insight = `High-confidence error detected on ${currentQuestion.chapter}. Review the explanation carefully—Next Best Action: ${actionData?.primary_action?.action_type?.replace('_', ' ') || 'clarification'}.`;
      } else {
        insight = `Attempt recorded (${responseTimeSeconds}s). ${currentQuestion.chapter} mastery is now ${updatedMastery.toFixed(1)}%.`;
      }
      setLearningInsight(insight);

      // 5. Compute adaptive rule for the next question
      const nextPlan = computeNextAdaptation(
        isCorrect,
        confObj.value,
        currentQuestion.chapter,
        currentQuestion.difficulty,
        updatedMastery,
        attemptCount,
        miscData,
        actionData
      );
      setTargetChapter(nextPlan.chapter);
      setTargetDifficulty(nextPlan.difficulty);
      setAdaptationNote(nextPlan.note);

      setSessionAttempts((prev) => [
        ...prev,
        {
          concept: currentQuestion.chapter,
          isCorrect,
          confidenceLevel,
          responseTimeSeconds,
          difficulty: currentQuestion.difficulty,
          masteryAfter: updatedMastery,
        },
      ]);

      setIsAnswered(true);
      if (isCorrect) {
        confetti({
          particleCount: 80,
          spread: 60,
          origin: { y: 0.6 },
          colors: ['#8b5cf6', '#06b6d4', '#10b981'],
        });
        addXp(25);
        incrementStreak();
      } else {
        addXp(5);
      }
    } catch (err: any) {
      setSubmitError(
        err?.message
          ? `Failed to save your answer (${err.message}). Please check your connection and try submitting again.`
          : 'Network error while saving your answer. Please retry.'
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleNextQuestion = () => {
    if (sessionAttempts.length >= SESSION_LENGTH) {
      setShowSummary(true);
      return;
    }
    setSelectedOption(null);
    setConfidenceLevel(null);
    setIsAnswered(false);
    setShowHint(false);
    fetchQuestion(targetChapter, targetDifficulty);
  };

  const handleRestartSession = () => {
    setSessionAttempts([]);
    setShowSummary(false);
    setSelectedOption(null);
    setConfidenceLevel(null);
    setIsAnswered(false);
    setShowHint(false);
    loadBaselineMastery();
    fetchQuestion(targetChapter, targetDifficulty);
  };

  // Flashcards reviews
  const activeFlashcards = revisionQueue;

  const handleFlashcardRating = (cardId: string, knowIt: boolean) => {
    setIsFlipped(false);
    reviewSpacedCard(cardId, knowIt);
    addXp(15);

    if (knowIt) {
      confetti({
        particleCount: 40,
        spread: 30,
        colors: ['#10b981', '#06b6d4'],
      });
    }

    setTimeout(() => {
      if (currentCardIndex < activeFlashcards.length - 1) {
        setCurrentCardIndex(currentCardIndex + 1);
      } else {
        setCurrentCardIndex(0);
      }
    }, 150);
  };

  const totalCorrect = sessionAttempts.filter((a) => a.isCorrect).length;
  const actualScorePct =
    sessionAttempts.length > 0 ? Math.round((totalCorrect / sessionAttempts.length) * 100) : 0;

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      {/* Selector Tabs */}
      <div className="flex bg-[#090d16]/90 p-1.5 rounded-2xl border border-gray-800/80">
        <button
          onClick={() => setActiveTab('quiz')}
          className={`flex-1 py-3 text-xs font-extrabold rounded-xl transition-all ${
            activeTab === 'quiz'
              ? 'bg-purple-600 text-white shadow-lg'
              : 'text-gray-400 hover:text-gray-200'
          }`}
        >
          Adaptive Quizzes
        </button>
        <button
          onClick={() => setActiveTab('flashcards')}
          className={`flex-1 py-3 text-xs font-extrabold rounded-xl transition-all ${
            activeTab === 'flashcards'
              ? 'bg-purple-600 text-white shadow-lg'
              : 'text-gray-400 hover:text-gray-200'
          }`}
        >
          Spaced Recall Flashcards ({activeFlashcards.length})
        </button>
      </div>

      {activeTab === 'quiz' ? (
        <div className="bg-[#090d16]/80 border border-[#1f2937]/50 rounded-[2rem] p-6 space-y-6 backdrop-blur-xl shadow-2xl relative overflow-hidden">
          <div className="absolute top-0 left-0 w-full h-[3px] bg-gradient-to-r from-purple-500 to-cyan-400" />

          {showSummary ? (
            /* END OF QUIZ SUMMARY */
            <div className="space-y-5">
              <div className="flex items-center justify-between border-b border-gray-800/60 pb-4">
                <div>
                  <span className="text-[10px] bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 font-extrabold px-2.5 py-1 rounded-lg uppercase tracking-wider">
                    Adaptive Session Complete
                  </span>
                  <h3 className="text-lg font-black text-white mt-2">Cognitive Quiz Summary</h3>
                </div>
                <div className="text-right">
                  <span className="text-[10px] text-gray-400 uppercase font-bold block">Actual Score</span>
                  <span className="text-2xl font-black text-cyan-400">
                    {totalCorrect}/{sessionAttempts.length} ({actualScorePct}%)
                  </span>
                </div>
              </div>

              {/* Concept Mastery Changes */}
              <div className="p-4 rounded-2xl bg-gray-950/60 border border-gray-800/70 space-y-2.5">
                <div className="flex items-center gap-2 text-xs font-bold text-purple-300 uppercase tracking-wider">
                  <BarChart3 className="h-4 w-4" />
                  <span>Concept Mastery Changes</span>
                </div>
                {Object.keys(latestMastery).length === 0 ? (
                  <p className="text-xs text-gray-400">No mastery records available yet.</p>
                ) : (
                  <div className="space-y-2">
                    {Array.from(new Set(sessionAttempts.map((a) => a.concept))).map((concept) => {
                      const before = baselineMastery[concept] ?? 0;
                      const after = latestMastery[concept] ?? before;
                      const delta = Number((after - before).toFixed(1));
                      return (
                        <div key={concept} className="flex items-center justify-between text-xs bg-gray-900/60 px-3 py-2 rounded-xl">
                          <span className="font-semibold text-white">{concept}</span>
                          <span className="font-bold text-gray-300">
                            {before.toFixed(1)}% → <span className="text-cyan-400">{after.toFixed(1)}%</span>{' '}
                            <span className={delta >= 0 ? 'text-emerald-400' : 'text-red-400'}>
                              ({delta >= 0 ? `+${delta}` : delta}%)
                            </span>
                          </span>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>

              {/* Detected Learning Gaps */}
              <div className="p-4 rounded-2xl bg-gray-950/60 border border-gray-800/70 space-y-2">
                <div className="flex items-center gap-2 text-xs font-bold text-amber-300 uppercase tracking-wider">
                  <Brain className="h-4 w-4" />
                  <span>Detected Learning Gaps</span>
                </div>
                {misconceptionReport?.misconceptions?.length > 0 ? (
                  <ul className="space-y-1.5 text-xs text-gray-300">
                    {misconceptionReport.misconceptions.map((m: any, idx: number) => (
                      <li key={idx} className="bg-amber-500/5 border border-amber-500/20 rounded-xl p-2.5">
                        <strong className="text-white">{m.concept}:</strong> {m.suspected_misconception}{' '}
                        <span className="text-gray-400">(Evidence: {m.evidence_count}, Severity: {m.severity})</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-xs text-emerald-300">No recurring misconceptions detected in recorded attempts.</p>
                )}
              </div>

              {/* Recommended Next Activity */}
              {nextActionReport?.primary_action && (
                <div className="p-4 rounded-2xl bg-purple-500/10 border border-purple-500/30 space-y-1.5">
                  <div className="flex items-center gap-2 text-xs font-bold text-purple-300 uppercase tracking-wider">
                    <Target className="h-4 w-4 text-cyan-400" />
                    <span>Recommended Next Activity</span>
                  </div>
                  <p className="text-sm font-bold text-white">{nextActionReport.primary_action.concept}</p>
                  <p className="text-xs text-gray-300">{nextActionReport.primary_action.recommended_activity}</p>
                  <p className="text-[11px] text-gray-400">{nextActionReport.primary_action.reason}</p>
                </div>
              )}

              <button
                onClick={handleRestartSession}
                className="w-full py-4 rounded-2xl bg-gradient-to-r from-purple-600 to-indigo-600 text-white font-bold text-sm flex items-center justify-center gap-2 hover:scale-[1.01] transition-all"
              >
                <RefreshCw className="h-4 w-4" />
                <span>Start New Adaptive Session</span>
              </button>
            </div>
          ) : quizLoading ? (
            <div className="flex flex-col items-center justify-center p-12 min-h-[300px] text-gray-500">
              <Loader2 className="h-10 w-10 text-purple-400 animate-spin mb-4" />
              <p className="text-xs font-bold uppercase tracking-widest text-purple-300">
                Generating Cognitive Question...
              </p>
            </div>
          ) : quizError || !currentQuestion ? (
            <div className="p-8 text-center space-y-4">
              <AlertCircle className="h-12 w-12 text-red-500 mx-auto" />
              <p className="text-gray-300 text-sm font-semibold">
                {quizError || 'Failed to assemble question. Please check connectivity.'}
              </p>
              <button
                onClick={() => fetchQuestion(targetChapter, targetDifficulty)}
                className="px-5 py-2.5 bg-purple-600 text-white rounded-xl text-xs font-bold"
              >
                Retry Connection
              </button>
            </div>
          ) : (
            <>
              {/* Quiz Header */}
              <div className="flex justify-between items-center pb-4 border-b border-gray-800/40">
                <div className="space-y-0.5">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-[9px] bg-purple-500/10 border border-purple-500/25 text-purple-300 font-extrabold px-2.5 py-1 rounded-lg uppercase tracking-wider">
                      {currentQuestion.subject} Unit
                    </span>
                    <span className="text-[9px] bg-cyan-500/10 border border-cyan-500/25 text-cyan-300 font-extrabold px-2.5 py-1 rounded-lg uppercase tracking-wider">
                      Difficulty: {currentQuestion.difficulty}
                    </span>
                    <span className="text-[9px] bg-gray-800 text-gray-300 font-bold px-2.5 py-1 rounded-lg">
                      Q{Math.min(sessionAttempts.length + (isAnswered ? 0 : 1), SESSION_LENGTH)}/{SESSION_LENGTH}
                    </span>
                  </div>
                  <h3 className="text-sm font-bold text-white mt-1.5">{currentQuestion.chapter} Active Test</h3>
                  <p className="text-[11px] text-gray-400">{adaptationNote}</p>
                </div>
                <div className="flex items-center gap-1.5 text-xs font-bold bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 px-3 py-1.5 rounded-xl shadow-sm">
                  <Award className="h-3.5 w-3.5" />
                  <span>+25 XP</span>
                </div>
              </div>

              {/* Question */}
              <div className="p-5 rounded-2xl bg-gray-950/60 border border-gray-850">
                <h4 className="text-base sm:text-lg font-bold text-white leading-relaxed">
                  {currentQuestion.question}
                </h4>
              </div>

              {/* Hint */}
              <div>
                <button
                  onClick={() => setShowHint(!showHint)}
                  className="text-xs font-extrabold text-cyan-400 hover:text-cyan-300 flex items-center gap-1.5 bg-cyan-500/5 hover:bg-cyan-500/10 px-3.5 py-2 rounded-xl border border-cyan-500/10 transition-colors"
                >
                  <Lightbulb className="h-4 w-4" />
                  <span>{showHint ? 'Hide Concept Clue' : 'Show Concept Clue'}</span>
                </button>

                <AnimatePresence>
                  {showHint && (
                    <motion.div
                      initial={{ opacity: 0, height: 0 }}
                      animate={{ opacity: 1, height: 'auto' }}
                      exit={{ opacity: 0, height: 0 }}
                      className="mt-2.5 p-4 rounded-xl border border-cyan-500/20 bg-cyan-500/5 text-xs text-cyan-200/90 leading-relaxed font-light overflow-hidden"
                    >
                      <strong>Concept Clue:</strong> {currentQuestion.hint}
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>

              {/* Options */}
              <div className="space-y-2.5">
                {currentQuestion.options.map((option, index) => {
                  let optionStyles = 'border-gray-800 bg-[#090d16]/30 text-gray-400 hover:border-gray-700';

                  if (selectedOption === index) {
                    optionStyles = 'border-purple-500 bg-purple-500/10 text-white font-extrabold';
                  }

                  if (isAnswered) {
                    if (index === currentQuestion.correctAnswer) {
                      optionStyles = 'border-emerald-500 bg-emerald-500/10 text-emerald-400 font-extrabold';
                    } else if (selectedOption === index) {
                      optionStyles = 'border-red-500 bg-red-500/10 text-red-400 font-extrabold';
                    } else {
                      optionStyles = 'border-gray-900 bg-gray-950/30 text-gray-600';
                    }
                  }

                  return (
                    <button
                      key={index}
                      disabled={isAnswered}
                      onClick={() => handleOptionSelect(index)}
                      className={`w-full p-4 rounded-2xl border text-left flex items-center justify-between transition-all ${optionStyles}`}
                    >
                      <div className="flex items-center gap-3">
                        <div
                          className={`h-7 w-7 rounded-lg border flex items-center justify-center text-xs font-bold transition-all ${
                            selectedOption === index
                              ? 'border-purple-500 bg-purple-500 text-white'
                              : 'border-gray-800 text-gray-500'
                          }`}
                        >
                          {String.fromCharCode(65 + index)}
                        </div>
                        <span className="text-sm font-semibold">{option}</span>
                      </div>

                      {isAnswered && index === currentQuestion.correctAnswer && (
                        <CheckCircle className="h-5 w-5 text-emerald-400 shrink-0" />
                      )}
                      {isAnswered && selectedOption === index && index !== currentQuestion.correctAnswer && (
                        <XCircle className="h-5 w-5 text-red-400 shrink-0" />
                      )}
                    </button>
                  );
                })}
              </div>

              {/* Confidence 1-4 Selector */}
              {!isAnswered && (
                <div className="space-y-2 pt-2">
                  <div className="flex items-center justify-between text-[11px] font-bold uppercase tracking-wider text-gray-400">
                    <span>How confident are you? (1–4)</span>
                    <span className="flex items-center gap-1 text-cyan-400">
                      <Clock className="h-3.5 w-3.5" /> Timing active
                    </span>
                  </div>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                    {CONFIDENCE_OPTIONS.map((opt) => (
                      <button
                        key={opt.level}
                        type="button"
                        onClick={() => setConfidenceLevel(opt.level)}
                        className={`py-2.5 px-3 rounded-xl border text-xs font-bold transition-all ${
                          confidenceLevel === opt.level
                            ? 'border-cyan-400 bg-cyan-500/15 text-cyan-300'
                            : 'border-gray-800 bg-gray-950/40 text-gray-400 hover:border-gray-700'
                        }`}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {submitError && (
                <div className="p-3 rounded-xl border border-red-500/30 bg-red-500/10 text-xs text-red-300 flex items-center gap-2">
                  <AlertCircle className="h-4 w-4 shrink-0" />
                  <span>{submitError}</span>
                </div>
              )}

              {/* Submit / Next */}
              <div className="flex gap-3 pt-4 border-t border-gray-850">
                {!isAnswered ? (
                  <button
                    onClick={handleQuizSubmit}
                    disabled={selectedOption === null || confidenceLevel === null || isSubmitting}
                    className={`w-full py-4 rounded-2xl bg-purple-600 text-white font-extrabold text-xs tracking-wider uppercase flex items-center justify-center gap-2 transition-all ${
                      selectedOption === null || confidenceLevel === null || isSubmitting
                        ? 'opacity-40 cursor-not-allowed'
                        : 'hover:bg-purple-750 hover:scale-[1.01] active:scale-95'
                    }`}
                  >
                    {isSubmitting ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" />
                        <span>Recording Cognitive Evidence...</span>
                      </>
                    ) : (
                      <span>Verify Answer Selection</span>
                    )}
                  </button>
                ) : (
                  <>
                    <button
                      onClick={handleNextQuestion}
                      className="flex-1 py-4 rounded-2xl bg-gradient-to-r from-purple-600 to-indigo-600 text-white font-bold text-sm flex items-center justify-center gap-2 hover:scale-[1.01] transition-all"
                    >
                      <span>
                        {sessionAttempts.length >= SESSION_LENGTH
                          ? 'View Quiz Summary'
                          : 'Fetch Next Adaptive Question'}
                      </span>
                      <ArrowRight className="h-4 w-4" />
                    </button>
                    {sessionAttempts.length < SESSION_LENGTH && (
                      <button
                        onClick={() => setShowSummary(true)}
                        className="px-4 py-4 rounded-2xl border border-gray-700 text-gray-300 text-xs font-bold hover:border-gray-500 transition-all"
                      >
                        Finish
                      </button>
                    )}
                  </>
                )}
              </div>

              {/* Diagnostics, Concise Insight & Explanation */}
              <AnimatePresence>
                {isAnswered && (
                  <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="space-y-4"
                  >
                    {learningInsight && (
                      <div className="p-4 rounded-2xl border border-cyan-500/30 bg-cyan-500/10 space-y-1">
                        <span className="text-[10px] font-extrabold uppercase tracking-wider text-cyan-300">
                          Cognitive Learning Insight
                        </span>
                        <p className="text-xs text-white leading-relaxed">{learningInsight}</p>
                      </div>
                    )}

                    {/* Explanation */}
                    <div className="p-4 rounded-2xl border border-gray-850 bg-gray-950/40 space-y-2">
                      <h5
                        className={`text-xs font-bold uppercase tracking-wider ${
                          selectedOption === currentQuestion.correctAnswer
                            ? 'text-emerald-400'
                            : 'text-red-400'
                        }`}
                      >
                        {selectedOption === currentQuestion.correctAnswer
                          ? 'Correct! Conceptual proof:'
                          : 'Conceptual Correction:'}
                      </h5>
                      <p className="text-xs text-gray-400 leading-relaxed font-light">
                        {currentQuestion.explanation}
                      </p>
                    </div>

                    {/* AI Diagnostics & Next Action */}
                    {diagnostics && (
                      <div className="p-4.5 rounded-2xl border border-purple-500/20 bg-purple-500/5 space-y-2">
                        <div className="text-xs font-bold text-purple-400 uppercase tracking-widest flex items-center gap-1.5">
                          <Sparkles className="h-4 w-4 text-cyan-400" />
                          <span>Updated Mastery & Next Action</span>
                        </div>
                        <div className="grid grid-cols-2 gap-4 text-xs py-1">
                          <div>
                            <span className="text-gray-500 font-bold block uppercase tracking-wider text-[8px]">
                              Concept Mastery
                            </span>
                            <span className="text-base text-white font-black">
                              {(latestMastery[currentQuestion.chapter] ?? 0).toFixed(1)}%
                            </span>
                          </div>
                          <div>
                            <span className="text-gray-500 font-bold block uppercase tracking-wider text-[8px]">
                              Next Best Action
                            </span>
                            <span className="text-xs text-purple-300 font-bold block mt-0.5">
                              {nextActionReport?.primary_action?.recommended_activity ||
                                diagnostics.recommendations?.[0]}
                            </span>
                          </div>
                        </div>
                      </div>
                    )}
                  </motion.div>
                )}
              </AnimatePresence>
            </>
          )}
        </div>
      ) : (
        /* FLASHCARDS RENDER */
        <div className="space-y-6">
          {activeFlashcards.length === 0 ? (
            <div className="p-12 text-center rounded-[2rem] border border-gray-800/80 bg-[#090d16]/80 space-y-3">
              <CheckCircle className="h-10 w-10 text-emerald-400 mx-auto" />
              <h4 className="text-sm font-bold text-white">Active Recall Deck Stabilized!</h4>
              <p className="text-xs text-gray-500 font-light">
                Your Learner Digital Twin reports zero cards requiring spaced intervals right now.
              </p>
            </div>
          ) : (
            <div className="space-y-6">
              <div className="flex justify-between items-center text-xs font-bold text-gray-500 uppercase tracking-widest pl-1">
                <span>
                  Recall exercise {currentCardIndex + 1} of {activeFlashcards.length}
                </span>
                <span className="text-purple-400">Targeting Memory Decay</span>
              </div>

              <div
                className="perspective-1000 w-full h-72 cursor-pointer relative"
                onClick={() => setIsFlipped(!isFlipped)}
              >
                <motion.div
                  animate={{ rotateY: isFlipped ? 180 : 0 }}
                  transition={{ duration: 0.5, ease: 'easeInOut' }}
                  className="w-full h-full absolute rounded-[2rem] border border-[#1f2937]/50 bg-[#090d16]/90 shadow-2xl p-8 flex flex-col justify-between items-center text-center overflow-hidden"
                  style={{ transformStyle: 'preserve-3d' }}
                >
                  <div
                    className="absolute inset-0 p-8 flex flex-col justify-between items-center text-center"
                    style={{ backfaceVisibility: 'hidden' }}
                  >
                    <span className="text-[9px] bg-purple-500/10 border border-purple-500/25 text-purple-300 font-extrabold px-3 py-1 rounded-lg uppercase tracking-wider shrink-0">
                      {activeFlashcards[currentCardIndex].subject} Concept
                    </span>
                    <h3 className="text-xl md:text-2xl font-black text-white px-4 leading-snug my-auto">
                      {activeFlashcards[currentCardIndex].concept}
                    </h3>
                    <span className="text-[10px] text-gray-550 font-bold uppercase tracking-wider shrink-0 flex items-center gap-1">
                      <RefreshCw className="h-3.5 w-3.5 animate-spin text-cyan-400" /> Click to Flip Card
                    </span>
                  </div>

                  <div
                    className="absolute inset-0 p-8 flex flex-col justify-between items-center text-center bg-purple-950/20"
                    style={{ backfaceVisibility: 'hidden', transform: 'rotateY(180deg)' }}
                  >
                    <span className="text-[9px] bg-cyan-500/10 border border-cyan-500/25 text-cyan-300 font-extrabold px-3 py-1 rounded-lg uppercase tracking-wider shrink-0">
                      Decay Level: {activeFlashcards[currentCardIndex].memoryStrength}%
                    </span>

                    <div className="my-auto space-y-3">
                      <h4 className="text-sm text-gray-400 font-bold uppercase tracking-wider">
                        Automated Active Retrieval Guidance
                      </h4>
                      <p className="text-sm font-semibold text-white leading-relaxed px-4">
                        Recall formula expansions or principal proof models for{' '}
                        <strong className="text-purple-400">
                          {activeFlashcards[currentCardIndex].concept}
                        </strong>
                        . Do you know it from memory?
                      </p>
                    </div>

                    <span className="text-[10px] text-purple-400 font-bold uppercase tracking-wider shrink-0">
                      Tap again to return to card front
                    </span>
                  </div>
                </motion.div>
              </div>

              <div className="flex gap-4">
                <button
                  onClick={() => handleFlashcardRating(activeFlashcards[currentCardIndex].id, false)}
                  className="flex-1 py-4 bg-red-500/10 border border-red-500/35 hover:bg-red-500 text-red-400 hover:text-white font-extrabold text-xs tracking-wider uppercase rounded-2xl transition-all shadow-md flex items-center justify-center gap-2"
                >
                  ✕ Struggling / Decay High
                </button>
                <button
                  onClick={() => handleFlashcardRating(activeFlashcards[currentCardIndex].id, true)}
                  className="flex-1 py-4 bg-emerald-500/10 border border-emerald-500/35 hover:bg-emerald-500 text-emerald-400 hover:text-white font-extrabold text-xs tracking-wider uppercase rounded-2xl transition-all shadow-md flex items-center justify-center gap-2"
                >
                  ✓ Recalled it / Restored
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
