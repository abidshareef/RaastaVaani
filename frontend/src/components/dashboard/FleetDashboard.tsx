import React, { useEffect, useState } from 'react';
import { Download, RefreshCw } from 'lucide-react';
import { api } from '../../services/api';
import type { FleetDashboardResponse } from '../../types/api';

export const FleetDashboard: React.FC = () => {
  const [data, setData] = useState<FleetDashboardResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const resp = await api.getFleetDashboard();
      setData(resp);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load fleet dashboard');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  if (loading && !data) {
    return <p className="text-sm text-slate-400 py-8 text-center">Loading fleet records...</p>;
  }

  if (error) {
    return (
      <div className="rounded-xl border border-red-800 bg-red-950/40 p-4 text-sm text-red-200">
        {error}
      </div>
    );
  }

  if (!data) return null;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-lg font-bold text-white">Fleet Operator Dashboard</h2>
          <p className="text-xs text-amber-300">{data.data_source_label}</p>
        </div>
        <button
          type="button"
          onClick={() => void load()}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-medium text-slate-200 hover:bg-slate-700"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Refresh
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
          <p className="text-xs text-slate-400">Active Cases</p>
          <p className="text-2xl font-bold text-white mt-1">{data.total_active_cases}</p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
          <p className="text-xs text-slate-400">Pending Confirmation</p>
          <p className="text-2xl font-bold text-amber-300 mt-1">{data.pending_confirmation_cases}</p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
          <p className="text-xs text-slate-400">Completed Simulations</p>
          <p className="text-2xl font-bold text-emerald-300 mt-1">{data.completed_simulations}</p>
        </div>
      </div>

      <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-950 text-slate-400 border-b border-slate-800">
            <tr>
              <th className="px-3.5 py-3">Vehicles</th>
              <th className="px-3.5 py-3">E-Way Bill</th>
              <th className="px-3.5 py-3">Location & Reason</th>
              <th className="px-3.5 py-3">Status</th>
              <th className="px-3.5 py-3">Report</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {data.recent_breakdowns.map((item) => (
              <tr key={item.case_id} className="hover:bg-slate-800/40">
                <td className="px-3.5 py-3 font-mono text-white">
                  {item.existing_vehicle_number || '—'}
                  {item.replacement_vehicle_number && (
                    <span className="block text-cyan-300">→ {item.replacement_vehicle_number}</span>
                  )}
                </td>
                <td className="px-3.5 py-3 font-mono text-slate-200">{item.ewb_number || '—'}</td>
                <td className="px-3.5 py-3 text-slate-300">
                  <span className="block">{item.location || '—'}</span>
                  <span className="text-slate-500">{(item.breakdown_reason || '—').replace(/_/g, ' ')}</span>
                </td>
                <td className="px-3.5 py-3">
                  <span className="rounded-full bg-slate-800 px-2.5 py-1 text-[11px] font-medium text-cyan-300">
                    {item.state}
                  </span>
                </td>
                <td className="px-3.5 py-3">
                  {item.report_url ? (
                    <a
                      href={item.report_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 text-cyan-400 hover:underline"
                    >
                      <Download className="h-3.5 w-3.5" /> PDF
                    </a>
                  ) : (
                    <span className="text-slate-500">Pending</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
