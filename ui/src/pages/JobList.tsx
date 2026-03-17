import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { jobsApi } from '../api/client'
import { StatusBadge, ProgressBar } from './Dashboard'
import { Plus, Upload } from 'lucide-react'

export default function JobList() {
  const qc = useQueryClient()
  const { data: jobs = [], isLoading } = useQuery({
    queryKey: ['jobs'], queryFn: jobsApi.list, refetchInterval: 3000,
  })

  const [filePath, setFilePath] = useState('')
  const [mode, setMode] = useState<'batch' | 'stream'>('batch')
  const [showForm, setShowForm] = useState(false)

  const create = useMutation({
    mutationFn: () => jobsApi.create(filePath, mode),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['jobs'] })
      setFilePath('')
      setShowForm(false)
    },
  })

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Jobs</h1>
        <button
          onClick={() => setShowForm(!showForm)}
          className="flex items-center gap-2 bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700"
        >
          <Plus size={16} /> New Job
        </button>
      </div>

      {showForm && (
        <div className="bg-white border border-gray-200 rounded-xl p-5 space-y-4">
          <h2 className="font-semibold text-gray-800">Start new job</h2>
          <div className="flex gap-3">
            <input
              className="flex-1 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
              placeholder="Absolute file path (e.g. /data/employees.xlsx)"
              value={filePath}
              onChange={e => setFilePath(e.target.value)}
            />
            <select
              className="border border-gray-300 rounded-lg px-3 py-2 text-sm"
              value={mode}
              onChange={e => setMode(e.target.value as 'batch' | 'stream')}
            >
              <option value="batch">Batch</option>
              <option value="stream">Stream</option>
            </select>
            <button
              onClick={() => create.mutate()}
              disabled={!filePath || create.isPending}
              className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-40"
            >
              {create.isPending ? 'Starting…' : 'Start'}
            </button>
          </div>
          {create.isError && (
            <p className="text-red-500 text-sm">{(create.error as any)?.response?.data?.detail ?? 'Error'}</p>
          )}
        </div>
      )}

      <div className="bg-white rounded-xl border border-gray-200">
        {isLoading ? (
          <p className="px-5 py-8 text-center text-gray-400">Loading…</p>
        ) : jobs.length === 0 ? (
          <p className="px-5 py-8 text-center text-gray-400">No jobs yet.</p>
        ) : (
          <table className="w-full text-sm">
            <thead className="bg-gray-50 text-xs text-gray-500 uppercase">
              <tr>
                <th className="px-5 py-3 text-left">File</th>
                <th className="px-5 py-3 text-left">Mode</th>
                <th className="px-5 py-3 text-left">Status</th>
                <th className="px-5 py-3 text-left">Progress</th>
                <th className="px-5 py-3 text-left">Rows</th>
                <th className="px-5 py-3 text-left">Tickets</th>
                <th className="px-5 py-3 text-left">Started</th>
              </tr>
            </thead>
            <tbody>
              {jobs.map(job => (
                <tr key={job.id} className="border-t border-gray-100 hover:bg-gray-50">
                  <td className="px-5 py-3 max-w-xs">
                    <Link to={`/jobs/${job.id}`} className="text-indigo-600 hover:underline truncate block max-w-xs">
                      {job.file_path.split('/').pop()}
                    </Link>
                    <span className="text-xs text-gray-400">{job.id.slice(0, 8)}</span>
                  </td>
                  <td className="px-5 py-3 capitalize">{job.mode}</td>
                  <td className="px-5 py-3"><StatusBadge status={job.status} /></td>
                  <td className="px-5 py-3 w-32">
                    <ProgressBar value={job.processed_chunks} total={job.total_chunks ?? 1} />
                  </td>
                  <td className="px-5 py-3">{job.processed_rows.toLocaleString()}</td>
                  <td className="px-5 py-3">{job.tickets_created}</td>
                  <td className="px-5 py-3 text-gray-400 text-xs">
                    {new Date(job.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
