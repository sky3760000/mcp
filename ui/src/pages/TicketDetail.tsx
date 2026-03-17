import { useState } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { ticketsApi } from '../api/client'
import { StatusBadge } from './Dashboard'
import { ArrowLeft, CheckCircle, XCircle } from 'lucide-react'

export default function TicketDetail() {
  const { id } = useParams<{ id: string }>()
  const qc = useQueryClient()
  const navigate = useNavigate()
  const [comment, setComment] = useState('')

  const { data: ticket } = useQuery({
    queryKey: ['ticket', id],
    queryFn: () => ticketsApi.get(id!),
  })

  const resolve = useMutation({
    mutationFn: (status: string) => ticketsApi.resolve(id!, status, comment),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['tickets'] })
      qc.invalidateQueries({ queryKey: ['ticket-stats'] })
      navigate('/tickets')
    },
  })

  if (!ticket) return <p className="text-gray-400">Loading…</p>

  return (
    <div className="max-w-2xl space-y-5">
      <div className="flex items-center gap-3">
        <Link to="/tickets" className="text-gray-400 hover:text-gray-600"><ArrowLeft size={18} /></Link>
        <h1 className="text-xl font-bold text-gray-900">Ticket Review</h1>
        <StatusBadge status={ticket.status} />
      </div>

      <div className="bg-white rounded-xl border border-gray-200 p-6 space-y-5">

        {/* Raw vs Suggested */}
        <div className="grid grid-cols-2 gap-4">
          <div className="bg-red-50 rounded-xl p-4">
            <div className="text-xs text-red-400 uppercase tracking-wide mb-2">Raw value (problem)</div>
            <code className="text-lg font-mono text-red-700 break-all">{ticket.raw_value}</code>
          </div>
          <div className="bg-green-50 rounded-xl p-4">
            <div className="text-xs text-green-500 uppercase tracking-wide mb-2">Suggested fix</div>
            <code className="text-lg font-mono text-green-700 break-all">{ticket.suggested_value}</code>
          </div>
        </div>

        {/* Pattern info */}
        <div className="space-y-2 text-sm">
          <Row label="Pattern detected" value={ticket.pattern_description} />
          <Row label="Confidence" value={`${Math.round(ticket.confidence * 100)}%`} />
          <Row label="Job ID" value={ticket.job_id} />
          <Row label="Created" value={new Date(ticket.created_at).toLocaleString()} />
          {ticket.resolved_at && <Row label="Resolved" value={new Date(ticket.resolved_at).toLocaleString()} />}
        </div>

        {ticket.human_comment && (
          <div className="bg-gray-50 rounded-lg p-3 text-sm text-gray-700 italic">
            "{ticket.human_comment}"
          </div>
        )}

        {/* Action area */}
        {ticket.status === 'pending' && (
          <div className="border-t border-gray-100 pt-5 space-y-3">
            <p className="text-sm text-gray-600 font-medium">
              Approving this will create a pattern rule — future occurrences of
              <code className="mx-1 font-mono bg-gray-100 px-1 rounded">{ticket.raw_value}</code>
              will automatically be fixed to
              <code className="mx-1 font-mono bg-gray-100 px-1 rounded">{ticket.suggested_value}</code>.
            </p>
            <textarea
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400 resize-none"
              rows={2}
              placeholder="Optional: add a comment or guide the agent on how to handle this pattern…"
              value={comment}
              onChange={e => setComment(e.target.value)}
            />
            <div className="flex gap-3">
              <button
                onClick={() => resolve.mutate('approved')}
                disabled={resolve.isPending}
                className="flex items-center gap-2 bg-green-600 text-white px-5 py-2 rounded-lg text-sm font-medium hover:bg-green-700 disabled:opacity-40"
              >
                <CheckCircle size={16} /> Approve & create pattern
              </button>
              <button
                onClick={() => resolve.mutate('rejected')}
                disabled={resolve.isPending}
                className="flex items-center gap-2 bg-red-500 text-white px-5 py-2 rounded-lg text-sm font-medium hover:bg-red-600 disabled:opacity-40"
              >
                <XCircle size={16} /> Reject
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex gap-3">
      <span className="text-gray-400 w-36 shrink-0">{label}</span>
      <span className="text-gray-800">{value}</span>
    </div>
  )
}
