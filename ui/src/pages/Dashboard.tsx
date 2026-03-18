import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { jobsApi, ticketsApi } from '../api/client'
import { CheckCircle, Clock, AlertCircle, Ticket } from 'lucide-react'
import RefreshButton from '../components/RefreshButton'

function StatCard({ label, value, color }: { label: string; value: number | string; color: string }) {
  return (
    <div className={`bg-white rounded-xl border border-gray-200 p-5 flex flex-col gap-1`}>
      <span className="text-xs text-gray-500 uppercase tracking-wide">{label}</span>
      <span className={`text-3xl font-bold ${color}`}>{value}</span>
    </div>
  )
}

export default function Dashboard() {
  const { data: jobs = [], isFetching: fetchingJobs, refetch: refetchJobs } = useQuery({ queryKey: ['jobs'], queryFn: jobsApi.list })
  const { data: stats, isFetching: fetchingStats, refetch: refetchStats } = useQuery({ queryKey: ['ticket-stats'], queryFn: ticketsApi.stats })

  function refresh() { refetchJobs(); refetchStats() }

  const running = jobs.filter(j => j.status === 'running').length
  const done = jobs.filter(j => j.status === 'done').length
  const failed = jobs.filter(j => j.status === 'failed').length
  const recent = jobs.slice(0, 5)

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <RefreshButton onClick={refresh} isFetching={fetchingJobs || fetchingStats} />
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard label="Running" value={running} color="text-blue-600" />
        <StatCard label="Completed" value={done} color="text-green-600" />
        <StatCard label="Failed" value={failed} color="text-red-500" />
        <StatCard label="Pending Tickets" value={stats?.pending ?? '—'} color="text-amber-600" />
      </div>

      {stats?.pending !== undefined && stats.pending > 0 && (
        <Link
          to="/tickets"
          className="flex items-center gap-3 bg-amber-50 border border-amber-200 rounded-xl px-5 py-4 text-amber-800 hover:bg-amber-100 transition-colors"
        >
          <Ticket size={20} className="text-amber-500" />
          <span className="font-medium">{stats.pending} suggestion tickets need your review</span>
          <span className="ml-auto text-sm underline">Review now →</span>
        </Link>
      )}

      <div className="bg-white rounded-xl border border-gray-200">
        <div className="px-5 py-4 border-b border-gray-100 font-semibold text-gray-700">
          Recent Jobs
        </div>
        {recent.length === 0 ? (
          <p className="px-5 py-8 text-gray-400 text-sm text-center">No jobs yet. Start one from the Jobs page.</p>
        ) : (
          <table className="w-full text-sm">
            <thead className="bg-gray-50 text-xs text-gray-500 uppercase">
              <tr>
                <th className="px-5 py-2 text-left">File</th>
                <th className="px-5 py-2 text-left">Mode</th>
                <th className="px-5 py-2 text-left">Status</th>
                <th className="px-5 py-2 text-left">Progress</th>
                <th className="px-5 py-2 text-left">Tickets</th>
              </tr>
            </thead>
            <tbody>
              {recent.map(job => (
                <tr key={job.id} className="border-t border-gray-100 hover:bg-gray-50">
                  <td className="px-5 py-3 max-w-xs truncate">
                    <Link to={`/jobs/${job.id}`} className="text-indigo-600 hover:underline">
                      {job.file_path.split('/').pop()}
                    </Link>
                  </td>
                  <td className="px-5 py-3 capitalize">{job.mode}</td>
                  <td className="px-5 py-3">
                    <StatusBadge status={job.status} />
                  </td>
                  <td className="px-5 py-3 w-32">
                    <ProgressBar value={job.processed_chunks} total={job.total_chunks ?? 1} />
                  </td>
                  <td className="px-5 py-3">{job.tickets_created}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}

export function StatusBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    running: 'bg-blue-100 text-blue-700',
    done: 'bg-green-100 text-green-700',
    failed: 'bg-red-100 text-red-700',
    queued: 'bg-gray-100 text-gray-600',
    pending: 'bg-amber-100 text-amber-700',
    approved: 'bg-green-100 text-green-700',
    rejected: 'bg-red-100 text-red-700',
  }
  return (
    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${map[status] ?? 'bg-gray-100 text-gray-600'}`}>
      {status}
    </span>
  )
}

export function ProgressBar({ value, total }: { value: number; total: number }) {
  const pct = total > 0 ? Math.min(100, Math.round((value / total) * 100)) : 0
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-1.5 bg-gray-200 rounded-full overflow-hidden">
        <div className="h-full bg-indigo-500 rounded-full transition-all" style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs text-gray-400">{pct}%</span>
    </div>
  )
}
