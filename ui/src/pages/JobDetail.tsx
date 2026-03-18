import { useParams, Link, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { jobsApi } from '../api/client'
import { StatusBadge, ProgressBar } from './Dashboard'
import { useSSE } from '../hooks/useSSE'
import { ArrowLeft, Download, StopCircle } from 'lucide-react'
import RefreshButton from '../components/RefreshButton'

export default function JobDetail() {
  const { id } = useParams<{ id: string }>()
  const qc = useQueryClient()
  const navigate = useNavigate()

  const { data: job, refetch, isFetching } = useQuery({
    queryKey: ['job', id],
    queryFn: () => jobsApi.get(id!),
  })

  const isStreaming = job?.mode === 'stream' && job?.status === 'running'
  const { event } = useSSE(isStreaming ? id! : null)

  const cancelJob = useMutation({
    mutationFn: () => jobsApi.cancel(id!),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['job', id] })
      qc.invalidateQueries({ queryKey: ['jobs'] })
      refetch()
    },
  })

  if (!job) return <p className="text-gray-400">Loading…</p>

  const canCancel = job.status === 'running' || job.status === 'queued'

  const displayPct = event
    ? event.pct
    : job.total_chunks
    ? Math.round((job.processed_chunks / job.total_chunks) * 100)
    : 0

  const displayChunk = event?.chunk ?? job.processed_chunks
  const displayTotal = event?.total ?? job.total_chunks ?? '?'
  const displayRows  = event?.rows  ?? job.processed_rows
  const displayTickets = event?.tickets ?? job.tickets_created

  return (
    <div className="space-y-5 max-w-3xl">
      {/* Header */}
      <div className="flex items-center gap-3">
        <Link to="/jobs" className="text-gray-400 hover:text-gray-600">
          <ArrowLeft size={18} />
        </Link>
        <h1 className="text-xl font-bold text-gray-900 truncate flex-1">
          {job.file_path.split('/').pop()}
        </h1>
        <StatusBadge status={job.status} />
        <RefreshButton onClick={() => refetch()} isFetching={isFetching} />
        {canCancel && (
          <button
            onClick={() => cancelJob.mutate()}
            disabled={cancelJob.isPending}
            className="flex items-center gap-1.5 bg-red-50 border border-red-200 text-red-600 hover:bg-red-100 px-3 py-1.5 rounded-lg text-sm font-medium disabled:opacity-40 transition-colors"
          >
            <StopCircle size={15} />
            {cancelJob.isPending ? 'Cancelling…' : 'Cancel job'}
          </button>
        )}
      </div>

      {/* Job details */}
      <div className="bg-white rounded-xl border border-gray-200 p-5 space-y-5">
        <div className="grid grid-cols-2 gap-4 text-sm">
          <Info label="Job ID" value={job.id} />
          <Info label="Mode" value={job.mode} />
          <Info label="File" value={job.file_path.split('/').pop() ?? job.file_path} />
          <Info label="Started" value={new Date(job.created_at).toLocaleString()} />
          {job.completed_at && (
            <Info label="Completed" value={new Date(job.completed_at).toLocaleString()} />
          )}
          {job.error_message && (
            <Info label="Error" value={job.error_message} valueClass="text-red-500" />
          )}
        </div>

        {/* Progress bar */}
        {job.status !== 'cancelled' && (
          <div>
            <div className="flex justify-between text-sm text-gray-500 mb-1">
              <span>
                {displayChunk} / {displayTotal} chunks
                {job.status === 'running' && (
                  <span className="ml-2 text-xs text-indigo-500 animate-pulse">● processing</span>
                )}
              </span>
              <span>{displayPct}%</span>
            </div>
            <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
              <div
                className={`h-full rounded-full transition-all duration-300 ${
                  job.status === 'failed' ? 'bg-red-400' : 'bg-indigo-500'
                }`}
                style={{ width: `${displayPct}%` }}
              />
            </div>
          </div>
        )}

        {/* Cancelled banner */}
        {job.status === 'cancelled' && (
          <div className="bg-gray-50 border border-gray-200 rounded-lg px-4 py-3 text-sm text-gray-600">
            Job was cancelled after processing {job.processed_chunks} of {job.total_chunks ?? '?'} chunks
            ({job.processed_rows.toLocaleString()} rows).
          </div>
        )}

        {/* Stats row */}
        <div className="grid grid-cols-3 gap-3 text-center">
          <Stat label="Rows processed" value={displayRows.toLocaleString()} />
          <Stat label="Chunks done" value={displayChunk} />
          <Stat label="Tickets created" value={displayTickets} />
        </div>
      </div>

      {/* Output ready */}
      {job.output_path && (
        <div className="bg-green-50 border border-green-200 rounded-xl p-4 flex items-center gap-3">
          <Download size={18} className="text-green-600" />
          <span className="text-green-800 font-medium text-sm">Output ready:</span>
          <code className="text-sm text-green-700 flex-1 truncate">{job.output_path}</code>
        </div>
      )}

      {/* Ticket link */}
      {displayTickets > 0 && (
        <Link
          to="/tickets?status=pending"
          className="block bg-amber-50 border border-amber-200 rounded-xl px-5 py-3 text-amber-800 hover:bg-amber-100 text-sm font-medium"
        >
          {displayTickets} suggestion ticket{displayTickets !== 1 ? 's' : ''} created → Review them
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
