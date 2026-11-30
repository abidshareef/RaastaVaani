import React from 'react';
import { CheckCircle2, Download, RotateCcw } from 'lucide-react';
import { UI_STRINGS } from '../../services/i18n';
import type { LanguageCode, SimulationResultResponse } from '../../types/api';

interface Props {
  language: LanguageCode;
  caseId: string;
  result: SimulationResultResponse;
  onStartNew: () => void;
}

export const ResultCard: React.FC<Props> = ({ language, caseId, result, onStartNew }) => {
  const t = UI_STRINGS[language];

  return (
    <div className="rounded-xl border border-emerald-700/60 bg-slate-900 p-5 space-y-4">
      <div className="flex items-center gap-2.5">
        <CheckCircle2 className="h-6 w-6 text-emerald-400" />
        <div>
          <h2 className="text-base font-bold text-white">Simulated Workflow Completed</h2>
          <p className="text-xs font-semibold text-amber-300">{result.disclaimer}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 rounded-lg bg-slate-950 p-3.5 border border-slate-800 text-xs">
        <div>
          <span className="text-slate-400 block">Simulation Reference</span>
          <span className="font-mono font-bold text-cyan-300">{result.simulation_reference}</span>
        </div>
        <div>
          <span className="text-slate-400 block">Case ID</span>
          <span className="font-mono text-white">{caseId}</span>
        </div>
        <div>
          <span className="text-slate-400 block">Status</span>
          <span className="font-semibold text-emerald-300">{result.status}</span>
        </div>
        <div>
          <span className="text-slate-400 block">Timestamp (UTC)</span>
          <span className="text-white">{result.created_at}</span>
        </div>
      </div>

      <p className="text-xs text-slate-300">
        {result.simulated_result.validity_extension.explanation}
      </p>

      <div className="flex flex-wrap gap-3">
        <a
          href={result.report_url}
          target="_blank"
          rel="noopener noreferrer"
          className="flex-1 inline-flex items-center justify-center gap-2 rounded-lg bg-cyan-600 px-4 py-3 text-sm font-bold text-slate-950 hover:bg-cyan-500"
        >
          <Download className="h-4 w-4" />
          {t.downloadPdf}
        </a>
        <button
          type="button"
          onClick={onStartNew}
          className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-4 py-3 text-sm font-medium text-slate-200 hover:bg-slate-700"
        >
          <RotateCcw className="h-4 w-4" />
          {t.startNew}
        </button>
      </div>
    </div>
  );
};
