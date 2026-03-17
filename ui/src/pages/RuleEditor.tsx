import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { rulesApi, Rule } from '../api/client'
import { Plus } from 'lucide-react'

const STRATEGIES = ['flag', 'fill_default', 'fill_mean', 'fill_mode', 'transform', 'skip_row']
const ERROR_TYPES = ['missing', 'type_error', 'format_error', 'range_error', 'suspicious']

const blank = { field_pattern: '', error_type: 'missing', strategy: 'flag', transform_expr: '', default_value: '', example_raw: '', example_fixed: '' }

export default function RuleEditor() {
  const qc = useQueryClient()
  const { data: rules = [] } = useQuery({ queryKey: ['rules'], queryFn: rulesApi.list })
  const [form, setForm] = useState(blank)
  const [showForm, setShowForm] = useState(false)

  const create = useMutation({
    mutationFn: () => rulesApi.create(form as any),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['rules'] }); setForm(blank); setShowForm(false) },
  })

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Validation Rules</h1>
        <button
          onClick={() => setShowForm(!showForm)}
          className="flex items-center gap-2 bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700"
        >
          <Plus size={16} /> Add Rule
        </button>
      </div>

      {showForm && (
        <div className="bg-white border border-gray-200 rounded-xl p-5 space-y-4">
          <h2 className="font-semibold">New rule</h2>
          <div className="grid grid-cols-2 gap-3 text-sm">
            <Field label="Field pattern (regex)" value={form.field_pattern} onChange={v => setForm(f => ({ ...f, field_pattern: v }))} placeholder=".*email.*" />
            <SelectField label="Error type" value={form.error_type} options={ERROR_TYPES} onChange={v => setForm(f => ({ ...f, error_type: v }))} />
            <SelectField label="Strategy" value={form.strategy} options={STRATEGIES} onChange={v => setForm(f => ({ ...f, strategy: v }))} />
            <Field label="Default value" value={form.default_value} onChange={v => setForm(f => ({ ...f, default_value: v }))} placeholder="UNKNOWN" />
            <Field label="Transform expr" value={form.transform_expr} onChange={v => setForm(f => ({ ...f, transform_expr: v }))} placeholder="str(float(v.replace(',','')))" />
            <Field label="Example raw" value={form.example_raw} onChange={v => setForm(f => ({ ...f, example_raw: v }))} placeholder="1,500" />
            <Field label="Example fixed" value={form.example_fixed} onChange={v => setForm(f => ({ ...f, example_fixed: v }))} placeholder="1500.0" />
          </div>
          <div className="flex gap-3 pt-1">
            <button
              onClick={() => create.mutate()}
              disabled={!form.field_pattern || create.isPending}
              className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-40"
            >
              {create.isPending ? 'Saving…' : 'Save rule'}
            </button>
            <button onClick={() => setShowForm(false)} className="text-gray-500 text-sm">Cancel</button>
          </div>
        </div>
      )}

      <div className="bg-white rounded-xl border border-gray-200 overflow-auto">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-xs text-gray-500 uppercase">
            <tr>
              <th className="px-4 py-3 text-left">Field pattern</th>
              <th className="px-4 py-3 text-left">Error type</th>
              <th className="px-4 py-3 text-left">Strategy</th>
              <th className="px-4 py-3 text-left">Transform / Default</th>
              <th className="px-4 py-3 text-left">Example</th>
            </tr>
          </thead>
          <tbody>
            {rules.map(r => (
              <tr key={r.id} className="border-t border-gray-100 hover:bg-gray-50">
                <td className="px-4 py-3 font-mono text-xs text-gray-700">{r.field_pattern}</td>
                <td className="px-4 py-3"><span className="bg-orange-50 text-orange-700 px-1.5 py-0.5 rounded text-xs">{r.error_type}</span></td>
                <td className="px-4 py-3"><span className="bg-indigo-50 text-indigo-700 px-1.5 py-0.5 rounded text-xs">{r.strategy}</span></td>
                <td className="px-4 py-3 font-mono text-xs text-gray-500 max-w-xs truncate">
                  {r.transform_expr || r.default_value || '—'}
                </td>
                <td className="px-4 py-3 text-xs text-gray-400">
                  {r.example_raw && <><code className="bg-red-50 text-red-600 px-1 rounded">{r.example_raw}</code> → <code className="bg-green-50 text-green-700 px-1 rounded">{r.example_fixed}</code></>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function Field({ label, value, onChange, placeholder }: { label: string; value: string; onChange: (v: string) => void; placeholder?: string }) {
  return (
    <div>
      <label className="block text-xs text-gray-500 mb-1">{label}</label>
      <input
        className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
        value={value} onChange={e => onChange(e.target.value)} placeholder={placeholder}
      />
    </div>
  )
}

function SelectField({ label, value, options, onChange }: { label: string; value: string; options: string[]; onChange: (v: string) => void }) {
  return (
    <div>
      <label className="block text-xs text-gray-500 mb-1">{label}</label>
      <select className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm" value={value} onChange={e => onChange(e.target.value)}>
        {options.map(o => <option key={o} value={o}>{o}</option>)}
      </select>
    </div>
  )
}
