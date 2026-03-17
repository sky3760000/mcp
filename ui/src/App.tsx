import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ticketsApi } from './api/client'
import Dashboard from './pages/Dashboard'
import JobList from './pages/JobList'
import JobDetail from './pages/JobDetail'
import TicketBoard from './pages/TicketBoard'
import TicketDetail from './pages/TicketDetail'
import TemplateManager from './pages/TemplateManager'
import RuleEditor from './pages/RuleEditor'
import { LayoutDashboard, Inbox, FileText, Layers, ShieldCheck } from 'lucide-react'

function Nav() {
  const { data: stats } = useQuery({
    queryKey: ['ticket-stats'],
    queryFn: ticketsApi.stats,
    refetchInterval: 10_000,
  })

  const link = (to: string, label: string, Icon: React.ElementType, badge?: number) => (
    <NavLink
      to={to}
      className={({ isActive }) =>
        `flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
          isActive ? 'bg-indigo-100 text-indigo-700' : 'text-gray-600 hover:bg-gray-100'
        }`
      }
    >
      <Icon size={16} />
      {label}
      {badge !== undefined && badge > 0 && (
        <span className="ml-auto bg-red-500 text-white text-xs rounded-full px-1.5 py-0.5">
          {badge}
        </span>
      )}
    </NavLink>
  )

  return (
    <nav className="w-52 shrink-0 bg-white border-r border-gray-200 flex flex-col gap-1 p-3 min-h-screen">
      <div className="text-base font-bold text-indigo-700 px-3 py-3 mb-2 border-b border-gray-100">
        DataHarmonizer
      </div>
      {link('/', 'Dashboard', LayoutDashboard)}
      {link('/jobs', 'Jobs', FileText)}
      {link('/tickets', 'Tickets', Inbox, stats?.pending)}
      {link('/templates', 'Templates', Layers)}
      {link('/rules', 'Rules', ShieldCheck)}
    </nav>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="flex min-h-screen">
        <Nav />
        <main className="flex-1 p-6 overflow-auto">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/jobs" element={<JobList />} />
            <Route path="/jobs/:id" element={<JobDetail />} />
            <Route path="/tickets" element={<TicketBoard />} />
            <Route path="/tickets/:id" element={<TicketDetail />} />
            <Route path="/templates" element={<TemplateManager />} />
            <Route path="/rules" element={<RuleEditor />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}
