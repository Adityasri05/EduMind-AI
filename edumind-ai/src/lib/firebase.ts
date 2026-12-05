import { initializeApp, getApps, getApp, type FirebaseApp } from 'firebase/app';
import { getAnalytics, isSupported, type Analytics } from 'firebase/analytics';

const firebaseConfig = {
  apiKey: 'AIzaSyCsH89aKD7YXpXyKD5vdZwMPZkZHK-zZnw',
  authDomain: 'edumind-ai-26.firebaseapp.com',
  projectId: 'edumind-ai-26',
  storageBucket: 'edumind-ai-26.firebasestorage.app',
  messagingSenderId: '277034162071',
  appId: '1:277034162071:web:85f4803c12e707752896d2',
  measurementId: 'G-3W2S8JDNC8',
};

export const firebaseApp: FirebaseApp =
  getApps().length > 0 ? getApp() : initializeApp(firebaseConfig);

export async function initFirebaseAnalytics(): Promise<Analytics | null> {
  if (typeof window === 'undefined') return null;
  try {
    const supported = await isSupported();
    if (!supported) return null;
    return getAnalytics(firebaseApp);
  } catch {
    return null;
  }
}
