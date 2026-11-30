import React, { useState } from 'react';
import { Mic, MicOff, Send, Volume2 } from 'lucide-react';
import { UI_STRINGS } from '../../services/i18n';
import type { ChatTurn, LanguageCode } from '../../types/api';

interface Props {
  language: LanguageCode;
  activeProvider: string;
  workflowState: string;
  isListening: boolean;
  isProcessing: boolean;
  liveTranscript: string;
  voiceError: string | null;
  history: ChatTurn[];
  onStartMic: () => void;
  onStopMic: () => void;
  onSendText: (text: string, mode: string) => void;
  onSpeak: (text: string) => void;
}

export const VoiceWorkspace: React.FC<Props> = ({
  language,
  activeProvider,
  workflowState,
  isListening,
  isProcessing,
  liveTranscript,
  voiceError,
  history,
  onStartMic,
  onStopMic,
  onSendText,
  onSpeak,
}) => {
  const [manualText, setManualText] = useState('');
  const t = UI_STRINGS[language];

  const handleManualSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = manualText.trim();
    if (!cleaned || isProcessing) return;
    onSendText(cleaned, 'text');
    setManualText('');
  };

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 sm:p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
        <div>
          <p className="text-xs uppercase tracking-wider text-slate-400">Workflow State</p>
          <p className="text-sm font-semibold text-cyan-400">{workflowState.replace(/_/g, ' ')}</p>
        </div>
        <span className="rounded-full border border-cyan-700/60 bg-cyan-950/60 px-3 py-1 text-xs font-medium text-cyan-300">
          Voice Provider: {activeProvider.replace(/_/g, ' ').toUpperCase()}
        </span>
      </div>

      {/* Large Driver-First Microphone Control */}
      <div className="flex flex-col items-center py-3 space-y-3">
        <button
          type="button"
          onClick={isListening ? onStopMic : onStartMic}
          disabled={isProcessing}
          aria-label={isListening ? 'Stop recording' : t.tapToSpeak}
          className={`flex h-24 w-24 items-center justify-center rounded-full shadow-lg transition focus:outline-none focus:ring-4 focus:ring-cyan-400/50 ${
            isListening
              ? 'bg-red-600 text-white animate-pulse'
              : 'bg-cyan-600 hover:bg-cyan-500 text-slate-950'
          } disabled:opacity-50`}
        >
          {isListening ? <MicOff className="h-10 w-10" /> : <Mic className="h-10 w-10" />}
        </button>
        <p className="text-sm font-medium text-slate-200">
          {isProcessing ? t.processing : isListening ? t.listening : t.tapToSpeak}
        </p>
        {liveTranscript && (
          <div className="w-full rounded-lg border border-cyan-800/50 bg-slate-950 px-3 py-2 text-sm text-cyan-200">
            <span className="text-xs uppercase text-slate-400 block">Live Transcript</span>
            {liveTranscript}
          </div>
        )}
        {voiceError && (
          <p role="alert" className="w-full rounded-lg border border-amber-700/60 bg-amber-950/50 px-3 py-2 text-xs text-amber-200">
            {voiceError}
          </p>
        )}
      </div>

      {/* Deterministic Demo Mode Quick Utterances */}
      <div className="space-y-2">
        <p className="text-xs font-medium uppercase tracking-wider text-slate-400">{t.demoStepLabel}</p>
        <div className="flex flex-wrap gap-2">
          {t.demoSamples.map((sample) => (
            <button
              key={sample.label}
              type="button"
              disabled={isProcessing}
              onClick={() => onSendText(sample.text, 'demo_voice')}
              className="rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-medium text-slate-200 hover:border-cyan-500 hover:text-cyan-300 disabled:opacity-50"
            >
              {sample.label}
            </button>
          ))}
        </div>
      </div>

      {/* Conversation History */}
      <div className="max-h-72 overflow-y-auto space-y-2 rounded-lg bg-slate-950 p-3 border border-slate-800">
        {history.length === 0 ? (
          <p className="text-xs text-slate-500 text-center py-4">Conversation will appear here.</p>
        ) : (
          history.map((turn) => (
            <div
              key={turn.id}
              className={`flex flex-col ${turn.role === 'driver' ? 'items-end' : 'items-start'}`}
            >
              <div
                className={`max-w-[88%] rounded-xl px-3.5 py-2.5 text-sm ${
                  turn.role === 'driver'
                    ? 'bg-cyan-700 text-white'
                    : 'bg-slate-800 text-slate-100 border border-slate-700'
                }`}
              >
                <p>{turn.text}</p>
                {turn.role === 'assistant' && (
                  <button
                    type="button"
                    onClick={() => onSpeak(turn.text)}
                    className="mt-1.5 inline-flex items-center gap-1 text-xs text-cyan-300 hover:text-cyan-200"
                  >
                    <Volume2 className="h-3.5 w-3.5" /> Play Audio
                  </button>
                )}
              </div>
            </div>
          ))
        )}
      </div>

      {/* Manual Text Fallback */}
      <form onSubmit={handleManualSubmit} className="flex gap-2">
        <input
          type="text"
          value={manualText}
          onChange={(e) => setManualText(e.target.value)}
          placeholder={t.typeFallbackPlaceholder}
          className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-white placeholder-slate-500 focus:border-cyan-500 focus:outline-none"
        />
        <button
          type="submit"
          disabled={isProcessing || !manualText.trim()}
          className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-600 px-4 py-2.5 text-sm font-semibold text-slate-950 hover:bg-cyan-500 disabled:opacity-50"
        >
          <Send className="h-4 w-4" />
          {t.send}
        </button>
      </form>
    </div>
  );
};
