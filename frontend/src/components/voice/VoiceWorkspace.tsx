import React, { useState } from 'react';
import { Mic, MicOff, Send, Volume2 } from 'lucide-react';
import { UI_STRINGS } from '../../services/i18n';
import type { ChatTurn, LanguageCode } from '../../types/api';

export type VoiceUiState =
  | 'READY'
  | 'LISTENING'
  | 'PROCESSING'
  | 'UNDERSTANDING'
  | 'NEEDS CLARIFICATION'
  | 'READY FOR CONFIRMATION'
  | 'COMPLETED'
  | 'ERROR';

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

function resolveVoiceUiState(
  isListening: boolean,
  isProcessing: boolean,
  voiceError: string | null,
  workflowState: string
): VoiceUiState {
  if (voiceError) return 'ERROR';
  if (isListening) return 'LISTENING';
  if (isProcessing) return 'PROCESSING';
  if (workflowState === 'COMPLETED') return 'COMPLETED';
  if (workflowState === 'AWAITING_USER_CONFIRMATION' || workflowState === 'READY_FOR_SIMULATION') {
    return 'READY FOR CONFIRMATION';
  }
  if (workflowState === 'AWAITING_CLARIFICATION') return 'NEEDS CLARIFICATION';
  if (workflowState === 'VALIDATING_DETAILS') return 'UNDERSTANDING';
  return 'READY';
}

const STATE_STYLES: Record<VoiceUiState, { dot: string; text: string; border: string }> = {
  READY: { dot: 'bg-cyan-400', text: 'text-cyan-300', border: 'border-slate-700' },
  LISTENING: { dot: 'bg-red-500 animate-pulse', text: 'text-red-300', border: 'border-red-700/80' },
  PROCESSING: { dot: 'bg-cyan-400 animate-pulse', text: 'text-cyan-200', border: 'border-cyan-700/80' },
  UNDERSTANDING: { dot: 'bg-cyan-400', text: 'text-cyan-200', border: 'border-cyan-700/80' },
  'NEEDS CLARIFICATION': { dot: 'bg-amber-400', text: 'text-amber-300', border: 'border-amber-700/80' },
  'READY FOR CONFIRMATION': { dot: 'bg-emerald-400', text: 'text-emerald-300', border: 'border-emerald-700/80' },
  COMPLETED: { dot: 'bg-emerald-400', text: 'text-emerald-300', border: 'border-emerald-700/80' },
  ERROR: { dot: 'bg-red-500', text: 'text-red-300', border: 'border-red-700/80' },
};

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
  const uiState = resolveVoiceUiState(isListening, isProcessing, voiceError, workflowState);
  const style = STATE_STYLES[uiState];

  const handleManualSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = manualText.trim();
    if (!cleaned || isProcessing) return;
    onSendText(cleaned, 'text');
    setManualText('');
  };

  return (
    <section className={`border ${style.border} bg-[#121821] p-5 space-y-5`}>
      {/* Control-Room Status Strip */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#263242] pb-3.5">
        <div className="flex items-center gap-2.5">
          <span className={`h-2.5 w-2.5 rounded-full ${style.dot}`} />
          <div>
            <p className="text-[11px] uppercase tracking-widest text-slate-400">Voice Interaction State</p>
            <p className={`text-sm font-bold tracking-wide ${style.text}`}>{uiState}</p>
          </div>
        </div>
        <div className="text-right">
          <p className="text-[11px] uppercase tracking-widest text-slate-400">Active Voice Provider</p>
          <p className="text-xs font-mono font-semibold text-slate-200">
            {activeProvider.replace(/_/g, ' ').toUpperCase()}
          </p>
        </div>
      </div>

      {/* Central Microphone Stage */}
      <div className="flex flex-col items-center py-4 space-y-3.5 bg-[#0b0f14] border border-[#263242]">
        <button
          type="button"
          onClick={isListening ? onStopMic : onStartMic}
          disabled={isProcessing}
          aria-label={isListening ? 'Stop recording' : t.tapToSpeak}
          className={`flex h-24 w-24 items-center justify-center rounded-full border-2 transition focus:outline-none focus:ring-4 focus:ring-cyan-500/40 ${
            isListening
              ? 'bg-red-600 border-red-400 text-white'
              : 'bg-[#0891b2] border-cyan-300 hover:bg-cyan-500 text-[#0b0f14]'
          } disabled:opacity-50`}
        >
          {isListening ? <MicOff className="h-9 w-9" /> : <Mic className="h-9 w-9" />}
        </button>

        {/* Functional Waveform Indicator (active only while listening) */}
        {isListening && (
          <div className="flex items-center gap-1.5 h-6" aria-hidden="true">
            {[0, 0.15, 0.3, 0.45, 0.2, 0.35, 0.1].map((delay, idx) => (
              <span
                key={idx}
                className="w-1 h-5 bg-cyan-400 rv-wave-bar"
                style={{ animationDelay: `${delay}s` }}
              />
            ))}
          </div>
        )}

        <p className="text-sm font-semibold text-[#f5f3ee]">
          {isProcessing ? t.processing : isListening ? t.listening : t.tapToSpeak}
        </p>

        {liveTranscript && (
          <div className="w-[92%] border-l-2 border-cyan-400 bg-[#121821] px-3.5 py-2 text-sm text-cyan-100">
            <span className="text-[10px] uppercase tracking-widest text-slate-400 block">Live Transcript</span>
            {liveTranscript}
          </div>
        )}

        {voiceError && (
          <p role="alert" className="w-[92%] border-l-2 border-amber-500 bg-amber-950/40 px-3.5 py-2 text-xs text-amber-200">
            {voiceError}
          </p>
        )}
      </div>

      {/* Explicit Demo Mode Utterances */}
      <div className="space-y-2">
        <p className="text-[11px] font-semibold uppercase tracking-widest text-slate-400">{t.demoStepLabel}</p>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
          {t.demoSamples.map((sample) => (
            <button
              key={sample.label}
              type="button"
              disabled={isProcessing}
              onClick={() => onSendText(sample.text, 'demo_voice')}
              className="border border-[#263242] bg-[#18212d] px-3 py-2.5 text-left text-xs font-medium text-slate-200 hover:border-cyan-500 hover:text-cyan-200 disabled:opacity-50"
            >
              {sample.label}
            </button>
          ))}
        </div>
      </div>

      {/* Conversation Transcript Log */}
      <div className="max-h-72 overflow-y-auto space-y-2.5 bg-[#0b0f14] p-3.5 border border-[#263242]">
        {history.length === 0 ? (
          <p className="text-xs text-slate-500 text-center py-4">Conversation log will appear here.</p>
        ) : (
          history.map((turn) => (
            <div
              key={turn.id}
              className={`flex flex-col ${turn.role === 'driver' ? 'items-end' : 'items-start'}`}
            >
              <div
                className={`max-w-[88%] px-3.5 py-2.5 text-sm ${
                  turn.role === 'driver'
                    ? 'bg-[#0891b2] text-[#0b0f14] font-medium'
                    : 'bg-[#18212d] text-[#f5f3ee] border-l-2 border-cyan-500'
                }`}
              >
                <p>{turn.text}</p>
                {turn.role === 'assistant' && (
                  <button
                    type="button"
                    onClick={() => onSpeak(turn.text)}
                    className="mt-1.5 inline-flex items-center gap-1 text-[11px] font-semibold text-cyan-300 hover:text-cyan-200"
                  >
                    <Volume2 className="h-3.5 w-3.5" /> Play Spoken Prompt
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
          className="flex-1 border border-[#263242] bg-[#0b0f14] px-3.5 py-2.5 text-sm text-[#f5f3ee] placeholder-slate-500 focus:border-cyan-500 focus:outline-none"
        />
        <button
          type="submit"
          disabled={isProcessing || !manualText.trim()}
          className="inline-flex items-center gap-1.5 bg-[#0891b2] px-4 py-2.5 text-sm font-bold text-[#0b0f14] hover:bg-cyan-500 disabled:opacity-50"
        >
          <Send className="h-4 w-4" />
          {t.send}
        </button>
      </form>
    </section>
  );
};
