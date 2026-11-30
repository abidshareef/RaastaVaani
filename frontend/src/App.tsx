import React, { useCallback, useEffect, useState } from 'react';
import { LayoutDashboard, Mic, ShieldCheck } from 'lucide-react';
import { FleetDashboard } from './components/dashboard/FleetDashboard';
import { VoiceWorkspace } from './components/voice/VoiceWorkspace';
import { ConfirmationCard } from './components/workflow/ConfirmationCard';
import { InformationReview } from './components/workflow/InformationReview';
import { ResultCard } from './components/workflow/ResultCard';
import { useVoice } from './hooks/useVoice';
import { api } from './services/api';
import { UI_STRINGS } from './services/i18n';
import type {
  CapabilitiesResponse,
  ChatTurn,
  LanguageCode,
  SimulationResultResponse,
  WorkflowDetailResponse,
} from './types/api';

const LANG_OPTIONS: Array<{ code: LanguageCode; label: string }> = [
  { code: 'hi', label: 'हिन्दी (Hindi)' },
  { code: 'te', label: 'తెలుగు (Telugu)' },
  { code: 'en', label: 'English' },
];

export const App: React.FC = () => {
  const [view, setView] = useState<'driver' | 'fleet'>('driver');
  const [language, setLanguage] = useState<LanguageCode>('hi');
  const [capabilities, setCapabilities] = useState<CapabilitiesResponse | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [caseId, setCaseId] = useState<string | null>(null);
  const [workflow, setWorkflow] = useState<WorkflowDetailResponse | null>(null);
  const [simResult, setSimResult] = useState<SimulationResultResponse | null>(null);
  const [history, setHistory] = useState<ChatTurn[]>([]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const t = UI_STRINGS[language];

  useEffect(() => {
    api
      .getCapabilities()
      .then(setCapabilities)
      .catch(() => {
        // Backend may still be booting
      });
  }, []);

  const refreshWorkflow = useCallback(async (cid: string) => {
    const detail = await api.getWorkflow(cid);
    setWorkflow(detail);
  }, []);

  const handleStartConversation = async () => {
    setIsProcessing(true);
    setErrorMsg(null);
    setSimResult(null);
    try {
      const s = await api.createSession(language);
      const b = await api.startBreakdown(s.session_id);
      setSessionId(s.session_id);
      setCaseId(b.case_id);
      setHistory([
        {
          id: `init-${Date.now()}`,
          role: 'assistant',
          text: b.next_question,
          language,
          timestamp: new Date().toISOString(),
        },
      ]);
      await refreshWorkflow(b.case_id);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Unable to start session.');
    } finally {
      setIsProcessing(false);
    }
  };

  const handleSendText = useCallback(
    async (text: string, mode: string) => {
      if (!sessionId || !caseId) return;
      setIsProcessing(true);
      setErrorMsg(null);
      setHistory((prev) => [
        ...prev,
        { id: `u-${Date.now()}`, role: 'driver', text, language, timestamp: new Date().toISOString(), provider: mode },
      ]);
      try {
        const resp = await api.sendMessage(sessionId, text, language, mode, caseId);
        setHistory((prev) => [
          ...prev,
          { id: resp.message_id, role: 'assistant', text: resp.assistant_response, language, timestamp: new Date().toISOString() },
        ]);
        await refreshWorkflow(resp.case_id);
      } catch (err) {
        setErrorMsg(err instanceof Error ? err.message : 'Failed to process message.');
      } finally {
        setIsProcessing(false);
      }
    },
    [sessionId, caseId, language, refreshWorkflow]
  );

  const voice = useVoice(language, (transcript, mode) => {
    void handleSendText(transcript, mode);
  });

  const handleConfirm = async () => {
    if (!caseId) return;
    setIsProcessing(true);
    setErrorMsg(null);
    try {
      await api.confirmWorkflow(caseId, true, {
        existing_vehicle_number: true,
        replacement_vehicle_number: true,
        ewb_number: true,
        location: true,
        breakdown_reason: true,
        remaining_distance_km: true,
      });
      await refreshWorkflow(caseId);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Confirmation failed.');
    } finally {
      setIsProcessing(false);
    }
  };

  const handleEdit = async () => {
    if (!caseId) return;
    setIsProcessing(true);
    try {
      await api.confirmWorkflow(caseId, false, {});
      await refreshWorkflow(caseId);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleCancel = async () => {
    await handleSendText('Cancel workflow', 'text');
  };

  const handleExecuteSimulation = async () => {
    if (!caseId) return;
    setIsProcessing(true);
    setErrorMsg(null);
    try {
      const idemKey = `rv-${caseId}-${Date.now()}`;
      const res = await api.executeSimulation(caseId, idemKey);
      setSimResult(res);
      await refreshWorkflow(caseId);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Simulation execution failed.');
    } finally {
      setIsProcessing(false);
    }
  };

  const handleStartNew = () => {
    setSessionId(null);
    setCaseId(null);
    setWorkflow(null);
    setSimResult(null);
    setHistory([]);
    setErrorMsg(null);
  };

  const activeProvider = capabilities?.voice.active_provider || 'browser_fallback';

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-900/90 sticky top-0 z-20 backdrop-blur">
        <div className="mx-auto max-w-4xl px-4 py-3 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-cyan-600 text-slate-950 font-extrabold">
              RV
            </div>
            <div>
              <h1 className="text-base font-bold tracking-tight text-white">RaastaVaani</h1>
              <p className="text-[11px] text-cyan-300">Voice-First Logistics Assistant · Simulated GST Mode</p>
            </div>
          </div>

          <nav className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => setView('driver')}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold ${
                view === 'driver' ? 'bg-cyan-600 text-slate-950' : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
              }`}
            >
              <Mic className="h-3.5 w-3.5" /> {t.driverMode}
            </button>
            <button
              type="button"
              onClick={() => setView('fleet')}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold ${
                view === 'fleet' ? 'bg-cyan-600 text-slate-950' : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
              }`}
            >
              <LayoutDashboard className="h-3.5 w-3.5" /> {t.fleetDashboard}
            </button>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-4xl px-4 py-6 space-y-5">
        {view === 'fleet' ? (
          <FleetDashboard />
        ) : !sessionId ? (
          /* Screen 1: Driver Home & Language Selection */
          <section className="rounded-2xl border border-slate-800 bg-slate-900 p-6 sm:p-8 space-y-6">
            <div className="space-y-2">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-cyan-700/60 bg-cyan-950/60 px-3 py-1 text-xs font-medium text-cyan-300">
                <ShieldCheck className="h-3.5 w-3.5" /> Human-Confirmed · Simulated GST Workflow
              </span>
              <h2 className="text-2xl sm:text-3xl font-extrabold text-white">
                Speak the problem. RaastaVaani handles the workflow.
              </h2>
              <p className="text-sm text-slate-300">{t.tagline}</p>
            </div>

            <div className="space-y-2">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Select Language / भाषा चुनें / భాషను ఎంచుకోండి
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                {LANG_OPTIONS.map((opt) => (
                  <button
                    key={opt.code}
                    type="button"
                    onClick={() => setLanguage(opt.code)}
                    className={`rounded-xl border px-4 py-3.5 text-sm font-semibold transition ${
                      language === opt.code
                        ? 'border-cyan-400 bg-cyan-950/60 text-cyan-200'
                        : 'border-slate-700 bg-slate-950 text-slate-300 hover:border-slate-600'
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="rounded-lg border border-slate-800 bg-slate-950 p-3.5 text-xs text-slate-400 space-y-1">
              <p className="font-semibold text-slate-200">
                Voice Mode Status: {activeProvider.replace(/_/g, ' ').toUpperCase()} (Demo Mode Available)
              </p>
              <p>{t.micPermissionNote}</p>
            </div>

            {errorMsg && (
              <p role="alert" className="rounded-lg border border-red-800 bg-red-950/50 p-3 text-xs text-red-200">
                {errorMsg}
              </p>
            )}

            <button
              type="button"
              disabled={isProcessing}
              onClick={() => void handleStartConversation()}
              className="w-full rounded-xl bg-cyan-600 py-4 text-base font-bold text-slate-950 shadow-lg hover:bg-cyan-500 disabled:opacity-50"
            >
              {isProcessing ? t.processing : t.startConversation}
            </button>
          </section>
        ) : (
          /* Active Breakdown Workflow: Voice Workspace + Review + Confirmation + Result */
          <div className="space-y-5">
            {errorMsg && (
              <p role="alert" className="rounded-lg border border-red-800 bg-red-950/50 p-3 text-xs text-red-200">
                {errorMsg}
              </p>
            )}

            {simResult && caseId ? (
              <ResultCard language={language} caseId={caseId} result={simResult} onStartNew={handleStartNew} />
            ) : (
              <>
                <VoiceWorkspace
                  language={language}
                  activeProvider={activeProvider}
                  workflowState={workflow?.case.current_state || 'COLLECTING_DETAILS'}
                  isListening={voice.isListening}
                  isProcessing={isProcessing}
                  liveTranscript={voice.liveTranscript}
                  voiceError={voice.voiceError}
                  history={history}
                  onStartMic={voice.startListening}
                  onStopMic={voice.stopListening}
                  onSendText={(text, mode) => void handleSendText(text, mode)}
                  onSpeak={voice.speakText}
                />

                {workflow && <InformationReview language={language} workflow={workflow} />}

                {workflow && (
                  <ConfirmationCard
                    language={language}
                    workflow={workflow}
                    isProcessing={isProcessing}
                    onConfirm={() => void handleConfirm()}
                    onEdit={() => void handleEdit()}
                    onCancel={() => void handleCancel()}
                    onExecute={() => void handleExecuteSimulation()}
                  />
                )}
              </>
            )}
          </div>
        )}
      </main>
    </div>
  );
};

export default App;
