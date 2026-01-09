import { useState } from 'react'
import Dashboard from './components/Dashboard'
import SystemLogs from './components/SystemLogs'

function App() {
  const [tab, setTab] = useState('dashboard')

  return (
    <div className="min-h-full bg-slate-50">
      <div className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4">
          <div>
            <div className="text-xl font-semibold text-slate-900">MailFlow AI</div>
            <div className="text-sm text-slate-500">Email Warmup & Engagement</div>
          </div>
          <div className="flex items-center gap-2">
            <button
              className={`rounded-lg px-3 py-2 text-sm font-medium ${
                tab === 'dashboard' ? 'bg-slate-900 text-white' : 'bg-white text-slate-700 hover:bg-slate-100'
              }`}
              onClick={() => setTab('dashboard')}
            >
              Dashboard
            </button>
            <button
              className={`rounded-lg px-3 py-2 text-sm font-medium ${
                tab === 'logs' ? 'bg-slate-900 text-white' : 'bg-white text-slate-700 hover:bg-slate-100'
              }`}
              onClick={() => setTab('logs')}
            >
              System logs
            </button>
          </div>
        </div>
      </div>

      <div className="mx-auto max-w-6xl px-4 py-6">{tab === 'dashboard' ? <Dashboard /> : <SystemLogs />}</div>
    </div>
  )
}

export default App
