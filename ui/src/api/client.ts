import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

// ── Types ─────────────────────────────────────────────────────────────────

export interface Job {
  id: string
  file_path: string
  mode: string
  status: string
  total_chunks: number | null
  processed_chunks: number
  total_rows: number | null
  processed_rows: number
  tickets_created: number
  output_path: string | null
  error_message: string | null
  created_at: string
  completed_at: string | null
}

export interface Ticket {
  id: string
  job_id: string
  raw_value: string
  suggested_value: string
  pattern_description: string
  confidence: number
  status: string
  human_comment: string | null
  created_at: string
  resolved_at: string | null
}

export interface Template {
  id: string
  name: string
  schema_json: string
  schema: Record<string, { type: string; required: boolean }>
  status: string
  created_at: string
}

export interface Rule {
  id: number
  field_pattern: string
  error_type: string
  strategy: string
  transform_expr: string | null
  default_value: string | null
  example_raw: string | null
  example_fixed: string | null
  created_at: string
}

// ── Jobs ──────────────────────────────────────────────────────────────────
export const jobsApi = {
  list: () => api.get<Job[]>('/jobs/').then(r => r.data),
  get: (id: string) => api.get<Job>(`/jobs/${id}`).then(r => r.data),
  create: (file_path: string, mode: string) =>
    api.post('/jobs/', { file_path, mode }).then(r => r.data),
}

// ── Tickets ───────────────────────────────────────────────────────────────
export const ticketsApi = {
  list: (status = 'all', limit = 100) =>
    api.get<Ticket[]>('/tickets/', { params: { status, limit } }).then(r => r.data),
  get: (id: string) => api.get<Ticket>(`/tickets/${id}`).then(r => r.data),
  stats: () => api.get<{ pending: number }>('/tickets/stats').then(r => r.data),
  resolve: (id: string, status: string, comment = '') =>
    api.post(`/tickets/${id}/resolve`, { status, comment }).then(r => r.data),
}

// ── Templates ─────────────────────────────────────────────────────────────
export const templatesApi = {
  list: (status = 'approved') =>
    api.get<Template[]>('/templates/', { params: { status } }).then(r => r.data),
  approve: (id: string) => api.post(`/templates/${id}/approve`).then(r => r.data),
}

// ── Rules ─────────────────────────────────────────────────────────────────
export const rulesApi = {
  list: () => api.get<Rule[]>('/rules/').then(r => r.data),
  create: (rule: Omit<Rule, 'id' | 'created_at'>) =>
    api.post('/rules/', rule).then(r => r.data),
}

export default api
