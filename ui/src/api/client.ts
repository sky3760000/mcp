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

export interface UploadResult {
  file_path: string
  original_name: string
  size_bytes: number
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
  description: string | null
  schema_json: string
  schema: Record<string, { description: string; required: boolean }>
  status: string
  created_at: string
}

export interface Rule {
  id: number
  field_pattern: string
  error_type: string
  description: string
  example_raw: string | null
  example_fixed: string | null
  created_by: string
  created_at: string
}

export interface ChatResponse {
  reply: string
  action: string
  result: any
}

// ── Jobs ──────────────────────────────────────────────────────────────────
export const jobsApi = {
  list: () => api.get<Job[]>('/jobs/').then(r => r.data),
  get: (id: string) => api.get<Job>(`/jobs/${id}`).then(r => r.data),

  /** Upload a file to the server. onProgress receives 0–100. */
  upload: (file: File, onProgress?: (pct: number) => void) => {
    const form = new FormData()
    form.append('file', file)
    return api.post<UploadResult>('/jobs/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (e) => {
        if (onProgress && e.total) {
          onProgress(Math.round((e.loaded / e.total) * 100))
        }
      },
    }).then(r => r.data)
  },

  /** Start a job for a previously uploaded file. */
  start: (file_path: string, mode: string) => {
    const form = new FormData()
    form.append('file_path', file_path)
    form.append('mode', mode)
    return api.post<{ job_id: string; mode: string; status: string }>('/jobs/', form).then(r => r.data)
  },

  /** Cancel a running or queued job. */
  cancel: (id: string) =>
    api.post(`/jobs/${id}/cancel`).then(r => r.data),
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
  delete: (id: string) => api.delete(`/templates/${id}`).then(r => r.data),
}

// ── Rules ─────────────────────────────────────────────────────────────────
export const rulesApi = {
  list: () => api.get<Rule[]>('/rules/').then(r => r.data),
  create: (rule: { field_pattern: string; error_type: string; description: string; example_raw?: string; example_fixed?: string }) =>
    api.post<{ rule_id: number }>('/rules/', rule).then(r => r.data),
  update: (id: number, patch: { description: string; example_raw?: string; example_fixed?: string }) =>
    api.patch(`/rules/${id}`, patch).then(r => r.data),
  delete: (id: number) => api.delete(`/rules/${id}`).then(r => r.data),
}

// ── Chat ──────────────────────────────────────────────────────────────────
export const chatApi = {
  send: (message: string) =>
    api.post<ChatResponse>('/chat/', { message }).then(r => r.data),
}

export default api
