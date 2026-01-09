const API_BASE = import.meta.env.VITE_API_BASE_URL || ''

async function httpJson(path) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(`HTTP ${res.status}: ${text}`)
  }
  return await res.json()
}

export async function fetchOverview() {
  return await httpJson('/api/v1/stats/overview')
}

export async function fetchLogs(limit = 200) {
  return await httpJson(`/api/v1/logs?limit=${limit}`)
}

