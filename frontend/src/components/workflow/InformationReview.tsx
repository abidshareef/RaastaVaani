import React from 'react';
import { UI_STRINGS } from '../../services/i18n';
import type { LanguageCode, WorkflowDetailResponse } from '../../types/api';

interface Props {
  language: LanguageCode;
  workflow: WorkflowDetailResponse;
}

const FIELDS: Array<{ key: keyof WorkflowDetailResponse['case']; label: string }> = [
  { key: 'existing_vehicle_number', label: 'Existing Vehicle' },
  { key: 'replacement_vehicle_number', label: 'Replacement Vehicle' },
  { key: 'ewb_number', label: 'E-Way Bill Number' },
  { key: 'location', label: 'Breakdown Location' },
  { key: 'breakdown_reason', label: 'Breakdown Reason' },
  { key: 'remaining_distance_km', label: 'Remaining Distance (km)' },
];

export const InformationReview: React.FC<Props> = ({ language, workflow }) => {
  const t = UI_STRINGS[language];
  const errorMap = new Map(workflow.validation.errors.map((e) => [e.field, e.message]));

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 sm:p-5 space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-base font-semibold text-white">{t.reviewTitle}</h2>
        <span className="text-xs text-slate-400">Case: {workflow.case.id.slice(0, 8)}</span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {FIELDS.map(({ key, label }) => {
          const rawVal = workflow.case[key];
          const conf = workflow.field_confidence[key];
          const isConfirmed = Boolean(workflow.confirmed_fields[key]);
          const errMsg = errorMap.get(key);
          const isMissing = rawVal === null || rawVal === undefined || rawVal === '';
          const isUncertain = !isMissing && (Boolean(errMsg) || (conf !== undefined && conf < 0.65));

          let badgeText = 'Valid';
          let badgeClass = 'bg-emerald-950 text-emerald-300 border-emerald-700/60';
          if (isMissing) {
            badgeText = 'Missing';
            badgeClass = 'bg-slate-800 text-slate-400 border-slate-700';
          } else if (isUncertain) {
            badgeText = 'Uncertain';
            badgeClass = 'bg-amber-950 text-amber-300 border-amber-700/60';
          } else if (isConfirmed) {
            badgeText = 'Confirmed';
            badgeClass = 'bg-cyan-950 text-cyan-300 border-cyan-700/60';
          }

          const displayVal = isMissing
            ? '—'
            : key === 'breakdown_reason'
              ? String(rawVal).replace(/_/g, ' ')
              : key === 'remaining_distance_km'
                ? `${rawVal} km`
                : String(rawVal);

          return (
            <div key={key} className="rounded-lg border border-slate-800 bg-slate-950 p-3 space-y-1">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs text-slate-400">{label}</span>
                <span className={`rounded-full border px-2 py-0.5 text-[11px] font-medium ${badgeClass}`}>
                  {badgeText}
                </span>
              </div>
              <p className="text-sm font-semibold text-white break-words">{displayVal}</p>
              {conf !== undefined && !isMissing && (
                <p className="text-[11px] text-slate-500">Confidence: {Math.round(conf * 100)}%</p>
              )}
              {errMsg && <p className="text-[11px] text-amber-300">{errMsg}</p>}
            </div>
          );
        })}
      </div>
    </div>
  );
};
