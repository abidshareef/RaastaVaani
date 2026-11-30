import React from 'react';
import { AlertTriangle, CheckCircle2, Edit3, XCircle } from 'lucide-react';
import { UI_STRINGS } from '../../services/i18n';
import type { LanguageCode, WorkflowDetailResponse } from '../../types/api';

interface Props {
  language: LanguageCode;
  workflow: WorkflowDetailResponse;
  isProcessing: boolean;
  onConfirm: () => void;
  onEdit: () => void;
  onCancel: () => void;
  onExecute: () => void;
}

export const ConfirmationCard: React.FC<Props> = ({
  language,
  workflow,
  isProcessing,
  onConfirm,
  onEdit,
  onCancel,
  onExecute,
}) => {
  const t = UI_STRINGS[language];
  const state = workflow.case.current_state;
  const isAwaitingConfirm = state === 'AWAITING_USER_CONFIRMATION';
  const isReady = state === 'READY_FOR_SIMULATION';

  if (!isAwaitingConfirm && !isReady) return null;

  return (
    <div className="rounded-xl border border-cyan-700/60 bg-slate-900 p-4 sm:p-5 space-y-4">
      <h2 className="text-base font-bold text-white">{t.confirmTitle}</h2>

      <div className="flex items-start gap-2.5 rounded-lg border border-amber-600/60 bg-amber-950/50 p-3 text-xs text-amber-200">
        <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-amber-400" />
        <p>{t.simWarning}</p>
      </div>

      <div className="grid grid-cols-2 gap-2 text-xs bg-slate-950 p-3 rounded-lg border border-slate-800">
        <div>
          <span className="text-slate-400 block">Existing Vehicle</span>
          <span className="font-semibold text-white">{workflow.case.existing_vehicle_number}</span>
        </div>
        <div>
          <span className="text-slate-400 block">Replacement Vehicle</span>
          <span className="font-semibold text-white">{workflow.case.replacement_vehicle_number}</span>
        </div>
        <div>
          <span className="text-slate-400 block">E-Way Bill</span>
          <span className="font-semibold text-cyan-300">{workflow.case.ewb_number}</span>
        </div>
        <div>
          <span className="text-slate-400 block">Location</span>
          <span className="font-semibold text-white">{workflow.case.location}</span>
        </div>
      </div>

      <div className="flex flex-wrap gap-2.5">
        {isAwaitingConfirm && (
          <>
            <button
              type="button"
              disabled={isProcessing}
              onClick={onConfirm}
              className="flex-1 inline-flex items-center justify-center gap-2 rounded-lg bg-emerald-600 px-4 py-3 text-sm font-semibold text-white hover:bg-emerald-500 disabled:opacity-50"
            >
              <CheckCircle2 className="h-4 w-4" />
              {t.confirmBtn}
            </button>
            <button
              type="button"
              disabled={isProcessing}
              onClick={onEdit}
              className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-4 py-3 text-sm font-medium text-slate-200 hover:bg-slate-700 disabled:opacity-50"
            >
              <Edit3 className="h-4 w-4" />
              {t.editBtn}
            </button>
          </>
        )}

        {isReady && (
          <button
            type="button"
            disabled={isProcessing}
            onClick={onExecute}
            className="flex-1 inline-flex items-center justify-center gap-2 rounded-lg bg-cyan-600 px-4 py-3 text-sm font-bold text-slate-950 hover:bg-cyan-500 disabled:opacity-50"
          >
            <CheckCircle2 className="h-4 w-4" />
            {t.executeBtn}
          </button>
        )}

        <button
          type="button"
          disabled={isProcessing}
          onClick={onCancel}
          className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-red-800/70 bg-red-950/40 px-4 py-3 text-sm font-medium text-red-300 hover:bg-red-950/80 disabled:opacity-50"
        >
          <XCircle className="h-4 w-4" />
          {t.cancelBtn}
        </button>
      </div>
    </div>
  );
};
