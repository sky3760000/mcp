import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { templatesApi, Template } from '../api/client'
import { StatusBadge } from './Dashboard'
import { CheckCircle, ChevronDown, ChevronUp, Trash2 } from 'lucide-react'

export default function TemplateManager() {
  const qc = useQueryClient()
  const [tab, setTab] = useState<'approved' | 'pending'>('approved')
  const [expanded, setExpanded] = useState<string | null>(null)

  const { data: templates = [] } = useQuery({
    queryKey: ['templates', tab], queryFn: () => templatesApi.list(tab),
  })

  const approve = useMutation({
    mutationFn: (id: string) => templatesApi.approve(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['templates'] }),
  })

  const remove = useMutation({
    mutationFn: (id: string) => templatesApi.delete(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['templates'] }),
  })

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Templates</h1>
        <div className="flex gap-2">
          {(['approved', 'pending'] as const).map(t => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium capitalize ${
                tab === t ? 'bg-indigo-600 text-white' : 'bg-white border border-gray-200 text-gray-600 hover:bg-gray-50'
              }`}
            >
              {t}
            </button>
          ))}
        </div>
      </div>

      <div className="space-y-3">
        {templates.length === 0 && <p className="text-gray-400 text-center py-8">No {tab} templates.</p>}
        {templates.map(t => {
          const schema = t.schema ?? (t.schema_json ? JSON.parse(t.schema_json) : {})
          return (
            <div key={t.id} className="bg-white rounded-xl border border-gray-200 overflow-hidden">
              <div
                className="flex items-center gap-4 px-5 py-4 cursor-pointer hover:bg-gray-50"
                onClick={() => setExpanded(expanded === t.id ? null : t.id)}
              >
                <div className="flex-1 min-w-0">
                  <div className="font-semibold text-gray-800">{t.name}</div>
                  {t.description && (
                    <div className="text-xs text-gray-500 mt-0.5 truncate">{t.description}</div>
                  )}
                  <div className="text-xs text-gray-400 mt-0.5">
                    {Object.keys(schema).length} columns
                  </div>
                </div>
                <StatusBadge status={t.status} />
                {t.status === 'pending' && (
                  <button
                    onClick={e => { e.stopPropagation(); approve.mutate(t.id) }}
                    className="flex items-center gap-1.5 bg-green-600 text-white px-3 py-1.5 rounded-lg text-xs font-medium hover:bg-green-700"
                  >
                    <CheckCircle size={12} /> Approve
                  </button>
                )}
                <button
                  onClick={e => { e.stopPropagation(); remove.mutate(t.id) }}
                  disabled={remove.isPending}
                  className="p-1.5 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg disabled:opacity-40"
                  title="Delete template"
                >
                  <Trash2 size={14} />
                </button>
                {expanded === t.id ? <ChevronUp size={16} className="text-gray-400" /> : <ChevronDown size={16} className="text-gray-400" />}
              </div>

              {expanded === t.id && (
                <div className="border-t border-gray-100 px-5 py-4">
                  <table className="w-full text-sm">
                    <thead className="text-xs text-gray-400 uppercase">
                      <tr>
                        <th className="text-left pb-2">Column</th>
                        <th className="text-left pb-2">Description</th>
                        <th className="text-left pb-2">Required</th>
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries(schema).map(([col, spec]: [string, any]) => (
                        <tr key={col} className="border-t border-gray-50">
                          <td className="py-1.5 font-mono text-xs text-gray-700">{col}</td>
                          <td className="py-1.5 text-gray-500 text-xs">{spec.description ?? spec.type ?? '—'}</td>
                          <td className="py-1.5 text-xs">{spec.required ? '✓' : '—'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
