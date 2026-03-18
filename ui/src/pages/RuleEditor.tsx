import { useState, useRef, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { rulesApi, chatApi, Rule, ChatResponse } from '../api/client'
import { Plus, Trash2, Pencil, Send, Bot, User, X, Check } from 'lucide-react'

const ERROR_TYPES = ['missing', 'type_error', 'format_error', 'range_error', 'suspicious']

const blankForm = {
  field_pattern: '',
  error_type: 'format_error',
  description: '',
  example_raw: '',
  example_fixed: '',
}

interface ChatMsg {
  role: 'user' | 'assistant'
  text: string
  action?: string
}

export default function RuleEditor() {
  const qc = useQueryClient()
  const [tab, setTab] = useState<'rules' | 'chat'>('rules')
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState(blankForm)
  const [editingId, setEditingId] = useState<number | null>(null)
  const [editForm, setEditForm] = useState<Partial<typeof blankForm>>({})

  const { data: rules = [] } = useQuery({ queryKey: ['rules'], queryFn: rulesApi.list })

  const create = useMutation({
    mutationFn: () => rulesApi.create(form),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['rules'] })
      setForm(blankForm)
      setShowForm(false)
    },
  })

  const update = useMutation({
    mutationFn: ({ id, patch }: { id: number; patch: any }) => rulesApi.update(id, patch),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['rules'] })
      setEditingId(null)
    },
  })

  const remove = useMutation({
    mutationFn: (id: number) => rulesApi.delete(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['rules'] }),
  })

  function startEdit(rule: Rule) {
    setEditingId(rule.id)
    setEditForm({
      description: rule.description,
      example_raw: rule.example_raw ?? '',
      example_fixed: rule.example_fixed ?? '',
    })
  }

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Validation Rules</h1>
        <div className="flex gap-2">
          <TabBtn label="Rules" active={tab === 'rules'} onClick={() => setTab('rules')} />
          <TabBtn label="💬 Chat" active={tab === 'chat'} onClick={() => setTab('chat')} />
        </div>
      </div>

      {/* ── Chat tab ──────────────────────────────────────────────────── */}
      {tab === 'chat' && (
        <ChatPanel onRuleCreated={() => qc.invalidateQueries({ queryKey: ['rules'] })} />
      )}

      {/* ── Rules tab ─────────────────────────────────────────────────── */}
      {tab === 'rules' && (
        <>
          <div className="flex justify-end">
            <button
              onClick={() => { setShowForm(!showForm); if (showForm) setForm(blankForm) }}
              className="flex items-center gap-2 bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700"
            >
              {showForm ? <X size={16} /> : <Plus size={16} />}
              {showForm ? 'Cancel' : 'Add Rule'}
            </button>
          </div>

          {showForm && (
            <div className="bg-white border border-gray-200 rounded-xl p-5 space-y-4">
              <h2 className="font-semibold text-gray-800">New validation rule</h2>
              <div className="grid grid-cols-2 gap-3 text-sm">
                <Field
                  label="Field pattern (regex)"
                  value={form.field_pattern}
                  onChange={v => setForm(f => ({ ...f, field_pattern: v }))}
                  placeholder=".*email.*"
                />
                <SelectField
                  label="Error type"
                  value={form.error_type}
                  options={ERROR_TYPES}
                  onChange={v => setForm(f => ({ ...f, error_type: v }))}
                />
              </div>
              <div>
                <label className="block text-xs text-gray-500 mb-1">
                  Rule description <span className="text-indigo-500">(plain English — the LLM will follow this)</span>
                </label>
                <textarea
                  rows={3}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
                  value={form.description}
                  onChange={e => setForm(f => ({ ...f, description: e.target.value }))}
                  placeholder="e.g. Email addresses must contain exactly one @ symbol and a valid domain. Correct obvious typos. If uncorrectable, flag for human review."
                />
              </div>
              <div className="grid grid-cols-2 gap-3 text-sm">
                <Field label="Example raw value" value={form.example_raw} onChange={v => setForm(f => ({ ...f, example_raw: v }))} placeholder="john.doe @company.com" />
                <Field label="Example fixed value" value={form.example_fixed} onChange={v => setForm(f => ({ ...f, example_fixed: v }))} placeholder="john.doe@company.com" />
              </div>
              <div className="flex gap-3">
                <button
                  onClick={() => create.mutate()}
                  disabled={!form.field_pattern || !form.description || create.isPending}
                  className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-40"
                >
                  {create.isPending ? 'Saving…' : 'Save rule'}
                </button>
                <button onClick={() => setShowForm(false)} className="text-gray-500 text-sm px-3">Cancel</button>
              </div>
            </div>
          )}

          <div className="space-y-2">
            {rules.length === 0 && <p className="text-gray-400 text-center py-10">No rules yet.</p>}
            {rules.map(r => (
              <div key={r.id} className="bg-white rounded-xl border border-gray-200 p-4">
                {editingId === r.id ? (
                  <EditRow
                    rule={r}
                    form={editForm}
                    onChange={patch => setEditForm(f => ({ ...f, ...patch }))}
                    onSave={() => update.mutate({ id: r.id, patch: editForm })}
                    onCancel={() => setEditingId(null)}
                    isSaving={update.isPending}
                  />
                ) : (
                  <RuleRow
                    rule={r}
                    onEdit={() => startEdit(r)}
                    onDelete={() => remove.mutate(r.id)}
                    isDeleting={remove.isPending}
                  />
                )}
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  )
}

// ── Rule row (read mode) ──────────────────────────────────────────────────

function RuleRow({ rule, onEdit, onDelete, isDeleting }: {
  rule: Rule
  onEdit: () => void
  onDelete: () => void
  isDeleting: boolean
}) {
  return (
    <div className="flex gap-4">
      <div className="flex-1 min-w-0 space-y-1.5">
        <div className="flex items-center gap-2 flex-wrap">
          <code className="text-xs bg-gray-100 text-gray-700 px-2 py-0.5 rounded font-mono">{rule.field_pattern}</code>
          <span className="bg-orange-50 text-orange-700 px-1.5 py-0.5 rounded text-xs">{rule.error_type}</span>
          {rule.created_by && rule.created_by !== 'system' && (
            <span className="bg-indigo-50 text-indigo-600 px-1.5 py-0.5 rounded text-xs">by {rule.created_by}</span>
          )}
        </div>
        <p className="text-sm text-gray-700 leading-relaxed">{rule.description}</p>
        {rule.example_raw && (
          <div className="text-xs text-gray-400">
            <code className="bg-red-50 text-red-600 px-1 rounded">{rule.example_raw}</code>
            {' → '}
            <code className="bg-green-50 text-green-700 px-1 rounded">{rule.example_fixed}</code>
          </div>
        )}
      </div>
      <div className="flex gap-1.5 shrink-0">
        <button
          onClick={onEdit}
          className="p-1.5 text-gray-400 hover:text-indigo-600 hover:bg-indigo-50 rounded-lg"
          title="Edit description"
        >
          <Pencil size={14} />
        </button>
        <button
          onClick={onDelete}
          disabled={isDeleting}
          className="p-1.5 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg disabled:opacity-40"
          title="Delete rule"
        >
          <Trash2 size={14} />
        </button>
      </div>
    </div>
  )
}

// ── Rule row (edit mode) ──────────────────────────────────────────────────

function EditRow({ rule, form, onChange, onSave, onCancel, isSaving }: {
  rule: Rule
  form: any
  onChange: (patch: any) => void
  onSave: () => void
  onCancel: () => void
  isSaving: boolean
}) {
  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2">
        <code className="text-xs bg-gray-100 text-gray-700 px-2 py-0.5 rounded font-mono">{rule.field_pattern}</code>
        <span className="bg-orange-50 text-orange-700 px-1.5 py-0.5 rounded text-xs">{rule.error_type}</span>
      </div>
      <textarea
        rows={3}
        className="w-full border border-indigo-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
        value={form.description}
        onChange={e => onChange({ description: e.target.value })}
      />
      <div className="grid grid-cols-2 gap-3 text-sm">
        <Field label="Example raw" value={form.example_raw} onChange={v => onChange({ example_raw: v })} />
        <Field label="Example fixed" value={form.example_fixed} onChange={v => onChange({ example_fixed: v })} />
      </div>
      <div className="flex gap-2">
        <button
          onClick={onSave}
          disabled={isSaving}
          className="flex items-center gap-1.5 bg-indigo-600 text-white px-3 py-1.5 rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-40"
        >
          <Check size={14} /> {isSaving ? 'Saving…' : 'Save'}
        </button>
        <button onClick={onCancel} className="text-gray-500 text-sm px-3">Cancel</button>
      </div>
    </div>
  )
}

// ── Chat panel ────────────────────────────────────────────────────────────

function ChatPanel({ onRuleCreated }: { onRuleCreated: () => void }) {
  const [messages, setMessages] = useState<ChatMsg[]>([
    {
      role: 'assistant',
      text: "Hi! I can help you manage validation rules. Try saying things like:\n• \"Add a rule that emails must end with @acme.com\"\n• \"Phone numbers should only contain digits\"\n• \"Show me all rules\"\n• \"Delete rule 5\"",
    },
  ])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  async function send() {
    const text = input.trim()
    if (!text || sending) return
    setInput('')
    setSending(true)
    setMessages(m => [...m, { role: 'user', text }])

    try {
      const resp: ChatResponse = await chatApi.send(text)
      setMessages(m => [...m, { role: 'assistant', text: resp.reply, action: resp.action }])
      if (resp.action === 'create_rule' || resp.action === 'delete_rule') {
        onRuleCreated()
      }
    } catch {
      setMessages(m => [...m, { role: 'assistant', text: 'Something went wrong. Please try again.' }])
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="bg-white rounded-xl border border-gray-200 flex flex-col" style={{ height: '520px' }}>
      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-5 space-y-4">
        {messages.map((m, i) => (
          <div key={i} className={`flex gap-3 ${m.role === 'user' ? 'flex-row-reverse' : ''}`}>
            <div className={`w-7 h-7 rounded-full flex items-center justify-center shrink-0 ${m.role === 'assistant' ? 'bg-indigo-100' : 'bg-gray-100'}`}>
              {m.role === 'assistant' ? <Bot size={14} className="text-indigo-600" /> : <User size={14} className="text-gray-600" />}
            </div>
            <div className={`max-w-[75%] rounded-xl px-4 py-2.5 text-sm leading-relaxed whitespace-pre-wrap ${
              m.role === 'assistant'
                ? 'bg-gray-50 text-gray-800 border border-gray-100'
                : 'bg-indigo-600 text-white'
            }`}>
              {m.text}
              {m.action === 'create_rule' && (
                <div className="mt-1.5 text-xs opacity-70">✓ Rule created and added to the system</div>
              )}
              {m.action === 'delete_rule' && (
                <div className="mt-1.5 text-xs opacity-70">✓ Rule deleted</div>
              )}
            </div>
          </div>
        ))}
        {sending && (
          <div className="flex gap-3">
            <div className="w-7 h-7 rounded-full bg-indigo-100 flex items-center justify-center">
              <Bot size={14} className="text-indigo-600" />
            </div>
            <div className="bg-gray-50 border border-gray-100 rounded-xl px-4 py-2.5 text-sm text-gray-400 animate-pulse">
              Thinking…
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="border-t border-gray-100 p-4 flex gap-3">
        <input
          type="text"
          className="flex-1 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
          placeholder="Describe a rule or ask a question…"
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && !e.shiftKey && send()}
          disabled={sending}
        />
        <button
          onClick={send}
          disabled={!input.trim() || sending}
          className="flex items-center gap-2 bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-40"
        >
          <Send size={14} />
        </button>
      </div>
    </div>
  )
}

// ── Small helpers ─────────────────────────────────────────────────────────

function TabBtn({ label, active, onClick }: { label: string; active: boolean; onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${
        active ? 'bg-indigo-600 text-white' : 'bg-white border border-gray-200 text-gray-600 hover:bg-gray-50'
      }`}
    >
      {label}
    </button>
  )
}

function Field({ label, value, onChange, placeholder }: {
  label: string; value: string; onChange: (v: string) => void; placeholder?: string
}) {
  return (
    <div>
      <label className="block text-xs text-gray-500 mb-1">{label}</label>
      <input
        className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
        value={value}
        onChange={e => onChange(e.target.value)}
        placeholder={placeholder}
      />
    </div>
  )
}

function SelectField({ label, value, options, onChange }: {
  label: string; value: string; options: string[]; onChange: (v: string) => void
}) {
  return (
    <div>
      <label className="block text-xs text-gray-500 mb-1">{label}</label>
      <select
        className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm"
        value={value}
        onChange={e => onChange(e.target.value)}
      >
        {options.map(o => <option key={o} value={o}>{o}</option>)}
      </select>
    </div>
  )
}
