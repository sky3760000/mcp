import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { ticketsApi, Ticket } from '../api/client'
import { StatusBadge } from './Dashboard'
import { CheckCircle, XCircle, MessageSquare, ChevronDown } from 'lucide-react'
import RefreshButton from '../components/RefreshButton'

export default function TicketBoard() {
  const qc = useQueryClient()
  const [filter, setFilter] = useState<'all' | 'pending' | 'approved' | 'rejected'>('pending')
  const [comment, setComment] = useState<Record<string, string>>({})
  const [expanded, setExpanded] = useState<string | null>(null)

  const { data: tickets = [], isLoading, isFetching, refetch } = useQuery({
    queryKey: ['tickets', filter],
    queryFn: () => ticketsApi.list(filter),
  })

  const resolve = useMutation({
    mutationFn: ({ id, status, c }: { id: string; status: string; c: string }) =>
      ticketsApi.resolve(id, status, c),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['tickets'] })
      qc.invalidateQueries({ queryKey: ['ticket-stats'] })
    },
  })

  const handleResolve = (ticket: Ticket, status: string) => {
    resolve.mutate({ id: ticket.id, status, c: comment[ticket.id] ?? '' })
  }

  const pending = tickets.filter(t => t.status === 'pending')

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Suggestion Tickets</h1>
        <div className="flex gap-2">
          <RefreshButton onClick={() => refetch()} isFetching={isFetching} />
          {(['pending', 'approved', 'rejected', 'all'] as const).map(f => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium capitalize transition-colors ${
                filter === f ? 'bg-indigo-600 text-white' : 'bg-white border border-gray-200 text-gray-600 hover:bg-gray-50'
              }`}
            >
              {f}
            </button>
          ))}
        </div>
      </div>

      {filter === 'pending' && pending.length > 0 && (
        <div className="flex gap-3">
          <button
            onClick={() => pending.forEach(t => handleResolve(t, 'approved'))}
            className="flex items-center gap-2 bg-green-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-green-700"
          >
            <CheckCircle size={14} /> Approve all ({pending.length})
          </button>
        </div>
      )}

      {isLoading ? (
        <p className="text-gray-400 text-center py-10">Loading…</p>
      ) : tickets.length === 0 ? (
        <p className="text-gray-400 text-center py-10">No tickets.</p>
      ) : (
        <div className="space-y-3">
          {tickets.map(ticket => (
            <div key={ticket.id} className="bg-white rounded-xl border border-gray-200 overflow-hidden">
              {/* Card header */}
              <div className="flex items-center gap-4 px-5 py-4">
                <div className="flex-1 grid grid-cols-3 gap-4 text-sm">
                  <div>
                    <span className="text-xs text-gray-400 block">Raw value</span>
                    <code className="font-mono text-red-600 bg-red-50 px-1.5 py-0.5 rounded text-xs">
                      {ticket.raw_value}
                    </code>
                  </div>
                  <div>
                    <span className="text-xs text-gray-400 block">Suggested</span>
                    <code className="font-mono text-green-700 bg-green-50 px-1.5 py-0.5 rounded text-xs">
                      {ticket.suggested_value}
                    </code>
                  </div>
                  <div>
                    <span className="text-xs text-gray-400 block">Confidence</span>
                    <ConfidenceBar value={ticket.confidence} />
                  </div>
                </div>

                <StatusBadge status={ticket.status} />

                {ticket.status === 'pending' && (
                  <div className="flex items-center gap-2 shrink-0">
                    <button
                      onClick={() => handleResolve(ticket, 'approved')}
                      title="Approve"
                      className="p-1.5 rounded-lg bg-green-50 text-green-600 hover:bg-green-100"
                    >
                      <CheckCircle size={18} />
                    </button>
                    <button
                      onClick={() => handleResolve(ticket, 'rejected')}
                      title="Reject"
                      className="p-1.5 rounded-lg bg-red-50 text-red-500 hover:bg-red-100"
                    >
                      <XCircle size={18} />
                    </button>
                    <button
                      onClick={() => setExpanded(expanded === ticket.id ? null : ticket.id)}
                      title="Comment"
                      className="p-1.5 rounded-lg bg-gray-50 text-gray-500 hover:bg-gray-100"
                    >
                      <MessageSquare size={18} />
                    </button>
                  </div>
                )}

                <Link to={`/tickets/${ticket.id}`} className="text-gray-300 hover:text-gray-500">
                  <ChevronDown size={16} />
                </Link>
              </div>

              {/* Pattern description */}
              {ticket.pattern_description && (
                <div className="px-5 pb-3 text-xs text-gray-500">
                  Pattern: <span className="italic">{ticket.pattern_description}</span>
                </div>
              )}

              {/* Expandable comment box */}
              {expanded === ticket.id && ticket.status === 'pending' && (
                <div className="px-5 pb-4 flex gap-3 border-t border-gray-100 pt-3">
                  <input
                    className="flex-1 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
                    placeholder="Add a comment or guide the agent…"
                    value={comment[ticket.id] ?? ''}
                    onChange={e => setComment(c => ({ ...c, [ticket.id]: e.target.value }))}
                  />
                  <button
                    onClick={() => handleResolve(ticket, 'approved')}
                    className="bg-green-600 text-white px-3 py-2 rounded-lg text-sm hover:bg-green-700"
                  >
                    Approve
                  </button>
                  <button
                    onClick={() => handleResolve(ticket, 'rejected')}
                    className="bg-red-500 text-white px-3 py-2 rounded-lg text-sm hover:bg-red-600"
                  >
                    Reject
                  </button>
                </div>
              )}

              {ticket.human_comment && (
                <div className="px-5 pb-3 text-xs text-gray-500 border-t border-gray-100 pt-2">
                  Comment: <span className="italic">{ticket.human_comment}</span>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function ConfidenceBar({ value }: { value: number }) {
  const pct = Math.round(value * 100)
  const color = pct >= 85 ? 'bg-green-500' : pct >= 60 ? 'bg-amber-400' : 'bg-red-400'
  return (
    <div className="flex items-center gap-2">
      <div className="w-16 h-1.5 bg-gray-100 rounded-full overflow-hidden">
        <div className={`h-full rounded-full ${color}`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs text-gray-600">{pct}%</span>
    </div>
  )
}
