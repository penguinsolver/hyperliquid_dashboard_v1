import { useState, useEffect } from 'react'
import { useParams } from 'react-router-dom'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'

function TraderDetail() {
    const { address } = useParams()
    const [stats, setStats] = useState(null)
    const [metrics, setMetrics] = useState([]) // For chart
    const [positions, setPositions] = useState([])
    const [fills, setFills] = useState([])
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        const fetchData = async () => {
            try {
                const [statsRes, posRes, fillsRes, metricsRes] = await Promise.all([
                    fetch(`/api/trader/${address}/stats`),
                    fetch(`/api/trader/${address}/positions`),
                    fetch(`/api/trader/${address}/fills?limit=50`),
                    fetch(`/api/metrics/${address}/metrics`)
                ])

                setStats(await statsRes.json())
                setPositions(await posRes.json())
                setFills(await fillsRes.json())

                const mData = await metricsRes.json()
                // Reverse metrics to show oldest to newest (left to right) if API returns desc
                setMetrics(mData.reverse())

                setLoading(false)
            } catch (e) {
                console.error(e)
                setLoading(false)
            }
        }
        fetchData()

        const interval = setInterval(fetchData, 30000)
        return () => clearInterval(interval)
    }, [address])

    if (loading) return <div className="page">Loading pipeline data...</div>

    return (
        <div className="page">
            <div className="header">
                <h2>Trader: <span style={{ fontFamily: 'monospace' }}>{address}</span></h2>
            </div>

            {/* Stats Cards */}
            <div className="grid-3">
                <div className="card">
                    <h3>Realized PnL</h3>
                    <div className={`value ${stats?.realized_pnl_total >= 0 ? 'green' : 'red'}`}>
                        ${stats?.realized_pnl_total?.toFixed(2)}
                    </div>
                </div>
                <div className="card">
                    <h3>Unrealized PnL</h3>
                    <div className={`value ${stats?.unrealized_pnl_total >= 0 ? 'green' : 'red'}`}>
                        ${stats?.unrealized_pnl_total?.toFixed(2)}
                    </div>
                </div>
                <div className="card">
                    <h3>Positions Count</h3>
                    <div className="value">{positions.length}</div>
                </div>
            </div>

            {/* Chart */}
            <h3 style={{ marginTop: '2rem' }}>Performance History (7D)</h3>
            <div className="chart-container" style={{ height: '300px', background: '#1e293b', padding: '1rem', borderRadius: '0.5rem', marginBottom: '2rem' }}>
                <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={metrics}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                        <XAxis dataKey="date" stroke="#94a3b8" fontSize={12} />
                        <YAxis stroke="#94a3b8" fontSize={12} />
                        <Tooltip contentStyle={{ background: '#0f172a', border: 'none' }} />
                        <Legend />
                        <Line type="monotone" dataKey="equity_end" name="Equity ($)" stroke="#3b82f6" strokeWidth={2} dot={false} />
                        <Line type="monotone" dataKey="realized_pnl" name="Daily PnL ($)" stroke="#10b981" strokeWidth={1} />
                    </LineChart>
                </ResponsiveContainer>
            </div>

            {/* Positions Table */}
            <h3>Open Positions (Snapshot)</h3>
            <div className="table-wrapper">
                {positions.length === 0 ? <p>No open positions in last snapshot</p> : (
                    <table>
                        <thead>
                            <tr>
                                <th>Coin</th>
                                <th>Size</th>
                                <th>Entry</th>
                                <th>Unrealized PnL</th>
                                <th>Leverage</th>
                            </tr>
                        </thead>
                        <tbody>
                            {positions.map((p, idx) => (
                                <tr key={idx}>
                                    <td>{p.coin}</td>
                                    <td className={p.size > 0 ? 'green' : 'red'}>{p.size}</td>
                                    <td>${p.entry_px}</td>
                                    <td className={p.unrealized_pnl >= 0 ? 'green' : 'red'}>
                                        ${p.unrealized_pnl.toFixed(2)}
                                    </td>
                                    <td>{p.leverage?.type} {p.leverage?.value}x</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}
            </div>

            {/* Fills History */}
            <h3>Recent Fills (History)</h3>
            <div className="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>Time</th>
                            <th>Coin</th>
                            <th>Side</th>
                            <th>Size</th>
                            <th>Price</th>
                            <th>Fee</th>
                            <th>Closed PnL</th>
                        </tr>
                    </thead>
                    <tbody>
                        {fills.map((f) => (
                            <tr key={f.id}>
                                <td>{new Date(f.time).toLocaleString()}</td>
                                <td>{f.coin}</td>
                                <td className={f.side === 'B' ? 'green' : 'red'}>{f.side}</td>
                                <td>{f.sz}</td>
                                <td>${f.px}</td>
                                <td>${f.fee}</td>
                                <td className={f.closed_pnl >= 0 ? 'green' : 'red'}>
                                    {f.closed_pnl ? `$${f.closed_pnl.toFixed(2)}` : '-'}
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        </div>
    )
}

export default TraderDetail
