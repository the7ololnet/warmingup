import { useEffect, useMemo, useState } from 'react'
import { fetchOverview } from '../lib/api'

function StatCard({ label, value, sub }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="text-sm font-medium text-slate-500">{label}</div>
      <div className="mt-2 text-2xl font-semibold text-slate-900">{value}</div>
      {sub ? <div className="mt-1 text-xs text-slate-500">{sub}</div> : null}
    </div>
  )
}

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  const inboxPct = useMemo(() => {
    if (!data) return '—'
    return `${Math.round((data.inbox_rate_24h || 0) * 100)}%`
  }, [data])

  const health = useMemo(() => {
    if (!data) return '—'
    return `${Math.round((data.health_score || 0) * 100)}%`
  }, [data])

  useEffect(() => {
    let mounted = true
    async function run() {
      try {
        setLoading(true)
        const v = await fetchOverview()
        if (mounted) setData(v)
      } catch (e) {
        if (mounted) setError(e?.message || 'Failed to load dashboard')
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
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <div className="text-lg font-semibold text-slate-900">Dashboard</div>
          <div className="text-sm text-slate-500">Live warmup stats (last 24h)</div>
        </div>
        <div className="text-xs text-slate-500">{loading ? 'Refreshing…' : 'Live'}</div>
      </div>

      {error ? (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</div>
      ) : null}

      <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
        <StatCard label="Sent (24h)" value={data?.sent_24h ?? '—'} />
        <StatCard label="Inbox %" value={inboxPct} sub="Based on inbox events vs sent" />
        <StatCard label="Health score" value={health} sub="Average plan score" />
        <StatCard label="Active accounts" value={data?.active_accounts ?? '—'} />
      </div>
    </div>
  )
}

