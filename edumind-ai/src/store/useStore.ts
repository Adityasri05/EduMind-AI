import { create } from 'zustand';
import { api, getAuthToken, setAuthToken } from '@/utils/api';
import { cognitiveApi } from '@/utils/cognitiveApi';
import type {
  CognitiveProfile,
  MisconceptionReport,
  NextBestActionReport,
  RetentionReport,
} from '@/types/cognitive';

export type UserRole = 'student' | 'parent' | 'teacher' | 'guest';
export type LearningStyle = 'visual' | 'auditory' | 'reading_writing' | 'kinesthetic';
export type LearningGoal = 'engineering' | 'medical' | 'high_school' | 'coding' | 'languages';
export type Language = 'english' | 'hindi' | 'spanish' | 'marathi' | 'bengali';

export interface ChatMessage {
  id: string;
  sender: 'user' | 'ai';
  text: string;
  timestamp: string;
  voiceUrl?: string;
  imageUrl?: string;
  conceptMap?: {
    nodes: Array<{ id: string; label: string; x: number; y: number; status: 'mastered' | 'learning' | 'locked' }>;
    links: Array<{ source: string; target: string }>;
  };
  steps?: string[];
  formulas?: string[];
  examples?: string[];
  verification_question?: string;
  response_source?: string;
}

export interface SpacedRepetitionCard {
  id: string;
  concept: string;
  subject: string;
  memoryStrength: number;
  nextReviewDue: string;
  lastReviewed?: string;
}

export interface StudyCircle {
  id: string;
  name: string;
  members: number;
  activity: string;
  joined: boolean;
}

export interface PlannerTask {
  id: string;
  title: string;
  subject: string;
  completed: boolean;
  priority: 'high' | 'medium' | 'low';
}

export interface AccessibilitySettings {
  dyslexiaMode: boolean;
  highContrast: boolean;
  largeText: boolean;
  reducedMotion: boolean;
}

export interface StudentProfilePayload {
  full_name: string;
  profile_picture?: string | null;
  age_range?: string | null;
  education_level: string;
  institution_name?: string | null;
  class_level: string;
  academic_year: string;
  primary_subjects: string[];
  learning_style: string;
  preferred_language: string;
  daily_study_availability: string;
  session_duration: string;
  learning_goals: string[];
}

interface AppState {
  // Authentication & Onboarding
  studentId: number | null;
  userRole: UserRole;
  isLoggedIn: boolean;
  onboardingCompleted: boolean;
  studentEmail: string;
  studentName: string;
  learningStyle: LearningStyle;
  learningGoal: LearningGoal;
  language: Language;
  selectedSubjects: string[];
  profilePicture: string | null;
  ageRange: string | null;
  educationLevel: string;
  institutionName: string | null;
  classLevel: string;
  academicYear: string;
  dailyStudyAvailability: string;
  sessionDuration: string;
  learningGoals: string[];

  // Progress (sourced from backend)
  xp: number;
  streak: number;
  level: number;
  studyHours: number;
  retentionScore: number;
  readinessScore: number;
  offlineMode: boolean;

  // Active Modules Data
  chatHistory: ChatMessage[];
  tasks: PlannerTask[];
  revisionQueue: SpacedRepetitionCard[];
  studyCircles: StudyCircle[];

  // Accessibility
  accessibilitySettings: AccessibilitySettings;

  // Cognitive Learning Engine State (API-backed)
  cognitiveProfile: CognitiveProfile | null;
  misconceptionReport: MisconceptionReport | null;
  retentionReport: RetentionReport | null;
  nextBestAction: NextBestActionReport | null;
  cognitiveLoading: boolean;
  cognitiveError: string | null;
  activeTutorPrompt: string | null;
  activeQuizConcept: string | null;

  // Actions
  setLoggedIn: (loggedIn: boolean) => void;
  setUserRole: (role: UserRole) => void;
  setOnboardingData: (
    name: string,
    goal: LearningGoal,
    lang: Language,
    style: LearningStyle,
    subjects: string[],
    email?: string,
    password?: string
  ) => Promise<void>;
  loginStudent: (identifier: string, password?: string) => Promise<boolean>;
  signUpWithEmail: (name: string, email: string, password: string) => Promise<boolean>;
  completeProfileSetup: (payload: StudentProfilePayload) => Promise<void>;
  hydrateSession: () => Promise<{ authenticated: boolean; onboardingCompleted: boolean }>;
  logout: () => void;
  addXp: (amount: number) => void;
  incrementStreak: () => void;
  toggleOfflineMode: () => void;
  addChatMessage: (msg: Omit<ChatMessage, 'id' | 'timestamp'>) => void;
  clearChat: () => void;
  loadTasks: (targetStudentId?: number) => Promise<void>;
  toggleTaskCompletion: (taskId: string) => Promise<void>;
  addTask: (title: string, subject: string, priority: 'high' | 'medium' | 'low') => Promise<void>;
  toggleAccessibilitySetting: (key: keyof AccessibilitySettings) => void;
  reviewSpacedCard: (id: string, knowIt: boolean) => Promise<void>;
  toggleStudyCircle: (id: string) => void;
  refreshCognitiveState: (targetStudentId?: number) => Promise<void>;
  setActiveTutorPrompt: (prompt: string | null) => void;
  setActiveQuizConcept: (concept: string | null) => void;
}

export const welcomeMessages: Record<Language, string> = {
  english: 'Welcome to EduMind AI! I am your personal cognitive companion. What would you like to master today?',
  hindi: 'EduMind AI में आपका स्वागत है! मैं आपका व्यक्तिगत शिक्षण साथी हूँ। आज आप किस विषय में महारत हासिल करना चाहेंगे?',
  spanish: '¡Bienvenido a EduMind AI! Soy tu compañero cognitivo personal. ¿Qué te gustaría dominar hoy?',
  marathi: 'EduMind AI मध्ये आपले स्वागत आहे! मी तुमचा वैयक्तिक शिक्षण सोबती आहे. आज तुम्हाला कोणत्या विषयात प्रभुत्व मिळवायचे आहे?',
  bengali: 'EduMind AI-তে আপনাকে স্বাগত! আমি আপনার ব্যক্তিগত শেখার সঙ্গী। আজ আপনি কোন বিষয়ে দক্ষতা অর্জন করতে চান?',
};

export const useStore = create<AppState>((set, get) => ({
  studentId: null,
  userRole: 'student',
  isLoggedIn: false,
  onboardingCompleted: false,
  studentEmail: '',
  studentName: '',
  learningStyle: 'visual',
  learningGoal: 'engineering',
  language: 'english',
  selectedSubjects: [],
  profilePicture: null,
  ageRange: null,
  educationLevel: '',
  institutionName: null,
  classLevel: '',
  academicYear: '',
  dailyStudyAvailability: '',
  sessionDuration: '',
  learningGoals: [],

  xp: 0,
  streak: 0,
  level: 1,
  studyHours: 0,
  retentionScore: 0,
  readinessScore: 0,
  offlineMode: false,

  chatHistory: [
    {
      id: 'welcome',
      sender: 'ai',
      text: welcomeMessages['english'],
      timestamp: '',
    },
  ],

  tasks: [],
  revisionQueue: [],
  studyCircles: [],

  accessibilitySettings: {
    dyslexiaMode: false,
    highContrast: false,
    largeText: false,
    reducedMotion: false,
  },

  cognitiveProfile: null,
  misconceptionReport: null,
  retentionReport: null,
  nextBestAction: null,
  cognitiveLoading: false,
  cognitiveError: null,
  activeTutorPrompt: null,
  activeQuizConcept: null,

  setActiveTutorPrompt: (prompt) => set({ activeTutorPrompt: prompt }),
  setActiveQuizConcept: (concept) => set({ activeQuizConcept: concept }),

  refreshCognitiveState: async (targetStudentId) => {
    const sId = targetStudentId || get().studentId;
    if (!sId || !getAuthToken()) return;
    set({ cognitiveLoading: true, cognitiveError: null });
    try {
      const data = await cognitiveApi.fetchAllCognitiveData(sId);
      set({
        cognitiveProfile: data.profile,
        misconceptionReport: data.misconceptions,
        retentionReport: data.retention,
        nextBestAction: data.nextAction,
        cognitiveLoading: false,
        cognitiveError: null,
      });
    } catch (err: any) {
      set({
        cognitiveLoading: false,
        cognitiveError: err?.message
          ? `Unable to load cognitive analytics (${err.message}).`
          : 'Unable to load cognitive analytics from backend.',
      });
    }
  },

  setLoggedIn: (loggedIn) => set({ isLoggedIn: loggedIn }),
  setUserRole: (role) => set({ userRole: role }),

  setOnboardingData: async (name, goal, lang, style, subjects, email = '', password = '') => {
    const student = await api.registerStudent(name, goal, lang, style, email, password);
    const welcomeGreeting = welcomeMessages[lang] || welcomeMessages['english'];
    set({
      studentId: student.id,
      studentName: student.name,
      learningGoal: goal,
      language: lang,
      learningStyle: style,
      selectedSubjects: subjects,
      isLoggedIn: true,
      xp: student.xp ?? 0,
      streak: student.streak ?? 0,
      level: student.level ?? 1,
      studyHours: student.study_hours ?? 0,
      retentionScore: student.retention_score ?? 0,
      readinessScore: student.readiness_score ?? 0,
      tasks: [],
      revisionQueue: [],
      chatHistory: [
        {
          id: 'welcome-onboarding',
          sender: 'ai',
          text: welcomeGreeting,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ],
    });
    await Promise.allSettled([get().refreshCognitiveState(student.id), get().loadTasks(student.id)]);
  },

  signUpWithEmail: async (name, email, password) => {
    const student = await api.registerStudent(name, 'engineering', 'english', 'visual', email, password);
    const lang = (student.preferred_language || 'english') as Language;
    const welcomeGreeting = welcomeMessages[lang] || welcomeMessages['english'];
    const completed = Boolean(student.onboarding_completed);
    set({
      studentId: student.id,
      studentEmail: student.email || email,
      studentName: student.name,
      isLoggedIn: true,
      onboardingCompleted: completed,
      xp: student.xp ?? 0,
      streak: student.streak ?? 0,
      level: student.level ?? 1,
      studyHours: student.study_hours ?? 0,
      retentionScore: student.retention_score ?? 0,
      readinessScore: student.readiness_score ?? 0,
      chatHistory: [
        {
          id: 'welcome-signup',
          sender: 'ai',
          text: welcomeGreeting,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ],
    });
    return completed;
  },

  completeProfileSetup: async (payload) => {
    const updated = await api.completeOnboarding(payload);
    const lang = (updated.preferred_language || 'english') as Language;
    const welcomeGreeting = welcomeMessages[lang] || welcomeMessages['english'];
    set({
      studentId: updated.id,
      studentEmail: updated.email || get().studentEmail,
      studentName: updated.name,
      learningGoal: (updated.learning_goal || 'engineering') as LearningGoal,
      language: lang,
      learningStyle: (updated.learning_style || 'visual') as LearningStyle,
      selectedSubjects: updated.primary_subjects || payload.primary_subjects,
      profilePicture: updated.profile_picture ?? null,
      ageRange: updated.age_range ?? null,
      educationLevel: updated.education_level || payload.education_level,
      institutionName: updated.institution_name ?? null,
      classLevel: updated.class_level || payload.class_level,
      academicYear: updated.academic_year || payload.academic_year,
      dailyStudyAvailability: updated.daily_study_availability || payload.daily_study_availability,
      sessionDuration: updated.session_duration || payload.session_duration,
      learningGoals: updated.learning_goals || payload.learning_goals,
      onboardingCompleted: Boolean(updated.onboarding_completed),
      isLoggedIn: true,
      chatHistory: [
        {
          id: 'welcome-onboarding',
          sender: 'ai',
          text: welcomeGreeting,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ],
    });
    await Promise.allSettled([get().refreshCognitiveState(updated.id), get().loadTasks(updated.id)]);
  },

  loginStudent: async (identifier, password = '') => {
    const student = await api.loginStudent(identifier, password);
    const lang = (student.preferred_language || 'english') as Language;
    const welcomeGreeting = welcomeMessages[lang] || welcomeMessages['english'];
    const completed = Boolean(student.onboarding_completed);
    set({
      studentId: student.id,
      studentEmail: student.email || '',
      studentName: student.name,
      learningGoal: (student.learning_goal || 'engineering') as LearningGoal,
      language: lang,
      learningStyle: (student.learning_style || 'visual') as LearningStyle,
      selectedSubjects: student.primary_subjects || [],
      profilePicture: student.profile_picture ?? null,
      ageRange: student.age_range ?? null,
      educationLevel: student.education_level || '',
      institutionName: student.institution_name ?? null,
      classLevel: student.class_level || '',
      academicYear: student.academic_year || '',
      dailyStudyAvailability: student.daily_study_availability || '',
      sessionDuration: student.session_duration || '',
      learningGoals: student.learning_goals || [],
      onboardingCompleted: completed,
      isLoggedIn: true,
      xp: student.xp ?? 0,
      streak: student.streak ?? 0,
      level: student.level ?? 1,
      studyHours: student.study_hours ?? 0,
      retentionScore: student.retention_score ?? 0,
      readinessScore: student.readiness_score ?? 0,
      chatHistory: [
        {
          id: 'welcome-login',
          sender: 'ai',
          text: welcomeGreeting,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ],
    });
    if (completed) {
      await Promise.allSettled([get().refreshCognitiveState(student.id), get().loadTasks(student.id)]);
    }
    return completed;
  },

  hydrateSession: async () => {
    const token = getAuthToken();
    if (!token) return { authenticated: false, onboardingCompleted: false };
    try {
      const student = await api.getMe();
      const lang = (student.preferred_language || 'english') as Language;
      const completed = Boolean(student.onboarding_completed);
      set({
        studentId: student.id,
        studentEmail: student.email || '',
        studentName: student.name,
        learningGoal: (student.learning_goal || 'engineering') as LearningGoal,
        language: lang,
        learningStyle: (student.learning_style || 'visual') as LearningStyle,
        selectedSubjects: student.primary_subjects || [],
        profilePicture: student.profile_picture ?? null,
        ageRange: student.age_range ?? null,
        educationLevel: student.education_level || '',
        institutionName: student.institution_name ?? null,
        classLevel: student.class_level || '',
        academicYear: student.academic_year || '',
        dailyStudyAvailability: student.daily_study_availability || '',
        sessionDuration: student.session_duration || '',
        learningGoals: student.learning_goals || [],
        onboardingCompleted: completed,
        isLoggedIn: true,
        xp: student.xp ?? 0,
        streak: student.streak ?? 0,
        level: student.level ?? 1,
        studyHours: student.study_hours ?? 0,
        retentionScore: student.retention_score ?? 0,
        readinessScore: student.readiness_score ?? 0,
      });
      if (completed) {
        await Promise.allSettled([get().refreshCognitiveState(student.id), get().loadTasks(student.id)]);
      }
      return { authenticated: true, onboardingCompleted: completed };
    } catch {
      setAuthToken(null);
      return { authenticated: false, onboardingCompleted: false };
    }
  },

  logout: () => {
    setAuthToken(null);
    set({
      studentId: null,
      isLoggedIn: false,
      onboardingCompleted: false,
      studentEmail: '',
      studentName: '',
      selectedSubjects: [],
      profilePicture: null,
      ageRange: null,
      educationLevel: '',
      institutionName: null,
      classLevel: '',
      academicYear: '',
      dailyStudyAvailability: '',
      sessionDuration: '',
      learningGoals: [],
      xp: 0,
      streak: 0,
      level: 1,
      studyHours: 0,
      retentionScore: 0,
      readinessScore: 0,
      tasks: [],
      revisionQueue: [],
      studyCircles: [],
      cognitiveProfile: null,
      misconceptionReport: null,
      retentionReport: null,
      nextBestAction: null,
      cognitiveError: null,
      activeTutorPrompt: null,
      activeQuizConcept: null,
      chatHistory: [
        {
          id: 'welcome',
          sender: 'ai',
          text: welcomeMessages['english'],
          timestamp: '',
        },
      ],
    });
  },

  addXp: (amount) =>
    set((state) => {
      const newXp = state.xp + amount;
      const nextLevelThreshold = state.level * 250;
      if (newXp >= nextLevelThreshold) {
        return { xp: newXp - nextLevelThreshold, level: state.level + 1 };
      }
      return { xp: newXp };
    }),

  incrementStreak: () => set((state) => ({ streak: state.streak + 1 })),
  toggleOfflineMode: () => set((state) => ({ offlineMode: !state.offlineMode })),

  addChatMessage: (msg) =>
    set((state) => ({
      chatHistory: [
        ...state.chatHistory,
        {
          ...msg,
          id: Math.random().toString(36).substring(7),
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ],
    })),

  clearChat: () =>
    set((state) => ({
      chatHistory: [
        {
          id: 'welcome-reset',
          sender: 'ai',
          text: welcomeMessages[state.language] || welcomeMessages['english'],
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ],
    })),

  loadTasks: async (targetStudentId) => {
    const sId = targetStudentId || get().studentId;
    if (!sId || !getAuthToken()) return;
    try {
      const rows = await api.getStudyTasks(sId);
      set({
        tasks: rows.map((r: any) => ({
          id: String(r.id),
          title: r.title,
          subject: r.subject,
          completed: Boolean(r.completed),
          priority: (r.priority || 'medium') as 'high' | 'medium' | 'low',
        })),
      });
    } catch {
      // leave tasks as-is on transient error
    }
  },

  toggleTaskCompletion: async (taskId) => {
    const numericId = Number(taskId);
    if (!Number.isNaN(numericId) && getAuthToken()) {
      const updated = await api.toggleStudyTask(numericId);
      set((state) => ({
        tasks: state.tasks.map((t) =>
          t.id === taskId ? { ...t, completed: Boolean(updated.completed) } : t
        ),
      }));
    } else {
      set((state) => ({
        tasks: state.tasks.map((t) => (t.id === taskId ? { ...t, completed: !t.completed } : t)),
      }));
    }
  },

  addTask: async (title, subject, priority) => {
    const sId = get().studentId;
    if (sId && getAuthToken()) {
      const created = await api.createStudyTask(sId, title, subject, priority);
      set((state) => ({
        tasks: [
          ...state.tasks,
          {
            id: String(created.id),
            title: created.title,
            subject: created.subject,
            completed: Boolean(created.completed),
            priority: (created.priority || priority) as 'high' | 'medium' | 'low',
          },
        ],
      }));
    }
  },

  toggleAccessibilitySetting: (key) =>
    set((state) => ({
      accessibilitySettings: {
        ...state.accessibilitySettings,
        [key]: !state.accessibilitySettings[key],
      },
    })),

  reviewSpacedCard: async (id, knowIt) => {
    const numericId = Number(id);
    if (!Number.isNaN(numericId) && getAuthToken()) {
      await api.reviewSpacedCard(numericId, knowIt);
      await get().refreshCognitiveState();
    }
  },

  toggleStudyCircle: (id) =>
    set((state) => ({
      studyCircles: state.studyCircles.map((circle) =>
        circle.id === id
          ? {
              ...circle,
              joined: !circle.joined,
              members: circle.joined ? circle.members - 1 : circle.members + 1,
            }
          : circle
      ),
    })),
}));
