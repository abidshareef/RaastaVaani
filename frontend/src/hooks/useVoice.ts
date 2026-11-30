import { useCallback, useRef, useState } from 'react';
import { SPEECH_LANG_MAP } from '../services/i18n';
import type { LanguageCode } from '../types/api';

interface SpeechRecognitionEventLike {
  results: {
    [index: number]: {
      [index: number]: { transcript: string };
      isFinal: boolean;
    };
    length: number;
  };
}

interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  maxAlternatives: number;
  start: () => void;
  stop: () => void;
  onresult: ((e: SpeechRecognitionEventLike) => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  onend: (() => void) | null;
}

export function useVoice(language: LanguageCode, onTranscript: (text: string, mode: string) => void) {
  const [isListening, setIsListening] = useState(false);
  const [liveTranscript, setLiveTranscript] = useState('');
  const [voiceError, setVoiceError] = useState<string | null>(null);
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);

  const browserSpeechSupported =
    typeof window !== 'undefined' &&
    ('SpeechRecognition' in window || 'webkitSpeechRecognition' in window);

  const startListening = useCallback(() => {
    setVoiceError(null);
    if (!browserSpeechSupported) {
      setVoiceError('Browser live speech recognition is unavailable here. Use Demo Mode or Manual Text below.');
      return;
    }

    const Win = window as unknown as {
      SpeechRecognition?: new () => SpeechRecognitionLike;
      webkitSpeechRecognition?: new () => SpeechRecognitionLike;
    };
    const Ctor = Win.SpeechRecognition || Win.webkitSpeechRecognition;
    if (!Ctor) return;

    const rec = new Ctor();
    rec.lang = SPEECH_LANG_MAP[language];
    rec.interimResults = true;
    rec.maxAlternatives = 1;

    rec.onresult = (event) => {
      let combined = '';
      let isFinal = false;
      for (let i = 0; i < event.results.length; i += 1) {
        combined += event.results[i][0].transcript;
        if (event.results[i].isFinal) isFinal = true;
      }
      setLiveTranscript(combined);
      if (isFinal && combined.trim()) {
        setIsListening(false);
        onTranscript(combined.trim(), 'browser_voice');
      }
    };

    rec.onerror = (event) => {
      setIsListening(false);
      if (event.error === 'not-allowed') {
        setVoiceError('Microphone permission was denied. Allow mic access or use Demo Mode / Manual Text.');
      } else if (event.error === 'no-speech') {
        setVoiceError('No speech detected. Tap the microphone again and speak clearly.');
      } else {
        setVoiceError(`Voice recognition unavailable (${event.error}). Use Demo Mode or Manual Text.`);
      }
    };

    rec.onend = () => {
      setIsListening(false);
    };

    recognitionRef.current = rec;
    setLiveTranscript('');
    setIsListening(true);
    try {
      rec.start();
    } catch {
      setIsListening(false);
      setVoiceError('Could not start microphone. Use Demo Mode or Manual Text.');
    }
  }, [browserSpeechSupported, language, onTranscript]);

  const stopListening = useCallback(() => {
    recognitionRef.current?.stop();
    setIsListening(false);
  }, []);

  const speakText = useCallback(
    (text: string) => {
      if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;
      try {
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.lang = SPEECH_LANG_MAP[language];
        utterance.rate = 0.95;
        window.speechSynthesis.speak(utterance);
      } catch {
        // Ignore TTS playback errors silently
      }
    },
    [language]
  );

  return {
    browserSpeechSupported,
    isListening,
    liveTranscript,
    voiceError,
    startListening,
    stopListening,
    speakText,
  };
}
