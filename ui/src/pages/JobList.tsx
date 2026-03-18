import { useRef, useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { jobsApi } from '../api/client'
import { StatusBadge, ProgressBar } from './Dashboard'
import { Plus, Upload, X, FileText, AlertCircle, StopCircle } from 'lucide-react'
import RefreshButton from '../components/RefreshButton'

const ACCEPTED = '.csv,.tsv,.txt,.xlsx,.xls,.ods,.json,.xml'

type Step = 'idle' | 'uploading' | 'ready' | 'error'

export default function JobList() {
  const qc = useQueryClient()
  const fileRef = useRef<HTMLInputElement>(null)

  const [showForm, setShowForm] = useState(false)
  const [step, setStep] = useState<Step>('idle')
  const [uploadPct, setUploadPct] = useState(0)
  const [uploadError, setUploadError] = useState('')
  const [uploadedPath, setUploadedPath] = useState('')
  const [fileName, setFileName] = useState('')
  const [fileSize, setFileSize] = useState(0)
  const [mode, setMode] = useState<'batch' | 'stream'>('batch')

  const { data: jobs = [], isLoading, isFetching, refetch } = useQuery({
    queryKey: ['jobs'],
    queryFn: jobsApi.list,
  })

  // ── Upload mutation ──────────────────────────────────────────────────────
  const upload = useMutation({
    mutationFn: (file: File) =>
      jobsApi.upload(file, (pct) => setUploadPct(pct)),
    onMutate: () => {
      setStep('uploading')
      setUploadPct(0)
      setUploadError('')
    },
    onSuccess: (data) => {
      setUploadedPath(data.file_path)
      setFileSize(data.size_bytes)
      setStep('ready')
    },
    onError: (err: any) => {
      setUploadError(err?.response?.data?.detail ?? 'Upload failed')
      setStep('error')
    },
  })

  // ── Start job mutation ───────────────────────────────────────────────────
  const startJob = useMutation({
    mutationFn: () => jobsApi.start(uploadedPath, mode),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['jobs'] })
      resetForm()
    },
    onError: (err: any) => {
      setUploadError(err?.response?.data?.detail ?? 'Failed to start job')
      setStep('error')
    },
  })

  // ── Cancel running job ───────────────────────────────────────────────────
  const cancelJob = useMutation({
    mutationFn: (id: string) => jobsApi.cancel(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['jobs'] }),
  })

  function resetForm() {
    setStep('idle')
    setUploadPct(0)
    setUploadError('')
    setUploadedPath('')
    setFileName('')
    setFileSize(0)
    setMode('batch')
    setShowForm(false)
    if (fileRef.current) fileRef.current.value = ''
  }

  function onFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    if (!file) return
    setFileName(file.name)
    upload.mutate(file)
  }

  const formatBytes = (b: number) =>
    b < 1024 * 1024 ? `${(b / 1024).toFixed(1)} KB` : `${(b / (1024 * 1024)).toFixed(1)} MB`

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Jobs</h1>
        <div className="flex gap-2">
        <RefreshButton onClick={() => refetch()} isFetching={isFetching} />
        <button
          onClick={() => { setShowForm(!showForm); if (showForm) resetForm() }}
          className="flex items-center gap-2 bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700"
        >
          {showForm ? <X size={16} /> : <Plus size={16} />}
          {showForm ? 'Cancel' : 'New Job'}
        </button>
        </div>
      </div>

      {/* ── New job panel ─────────────────────────────────────────────── */}
      {showForm && (
        <div className="bg-white border border-gray-200 rounded-xl p-6 space-y-5">
          <h2 className="font-semibold text-gray-800">New processing job</h2>

          {/* Step 1 — file picker */}
          {step === 'idle' && (
            <label className="flex flex-col items-center justify-center border-2 border-dashed border-gray-300 rounded-xl p-10 cursor-pointer hover:border-indigo-400 hover:bg-indigo-50 transition-colors group">
              <Upload size={32} className="text-gray-300 group-hover:text-indigo-400 mb-3" />
              <span className="text-sm font-medium text-gray-600 group-hover:text-indigo-600">
                Click to select a file
              </span>
              <span className="text-xs text-gray-400 mt-1">CSV, TSV, XLSX, ODS, JSON, XML</span>
              <input
                ref={fileRef}
                type="file"
                accept={ACCEPTED}
                className="hidden"
                onChange={onFileChange}
              />
            </label>
          )}

          {/* Step 2 — uploading */}
          {step === 'uploading' && (
            <div className="space-y-3">
              <div className="flex items-center gap-3 text-sm text-gray-700">
                <FileText size={16} className="text-indigo-500 shrink-0" />
                <span className="truncate">{fileName}</span>
              </div>
              <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                <div
                  className="h-full bg-indigo-500 rounded-full transition-all duration-200"
                  style={{ width: `${uploadPct}%` }}
                />
              </div>
              <div className="flex justify-between text-xs text-gray-400">
                <span>Uploading…</span>
                <span>{uploadPct}%</span>
              </div>
            </div>
          )}

          {/* Step 3 — ready to start */}
          {step === 'ready' && (
            <div className="space-y-4">
              <div className="flex items-center gap-3 bg-green-50 border border-green-200 rounded-lg px-4 py-3">
                <FileText size={18} className="text-green-600 shrink-0" />
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-green-800 truncate">{fileName}</p>
                  <p className="text-xs text-green-600">{formatBytes(fileSize)} — ready to process</p>
                </div>
                <button
                  onClick={() => { setStep('idle'); if (fileRef.current) fileRef.current.value = '' }}
                  className="text-green-400 hover:text-green-600 shrink-0"
                  title="Change file"
                >
                  <X size={16} />
                </button>
              </div>

              <div className="flex items-center gap-4">
                <label className="text-sm font-medium text-gray-700">Processing mode</label>
                <div className="flex gap-2">
                  {(['batch', 'stream'] as const).map(m => (
                    <button
                      key={m}
                      onClick={() => setMode(m)}
                      className={`px-4 py-1.5 rounded-lg text-sm font-medium capitalize transition-colors ${
                        mode === m
                          ? 'bg-indigo-600 text-white'
                          : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                      }`}
                    >
                      {m}
                    </button>
                  ))}
                </div>
                <span className="text-xs text-gray-400">
                  {mode === 'batch' ? 'Processes all chunks then writes output' : 'Streams results chunk-by-chunk with live progress'}
                </span>
              </div>

              <div className="flex gap-3 pt-1">
                <button
                  onClick={() => startJob.mutate()}
                  disabled={startJob.isPending}
                  className="flex items-center gap-2 bg-indigo-600 text-white px-5 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-40"
                >
                  <Upload size={14} />
                  {startJob.isPending ? 'Starting…' : `Start ${mode} job`}
                </button>
                <button
                  onClick={resetForm}
                  className="px-4 py-2 rounded-lg text-sm text-gray-500 hover:bg-gray-100"
                >
                  Cancel
                </button>
              </div>
            </div>
          )}

          {/* Error state */}
          {step === 'error' && (
            <div className="flex items-start gap-3 bg-red-50 border border-red-200 rounded-lg px-4 py-3">
              <AlertCircle size={18} className="text-red-500 shrink-0 mt-0.5" />
              <div className="flex-1">
                <p className="text-sm font-medium text-red-700">Error</p>
                <p className="text-xs text-red-600 mt-0.5">{uploadError}</p>
              </div>
              <button onClick={() => setStep('idle')} className="text-red-400 hover:text-red-600">
                <X size={16} />
              </button>
            </div>
          )}
        </div>
      )}

      {/* ── Job table ──────────────────────────────────────────────────── */}
      <div className="bg-white rounded-xl border border-gray-200">
        {isLoading ? (
          <p className="px-5 py-8 text-center text-gray-400">Loading…</p>
        ) : jobs.length === 0 ? (
          <p className="px-5 py-8 text-center text-gray-400">No jobs yet — start one above.</p>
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
                <th className="px-5 py-3" />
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
                  <td className="px-5 py-3">
                    {(job.status === 'running' || job.status === 'queued') && (
                      <button
                        onClick={() => cancelJob.mutate(job.id)}
                        title="Cancel job"
                        className="flex items-center gap-1 text-xs text-red-500 hover:text-red-700 hover:bg-red-50 px-2 py-1 rounded-lg"
                      >
                        <StopCircle size={13} /> Cancel
                      </button>
                    )}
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
