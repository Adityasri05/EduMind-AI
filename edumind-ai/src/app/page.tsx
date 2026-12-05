'use client';

import React, { useEffect, useState } from 'react';
import LandingPage from '@/components/LandingPage';
import AuthScreen from '@/components/AuthScreen';
import GetStarted from '@/components/GetStarted';
import StudentProfileSetup from '@/components/StudentProfileSetup';
import AppShell from '@/components/AppShell';
import { useStore } from '@/store/useStore';

type AppView = 'landing' | 'auth' | 'get_started' | 'profile_setup' | 'app';

export default function Home() {
  const [view, setView] = useState<AppView>('landing');
  const [authMode, setAuthMode] = useState<'signin' | 'signup'>('signin');
  const [checkingSession, setCheckingSession] = useState(true);

  const hydrateSession = useStore((s) => s.hydrateSession);
  const logout = useStore((s) => s.logout);

  useEffect(() => {
    let active = true;
    hydrateSession()
      .then(({ authenticated, onboardingCompleted }) => {
        if (!active) return;
        if (authenticated) {
          setView(onboardingCompleted ? 'app' : 'get_started');
        } else {
          setView('landing');
        }
      })
      .finally(() => {
        if (active) setCheckingSession(false);
      });
    return () => {
      active = false;
    };
  }, [hydrateSession]);

  const handleOpenSignIn = () => {
    setAuthMode('signin');
    setView('auth');
  };

  const handleOpenSignUp = () => {
    setAuthMode('signup');
    setView('auth');
  };

  const handleAuthenticated = (onboardingCompleted: boolean) => {
    setView(onboardingCompleted ? 'app' : 'get_started');
  };

  const handleLogout = () => {
    logout();
    setView('landing');
  };

  if (checkingSession) {
    return (
      <main className="min-h-screen bg-[#030712] flex items-center justify-center text-gray-400 text-xs font-semibold">
        Restoring EduMind AI session...
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-[#090d16]">
      {view === 'landing' && (
        <LandingPage
          onStartLearning={handleOpenSignUp}
          onSignIn={handleOpenSignIn}
          onTryVoiceTutor={handleOpenSignUp}
        />
      )}
      {view === 'auth' && (
        <AuthScreen
          initialMode={authMode}
          onBack={() => setView('landing')}
          onAuthenticated={handleAuthenticated}
        />
      )}
      {view === 'get_started' && (
        <GetStarted
          onGetStarted={() => setView('profile_setup')}
          onLogout={handleLogout}
        />
      )}
      {view === 'profile_setup' && (
        <StudentProfileSetup onCompleted={() => setView('app')} />
      )}
      {view === 'app' && <AppShell onLogout={handleLogout} />}
    </main>
  );
}
