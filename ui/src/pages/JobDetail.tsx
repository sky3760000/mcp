import { useParams, Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { jobsApi } from '../api/client'
import { StatusBadge, ProgressBar } from './Dashboard'
import { useSSE } from '../hooks/useSSE'
import { ArrowLeft, Download } from 'lucide-react'

export default function JobDetail() {
  const { id } = useParams<{ id: string }>()
  const { data: job, refetch } = useQuery({
    queryKey: ['job', id], queryFn: () => jobsApi.get(id!), refetchInterval: 3000,
  })

  const isStreaming = job?.mode === 'stream' && job?.status === 'running'
  const { event } = useSSE(isStreaming ? id! : null)

  if (!job) return <p className="text-gray-400">Loading…</p>

  const displayPct = event
    ? event.pct
    : job.total_chunks
    ? Math.round((job.processed_chunks / job.total_chunks) * 100)
    : 0

  return (
    <div className="space-y-5 max-w-3xl">
      <div className="flex items-center gap-3">
        <Link to="/jobs" className="text-gray-400 hover:text-gray-600"><ArrowLeft size={18} /></Link>
        <h1 className="text-xl font-bold text-gray-900 truncate">
          {job.file_path.split('/').pop()}
        </h1>
        <StatusBadge status={job.status} />
      </div>

      <div className="bg-white rounded-xl border border-gray-200 p-5 space-y-4">
        <div className="grid grid-cols-2 gap-4 text-sm">
          <Info label="Job ID" value={job.id} />
          <Info label="Mode" value={job.mode} />
          <Info label="File" value={job.file_path} />
          <Info label="Started" value={new Date(job.created_at).toLocaleString()} />
          {job.completed_at && <Info label="Completed" value={new Date(job.completed_at).toLocaleString()} />}
          {job.error_message && <Info label="Error" value={job.error_message} valueClass="text-red-500" />}
        </div>

        <div>
          <div className="flex justify-between text-sm text-gray-500 mb-1">
            <span>Progress — {event ? event.chunk : job.processed_chunks} / {event ? event.total : (job.total_chunks ?? '?')} chunks</span>
            <span>{displayPct}%</span>
          </div>
          <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-indigo-500 rounded-full transition-all duration-300"
              style={{ width: `${displayPct}%` }}
            />
          </div>
        </div>

        <div className="grid grid-cols-3 gap-3 text-center">
          <Stat label="Rows processed" value={(event?.rows ?? job.processed_rows).toLocaleString()} />
          <Stat label="Chunks done" value={event?.chunk ?? job.processed_chunks} />
          <Stat label="Tickets created" value={event?.tickets ?? job.tickets_created} />
        </div>
      </div>

      {job.output_path && (
        <div className="bg-green-50 border border-green-200 rounded-xl p-4 flex items-center gap-3">
          <Download size={18} className="text-green-600" />
          <span className="text-green-800 font-medium">Output ready:</span>
          <code className="text-sm text-green-700">{job.output_path}</code>
        </div>
      )}

      {job.tickets_created > 0 && (
        <Link
          to={`/tickets?job_id=${id}`}
          className="block bg-amber-50 border border-amber-200 rounded-xl px-5 py-3 text-amber-800 hover:bg-amber-100 text-sm font-medium"
        >
          {job.tickets_created} suggestion tickets were created → Review them
        </Link>
      )}
    </div>
  )
}

function Info({ label, value, valueClass = '' }: { label: string; value: string; valueClass?: string }) {
  return (
    <div>
      <div className="text-xs text-gray-400 uppercase tracking-wide">{label}</div>
      <div className={`text-sm font-medium truncate ${valueClass}`}>{value}</div>
    </div>
  )
}

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="bg-gray-50 rounded-lg py-3">
      <div className="text-lg font-bold text-indigo-700">{value}</div>
      <div className="text-xs text-gray-400">{label}</div>
    </div>
  )
}
