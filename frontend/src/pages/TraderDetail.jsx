import { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend, ReferenceLine } from 'recharts'
import { formatUSD, formatUSDCompact, formatPercent, formatAddress, formatDateTime, formatRelativeTime, getPnLClass, copyToClipboard } from '../utils/formatters'

const TIMEFRAMES = [
    { key: '7D', label: '7D', days: 7 },
    { key: '30D', label: '30D', days: 30 },
    { key: '90D', label: '90D', days: 90 },
    { key: 'ALL', label: 'All', days: 365 }
]

const TABS = [
    { key: 'positions', label: 'Open Positions' },
    { key: 'orders', label: 'Open Orders' },
    { key: 'fills', label: 'Fills History' },
    { key: 'funding', label: 'Funding' },
    { key: 'ledger', label: 'Deposits/Withdrawals' }
]

function TraderDetail() {
    const { address } = useParams()
    const [timeframe, setTimeframe] = useState('7D')
    const [activeTab, setActiveTab] = useState('positions')
    const [stats, setStats] = useState(null)
    const [metrics, setMetrics] = useState([])
    const [positions, setPositions] = useState([])
    const [fills, setFills] = useState([])
    const [funding, setFunding] = useState([])
    const [ledger, setLedger] = useState([])
    const [loading, setLoading] = useState(true)
    const [copied, setCopied] = useState(false)

    useEffect(() => {
        fetchData()
        const interval = setInterval(fetchData, 30000)
        return () => clearInterval(interval)
    }, [address, timeframe])

    const fetchData = async () => {
        try {
            const [statsRes, posRes, fillsRes, metricsRes, fundingRes, ledgerRes] = await Promise.all([
                fetch(`/api/trader/${address}/stats?timeframe=${timeframe}`),
                fetch(`/api/trader/${address}/positions`),
                fetch(`/api/trader/${address}/fills?limit=100`),
                fetch(`/api/metrics/${address}/metrics`),
                fetch(`/api/trader/${address}/funding?limit=50`),
                fetch(`/api/trader/${address}/ledger?limit=50`)
            ])

            if (statsRes.ok) setStats(await statsRes.json())
            if (posRes.ok) setPositions(await posRes.json())
            if (fillsRes.ok) setFills(await fillsRes.json())
            if (fundingRes.ok) setFunding(await fundingRes.json())
            if (ledgerRes.ok) setLedger(await ledgerRes.json())

            if (metricsRes.ok) {
                const mData = await metricsRes.json()
                // Filter by timeframe and reverse for chart
                const tf = TIMEFRAMES.find(t => t.key === timeframe)
                const cutoff = new Date()
                cutoff.setDate(cutoff.getDate() - (tf?.days || 7))
                const filtered = mData.filter(m => new Date(m.date) >= cutoff)
                setMetrics(filtered.reverse())
            }

            setLoading(false)
        } catch (e) {
            console.error(e)
            setLoading(false)
        }
    }

    const handleCopyAddress = async () => {
        const success = await copyToClipboard(address)
        if (success) {
            setCopied(true)
            setTimeout(() => setCopied(false), 2000)
        }
    }

    // Compute derived stats from metrics
    const computedStats = computeStats(metrics, stats)

    // Prepare chart data
    const equityData = metrics.map(m => ({
        date: m.date,
        equity: m.equity_end,
        pnl: m.realized_pnl + m.funding - m.fees
    }))

    // Calculate cumulative drawdown
    let peak = 0
    const drawdownData = metrics.map(m => {
        peak = Math.max(peak, m.equity_end)
        const dd = peak > 0 ? ((peak - m.equity_end) / peak) * 100 : 0
        return { date: m.date, drawdown: -dd }
    })

    if (loading) {
        return (
            <div className="page">
                <div className="loading">
                    <div className="spinner"></div>
                </div>
            </div>
        )
    }

    return (
        <div className="page">
            {/* Header */}
            <div className="page-header">
                <div>
                    <div className="flex items-center gap-3">
                        <Link to="/" className="btn btn-ghost">← Back</Link>
                        <h1 className="page-title font-mono">{formatAddress(address, 10, 8)}</h1>
                        <button className="btn-icon" onClick={handleCopyAddress} title="Copy address">
                            {copied ? '✓' : '📋'}
                        </button>
                        <DataBadge status={stats?.data_status || 'unknown'} lastSync={stats?.last_update} />
                    </div>
                </div>
                <div className="tabs">
                    {TIMEFRAMES.map(tf => (
                        <button
                            key={tf.key}
                            className={`tab ${timeframe === tf.key ? 'active' : ''}`}
                            onClick={() => setTimeframe(tf.key)}
                        >
                            {tf.label}
                        </button>
                    ))}
                </div>
            </div>

            {/* Metric Cards */}
            <div className="grid-4 mb-6">
                <MetricCard
                    title="Total PnL"
                    value={formatUSDCompact(computedStats.totalPnl)}
                    valueClass={getPnLClass(computedStats.totalPnl)}
                    subtitle={`Realized: ${formatUSD(computedStats.realizedPnl)}`}
                />
                <MetricCard
                    title="ROI (Adjusted)"
                    value={formatPercent(computedStats.roiAdjusted, true)}
                    valueClass={getPnLClass(computedStats.roiAdjusted)}
                    subtitle={`Raw: ${formatPercent(computedStats.roiRaw, true)}`}
                />
                <MetricCard
                    title="Max Drawdown"
                    value={formatPercent(-Math.abs(computedStats.maxDrawdown))}
                    valueClass="negative"
                    subtitle={`Negative days: ${computedStats.negativeDays}`}
                />
                <MetricCard
                    title="Win Rate"
                    value={formatPercent(computedStats.positiveDaysPct)}
                    subtitle={`${computedStats.positiveDays}/${computedStats.activeDays} days`}
                />
            </div>

            <div className="grid-4 mb-6">
                <MetricCard
                    title="Equity"
                    value={formatUSDCompact(computedStats.equity)}
                    subtitle="Current balance"
                />
                <MetricCard
                    title="Trade Count"
                    value={computedStats.tradeCount.toLocaleString()}
                    subtitle={`${computedStats.tradesPerDay.toFixed(1)} / day`}
                />
                <MetricCard
                    title="Fees Paid"
                    value={formatUSD(computedStats.fees)}
                    valueClass="negative"
                />
                <MetricCard
                    title="Funding Net"
                    value={formatUSD(computedStats.funding, true)}
                    valueClass={getPnLClass(computedStats.funding)}
                />
            </div>

            {/* Charts */}
            <div className="grid-2 mb-6">
                <div className="chart-container" style={{ height: '280px' }}>
                    <div className="chart-title">Equity Curve</div>
                    <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={equityData}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                            <XAxis dataKey="date" stroke="#94a3b8" fontSize={11} />
                            <YAxis stroke="#94a3b8" fontSize={11} tickFormatter={v => `$${(v / 1000).toFixed(0)}k`} />
                            <Tooltip
                                contentStyle={{ background: '#0f172a', border: '1px solid #334155', borderRadius: '8px' }}
                                formatter={(value) => [formatUSD(value), '']}
                            />
                            <Line type="monotone" dataKey="equity" name="Equity" stroke="#3b82f6" strokeWidth={2} dot={false} />
                        </LineChart>
                    </ResponsiveContainer>
                </div>

                <div className="chart-container" style={{ height: '280px' }}>
                    <div className="chart-title">Daily PnL</div>
                    <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={equityData}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                            <XAxis dataKey="date" stroke="#94a3b8" fontSize={11} />
                            <YAxis stroke="#94a3b8" fontSize={11} tickFormatter={v => `$${v.toFixed(0)}`} />
                            <Tooltip
                                contentStyle={{ background: '#0f172a', border: '1px solid #334155', borderRadius: '8px' }}
                                formatter={(value) => [formatUSD(value), 'PnL']}
                            />
                            <ReferenceLine y={0} stroke="#64748b" />
                            <Bar dataKey="pnl" name="Daily PnL" fill="#3b82f6">
                                {equityData.map((entry, index) => (
                                    <rect key={index} fill={entry.pnl >= 0 ? '#10b981' : '#ef4444'} />
                                ))}
                            </Bar>
                        </BarChart>
                    </ResponsiveContainer>
                </div>
            </div>

            {/* Drawdown Chart */}
            <div className="chart-container mb-6" style={{ height: '200px' }}>
                <div className="chart-title">Drawdown</div>
                <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={drawdownData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                        <XAxis dataKey="date" stroke="#94a3b8" fontSize={11} />
                        <YAxis stroke="#94a3b8" fontSize={11} domain={['dataMin', 0]} tickFormatter={v => `${v.toFixed(0)}%`} />
                        <Tooltip
                            contentStyle={{ background: '#0f172a', border: '1px solid #334155', borderRadius: '8px' }}
                            formatter={(value) => [`${value.toFixed(2)}%`, 'Drawdown']}
                        />
                        <ReferenceLine y={0} stroke="#64748b" />
                        <Line type="monotone" dataKey="drawdown" stroke="#ef4444" strokeWidth={2} dot={false} fill="#ef4444" fillOpacity={0.1} />
                    </LineChart>
                </ResponsiveContainer>
            </div>

            {/* Exposures Summary */}
            {positions.length > 0 && (
                <ExposuresSummary positions={positions} equity={computedStats.equity} />
            )}

            {/* Data Tabs */}
            <div className="tabs mb-4">
                {TABS.map(tab => (
                    <button
                        key={tab.key}
                        className={`tab ${activeTab === tab.key ? 'active' : ''}`}
                        onClick={() => setActiveTab(tab.key)}
                    >
                        {tab.label}
                    </button>
                ))}
            </div>

            {/* Tab Content */}
            {activeTab === 'positions' && <PositionsTable positions={positions} />}
            {activeTab === 'orders' && <OrdersTable />}
            {activeTab === 'fills' && <FillsTable fills={fills} />}
            {activeTab === 'funding' && <FundingTable funding={funding} />}
            {activeTab === 'ledger' && <LedgerTable ledger={ledger} />}
        </div>
    )
}

// Helper Components
function MetricCard({ title, value, valueClass = '', subtitle }) {
    return (
        <div className="card">
            <h3 className="card-title">{title}</h3>
            <div className={`card-value ${valueClass}`}>{value}</div>
            {subtitle && <div className="card-footer">{subtitle}</div>}
        </div>
    )
}

function DataBadge({ status, lastSync }) {
    const badges = {
        'ok': { class: 'badge-success', label: 'SYNCED' },
        'partial': { class: 'badge-warning', label: 'PARTIAL' },
        'backfilling': { class: 'badge-warning', label: 'BACKFILLING' },
        'error': { class: 'badge-danger', label: 'ERROR' },
        'unknown': { class: 'badge-neutral', label: 'UNKNOWN' }
    }
    const badge = badges[status] || badges.unknown

    return (
        <div className="flex items-center gap-2">
            <span className={`badge ${badge.class}`}>{badge.label}</span>
            {lastSync && <span className="text-muted text-sm">{formatRelativeTime(lastSync)}</span>}
        </div>
    )
}

function ExposuresSummary({ positions, equity }) {
    const exposures = positions.reduce((acc, p) => {
        const notional = Math.abs(p.size * p.entry_px)
        acc.gross += notional
        acc.net += p.size * p.entry_px
        if (p.size > 0) acc.long += notional
        else acc.short += notional
        return acc
    }, { gross: 0, net: 0, long: 0, short: 0 })

    // Find largest position
    const largest = positions.reduce((max, p) => {
        const notional = Math.abs(p.size * p.entry_px)
        return notional > max.notional ? { coin: p.coin, notional } : max
    }, { coin: '', notional: 0 })

    const concentration = equity > 0 ? (largest.notional / equity) * 100 : 0

    return (
        <div className="card mb-6">
            <h3 className="card-title" style={{ marginBottom: '1rem' }}>Exposure Summary</h3>
            <div className="grid-4">
                <div>
                    <div className="text-muted text-sm">Gross Notional</div>
                    <div className="font-bold">{formatUSDCompact(exposures.gross)}</div>
                </div>
                <div>
                    <div className="text-muted text-sm">Net Exposure</div>
                    <div className={`font-bold ${getPnLClass(exposures.net)}`}>{formatUSDCompact(exposures.net)}</div>
                </div>
                <div>
                    <div className="text-muted text-sm">Long / Short</div>
                    <div className="font-bold">
                        <span className="text-positive">{formatUSDCompact(exposures.long)}</span>
                        {' / '}
                        <span className="text-negative">{formatUSDCompact(exposures.short)}</span>
                    </div>
                </div>
                <div>
                    <div className="text-muted text-sm">Concentration ({largest.coin || 'N/A'})</div>
                    <div className="font-bold">{formatPercent(concentration)}</div>
                </div>
            </div>
        </div>
    )
}

function PositionsTable({ positions }) {
    if (positions.length === 0) {
        return <div className="empty-state"><p>No open positions</p></div>
    }

    return (
        <div className="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>Coin</th>
                        <th>Side</th>
                        <th>Size</th>
                        <th>Entry Price</th>
                        <th>Notional</th>
                        <th>Unrealized PnL</th>
                        <th>Leverage</th>
                    </tr>
                </thead>
                <tbody>
                    {positions.map((p, idx) => (
                        <tr key={idx}>
                            <td className="font-bold">{p.coin}</td>
                            <td className={p.size > 0 ? 'td-positive' : 'td-negative'}>
                                {p.size > 0 ? 'LONG' : 'SHORT'}
                            </td>
                            <td>{Math.abs(p.size).toFixed(4)}</td>
                            <td>{formatUSD(p.entry_px)}</td>
                            <td>{formatUSDCompact(Math.abs(p.size * p.entry_px))}</td>
                            <td className={getPnLClass(p.unrealized_pnl)}>
                                {formatUSD(p.unrealized_pnl, true)}
                            </td>
                            <td>{p.leverage?.type} {p.leverage?.value}x</td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    )
}

function OrdersTable() {
    return (
        <div className="empty-state">
            <div className="empty-state-icon">📋</div>
            <div className="empty-state-title">Open Orders</div>
            <p>Open orders data not yet available</p>
        </div>
    )
}

function FillsTable({ fills }) {
    if (fills.length === 0) {
        return <div className="empty-state"><p>No fills history</p></div>
    }

    return (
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
                            <td className="text-muted">{formatDateTime(f.time)}</td>
                            <td className="font-bold">{f.coin}</td>
                            <td className={f.side === 'B' ? 'td-positive' : 'td-negative'}>
                                {f.side === 'B' ? 'BUY' : 'SELL'}
                            </td>
                            <td>{f.sz}</td>
                            <td>{formatUSD(f.px)}</td>
                            <td className="td-muted">{formatUSD(f.fee)}</td>
                            <td className={getPnLClass(f.closed_pnl)}>
                                {f.closed_pnl ? formatUSD(f.closed_pnl, true) : '-'}
                            </td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    )
}

function FundingTable({ funding }) {
    if (!funding || funding.length === 0) {
        return <div className="empty-state"><p>No funding history</p></div>
    }

    return (
        <div className="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>Time</th>
                        <th>Coin</th>
                        <th>Size</th>
                        <th>Rate</th>
                        <th>Payment</th>
                    </tr>
                </thead>
                <tbody>
                    {funding.map((f, idx) => (
                        <tr key={idx}>
                            <td className="text-muted">{formatDateTime(f.time)}</td>
                            <td className="font-bold">{f.coin}</td>
                            <td>{f.szi?.toFixed(4)}</td>
                            <td>{(f.funding_rate * 100).toFixed(4)}%</td>
                            <td className={getPnLClass(f.usdc)}>
                                {formatUSD(f.usdc, true)}
                            </td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    )
}

function LedgerTable({ ledger }) {
    if (!ledger || ledger.length === 0) {
        return <div className="empty-state"><p>No deposits/withdrawals</p></div>
    }

    return (
        <div className="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>Time</th>
                        <th>Type</th>
                        <th>Amount</th>
                        <th>Hash</th>
                    </tr>
                </thead>
                <tbody>
                    {ledger.map((l, idx) => (
                        <tr key={idx}>
                            <td className="text-muted">{formatDateTime(l.time)}</td>
                            <td>
                                <span className={`badge ${l.type === 'deposit' ? 'badge-success' : 'badge-danger'}`}>
                                    {l.type.toUpperCase()}
                                </span>
                            </td>
                            <td className={l.type === 'deposit' ? 'td-positive' : 'td-negative'}>
                                {formatUSD(Math.abs(l.amount), true)}
                            </td>
                            <td className="td-mono text-muted">
                                {l.hash ? formatAddress(l.hash, 8, 6) : '-'}
                            </td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    )
}

function computeStats(metrics, apiStats) {
    if (!metrics || metrics.length === 0) {
        return {
            totalPnl: 0, realizedPnl: 0, unrealizedPnl: 0,
            roiRaw: 0, roiAdjusted: 0,
            maxDrawdown: 0, positiveDaysPct: 0,
            positiveDays: 0, negativeDays: 0, activeDays: 0,
            tradeCount: 0, tradesPerDay: 0,
            fees: 0, funding: 0, equity: 0
        }
    }

    const activeDays = metrics.length
    const realizedPnl = metrics.reduce((sum, m) => sum + (m.realized_pnl || 0), 0)
    const unrealizedPnl = metrics[metrics.length - 1]?.unrealized_pnl || 0
    const fees = metrics.reduce((sum, m) => sum + (m.fees || 0), 0)
    const funding = metrics.reduce((sum, m) => sum + (m.funding || 0), 0)
    const tradeCount = metrics.reduce((sum, m) => sum + (m.trade_count || 0), 0)

    const equityStart = metrics[0]?.equity_start || 0
    const equityEnd = metrics[metrics.length - 1]?.equity_end || 0

    const deposits = metrics.reduce((sum, m) => sum + (m.deposits || 0), 0)
    const withdrawals = metrics.reduce((sum, m) => sum + (m.withdrawals || 0), 0)
    const netFlow = deposits - withdrawals

    const totalPnl = equityEnd - equityStart - netFlow

    const roiRaw = equityStart > 0 ? (totalPnl / equityStart) * 100 : 0
    const roiAdjusted = (equityStart + deposits) > 0 ? (totalPnl / (equityStart + deposits)) * 100 : 0

    // Calculate daily PnLs and stats
    const dailyPnls = metrics.map(m => (m.realized_pnl || 0) + (m.funding || 0) - (m.fees || 0))
    const positiveDays = dailyPnls.filter(p => p > 0).length
    const negativeDays = dailyPnls.filter(p => p < 0).length
    const positiveDaysPct = activeDays > 0 ? (positiveDays / activeDays) * 100 : 0

    // Max drawdown
    let peak = 0
    let maxDrawdown = 0
    metrics.forEach(m => {
        peak = Math.max(peak, m.equity_end || 0)
        if (peak > 0) {
            const dd = ((peak - (m.equity_end || 0)) / peak) * 100
            maxDrawdown = Math.max(maxDrawdown, dd)
        }
    })

    return {
        totalPnl,
        realizedPnl,
        unrealizedPnl,
        roiRaw,
        roiAdjusted,
        maxDrawdown,
        positiveDaysPct,
        positiveDays,
        negativeDays,
        activeDays,
        tradeCount,
        tradesPerDay: activeDays > 0 ? tradeCount / activeDays : 0,
        fees,
        funding,
        equity: equityEnd
    }
}

export default TraderDetail
