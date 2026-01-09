import { useEffect, useState } from 'react'
import { fetchLogs } from '../lib/api'

function levelStyles(level) {
  switch ((level || '').toLowerCase()) {
    case 'error':
      return 'bg-rose-50 text-rose-700 border-rose-200'
    case 'warn':
      return 'bg-amber-50 text-amber-800 border-amber-200'
    default:
      return 'bg-slate-50 text-slate-700 border-slate-200'
  }
}

export default function SystemLogs() {
  const [rows, setRows] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let mounted = true
    async function run() {
      try {
        setLoading(true)
        const data = await fetchLogs(200)
        if (mounted) setRows(data)
      } catch (e) {
        if (mounted) setError(e?.message || 'Failed to load logs')
      } finally {
        if (mounted) setLoading(false)
      }
    }
    run()
    const t = setInterval(run, 5000)
    return () => {
      mounted = false
      clearInterval(t)
    }
  }, [])

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <div>
          <div className="text-lg font-semibold text-slate-900">System logs</div>
          <div className="text-sm text-slate-500">Live activity log (DB-backed)</div>
        </div>
        <div className="text-xs text-slate-500">{loading ? 'Refreshing…' : 'Live'}</div>
      </div>

      {error ? (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</div>
      ) : null}

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="max-h-[420px] overflow-auto">
          <table className="w-full table-fixed">
            <thead className="sticky top-0 bg-white">
              <tr className="border-b border-slate-200 text-left text-xs font-semibold text-slate-600">
                <th className="w-44 px-4 py-3">Time (UTC)</th>
                <th className="w-20 px-4 py-3">Level</th>
                <th className="w-28 px-4 py-3">Action</th>
                <th className="px-4 py-3">Message</th>
              </tr>
            </thead>
            <tbody className="text-sm">
              {rows.length === 0 ? (
                <tr>
                  <td className="px-4 py-6 text-slate-500" colSpan={4}>
                    No logs yet.
                  </td>
                </tr>
              ) : (
                rows.map((r) => (
                  <tr key={r.id} className="border-b border-slate-100 align-top">
                    <td className="px-4 py-3 font-mono text-xs text-slate-600">
                      {new Date(r.created_at).toISOString().replace('T', ' ').replace('Z', '')}
                    </td>
                    <td className="px-4 py-3">
                      <span className={`rounded-full border px-2 py-1 text-xs ${levelStyles(r.level)}`}>{r.level}</span>
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-700">{r.action}</td>
                    <td className="px-4 py-3 text-slate-800">{r.message}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

