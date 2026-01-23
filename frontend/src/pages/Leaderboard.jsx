import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { formatUSD, formatUSDCompact, formatPercent, formatAddress, getPnLClass } from '../utils/formatters'

const TIMEFRAMES = [
    { key: '7D', label: '7 Days' },
    { key: '30D', label: '30 Days' },
    { key: '90D', label: '90 Days' },
    { key: 'ALL', label: 'All Time' }
]

const DEFAULT_FILTERS = {
    minEquity: 1000,
    maxEquity: 10000000,
    minTrades: 10,
    minActiveDays: 3,
    maxDrawdown: 50,
    minPositiveDays: 40,
    excludeHFT: true,
    maxTradesPerDay: 600
}

function Leaderboard() {
    const navigate = useNavigate()
    const [timeframe, setTimeframe] = useState('7D')
    const [mode, setMode] = useState('public') // 'tracked' | 'public' | 'discovery'
    const [entries, setEntries] = useState([])
    const [refreshing, setRefreshing] = useState(false)
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState(null)
    const [notification, setNotification] = useState(null) // { type: 'success' | 'error', message: '' }
    const [showFilters, setShowFilters] = useState(false)
    const [filters, setFilters] = useState(DEFAULT_FILTERS)
    const [expandedRow, setExpandedRow] = useState(null)
    const [stats, setStats] = useState(null)
    const [tracking, setTracking] = useState(null)

    useEffect(() => {
        fetchLeaderboard()
        if (mode === 'discovery') {
            fetchStats()
        }
    }, [timeframe, filters, mode])

    const fetchStats = async () => {
        try {
            const res = await fetch('/api/discovery/stats')
            if (res.ok) {
                const data = await res.json()
                setStats(data)
            }
        } catch (e) {
            console.error("Stats fetch failed", e)
        }
    }

    const fetchLeaderboard = async () => {
        setLoading(true)
        setError(null)
        try {
            const params = new URLSearchParams({
                timeframe,
                mode,
                min_equity: filters.minEquity,
                max_equity: filters.maxEquity,
                min_trades: filters.minTrades,
                min_active_days: filters.minActiveDays,
                max_drawdown: filters.maxDrawdown,
                min_positive_days: filters.minPositiveDays,
                exclude_hft: filters.excludeHFT,
                max_trades_per_day: filters.maxTradesPerDay
            })
            const res = await fetch(`/api/metrics/leaderboard?${params}`)
            if (!res.ok) throw new Error('Failed to fetch leaderboard')
            const data = await res.json()
            setEntries(data)
        } catch (err) {
            console.error(err)
            setError(err.message)
        } finally {
            setLoading(false)
        }
    }

    const handleRowClick = (address) => {
        if (mode === 'tracked') {
            navigate(`/trader/${address}`)
        }
    }

    const toggleScoreBreakdown = (e, address) => {
        e.stopPropagation()
        setExpandedRow(expandedRow === address ? null : address)
    }

    const handleTrackWallet = async (e, address) => {
        e.stopPropagation()
        if (!confirm(`Start tracking ${address}? This will ingest full history.`)) return

        setTracking(address)
        try {
            const res = await fetch('/api/discovery/track', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ address })
            })

            if (!res.ok) {
                const err = await res.json()
                throw new Error(err.detail || 'Failed to track')
            }

            alert(`Wallet ${address} is now being tracked!`)
            fetchLeaderboard() // Refresh list
        } catch (err) {
            alert(`Error: ${err.message}`)
        } finally {
            setTracking(null)
        }
    }

    const handleRefreshDiscovery = async () => {
        if (refreshing) return
        setRefreshing(true)
        setNotification({ type: 'info', message: 'Discovery refresh started in background...' })
        try {
            const res = await fetch('/api/discovery/refresh', { method: 'POST' })
            if (res.ok) {
                setNotification({ type: 'success', message: 'Refresh started successfully. Data will update shortly.' })
                // Poll for a bit or just wait
                setTimeout(fetchLeaderboard, 3000)
            } else {
                throw new Error('Refresh failed')
            }
        } catch (e) {
            console.error(e)
            setNotification({ type: 'error', message: 'Failed to start refresh.' })
        } finally {
            setTimeout(() => {
                setRefreshing(false)
                setNotification(null)
            }, 5000)
        }
    }

    return (
        <div className="page">
            <div className="page-header">
                <div>
                    <h1 className="page-title">Trader Leaderboard</h1>
                    <p className="page-subtitle">Discover top performers based on risk-adjusted returns</p>
                    {notification && (
                        <div className={`notification ${notification.type}`} style={{
                            padding: '10px',
                            marginTop: '10px',
                            borderRadius: '4px',
                            backgroundColor: notification.type === 'error' ? '#ffdddd' : '#ddffdd',
                            color: notification.type === 'error' ? 'red' : 'green',
                            border: `1px solid ${notification.type === 'error' ? 'red' : 'green'}`
                        }}>
                            {notification.message}
                        </div>
                    )}
                </div>
                <div className="mode-toggle">
                    <button
                        className={`btn ${mode === 'tracked' ? 'btn-primary' : 'btn-secondary'}`}
                        onClick={() => setMode('tracked')}
                    >
                        Tracked
                    </button>
                    <button
                        className={`btn ${mode === 'public' ? 'btn-primary' : 'btn-secondary'}`}
                        onClick={() => setMode('public')}
                        style={{ marginLeft: '10px' }}
                    >
                        Global
                    </button>
                    <button
                        className={`btn ${mode === 'discovery' ? 'btn-primary' : 'btn-secondary'}`}
                        onClick={() => setMode('discovery')}
                        style={{ marginLeft: '10px' }}
                    >
                        Candidates
                    </button>
                </div>
            </div>

            {/* Discovery Stats Banner */}
            {mode === 'discovery' && (
                <div className="card" style={{ marginBottom: '1rem', borderLeft: '4px solid #8e44ad' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <div>
                            <h3 style={{ margin: 0, color: '#8e44ad' }}>Discovery Mode</h3>
                            <p style={{ margin: '0.5rem 0 0', fontSize: '0.9rem', opacity: 0.8 }}>
                                Showing top candidates from seed lists and community sources.<br />
                                <small>Full history is NOT available until you click "Track". Rankings are approximate.</small>
                            </p>
                        </div>
                        {stats && (
                            <div style={{ textAlign: 'right' }}>
                                <div style={{ fontSize: '1.2rem', fontWeight: 'bold' }}>{stats.candidates}</div>
                                <div style={{ fontSize: '0.8rem', opacity: 0.7 }}>Candidates</div>
                                <div style={{ fontSize: '0.8rem', marginTop: '0.2rem' }}>
                                    Universe: {stats.total_discovered}
                                </div>
                            </div>
                        )}
                    </div>
                </div>
            )}

            {/* Timeframe Tabs */}
            <div className="tabs">
                {TIMEFRAMES.map(tf => (
                    <button
                        key={tf.key}
                        className={`tab ${timeframe === tf.key ? 'active' : ''}`}
                        onClick={() => setTimeframe(tf.key)}
                        disabled={mode === 'discovery' && tf.key !== '7D'} // Discovery usually limited
                        title={mode === 'discovery' && tf.key !== '7D' ? "Only 7D approx available for discovery" : ""}
                    >
                        {tf.label}
                    </button>
                ))}
            </div>

            {/* Filters Panel */}
            <div className="filters-panel">
                <div className="filters-header" onClick={() => setShowFilters(!showFilters)}>
                    <span className="filters-title">
                        <span>⚙</span> Filters
                    </span>
                    <span>{showFilters ? '▲' : '▼'}</span>
                </div>

                {showFilters && (
                    <div className="filters-grid">
                        {mode === 'public' ? (
                            <div style={{ gridColumn: '1 / -1', padding: '10px', backgroundColor: '#f8f9fa', borderRadius: '4px', textAlign: 'center', color: '#666' }}>
                                Filters only available for Tracked wallets and Candidates.
                            </div>
                        ) : (
                            <>
                                <div className="filter-group">
                                    <label className="form-label">Min Equity ($)</label>
                                    <input
                                        type="number"
                                        className="input"
                                        value={filters.minEquity}
                                        onChange={e => setFilters({ ...filters, minEquity: Number(e.target.value) })}
                                    />
                                </div>
                                <div className="filter-group">
                                    <label className="form-label">Min Trades</label>
                                    <input
                                        type="number"
                                        className="input"
                                        value={filters.minTrades}
                                        onChange={e => setFilters({ ...filters, minTrades: Number(e.target.value) })}
                                    />
                                </div>
                                <div className="filter-group">
                                    <button className="btn btn-secondary" onClick={() => setFilters(DEFAULT_FILTERS)}>
                                        Reset Filters
                                    </button>
                                </div>
                            </>
                        )}
                    </div>
                )}
            </div>

            {/* Leaderboard Table */}
            {loading ? (
                <div className="loading">
                    <div className="spinner"></div>
                </div>
            ) : error ? (
                <div className="empty-state">
                    <div className="empty-state-icon">⚠️</div>
                    <div className="empty-state-title">Error loading leaderboard</div>
                    <p>{error}</p>
                    <button className="btn btn-secondary" onClick={fetchLeaderboard}>Retry</button>
                </div>
            ) : entries.length === 0 ? (
                <div className="empty-state">
                    <div className="empty-state-icon">📊</div>
                    <div className="empty-state-title">No traders found</div>
                    <p>Try adjusting your {mode === 'tracked' ? 'filters or adding more wallets' : 'filters'}.</p>
                    {mode === 'public' && (
                        <button className="btn btn-primary" onClick={handleRefreshDiscovery} disabled={refreshing}>
                            {refreshing ? 'Refreshing...' : 'Refresh Leaderboard Data'}
                        </button>
                    )}
                </div>
            ) : (
                <div className="table-wrapper">
                    <table>
                        <thead>
                            <tr>
                                <th>#</th>
                                <th>Wallet</th>
                                <th>Score</th>
                                <th>Total PnL</th>
                                <th>ROI %</th>
                                <th>Trades</th>
                                <th>Equity</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {entries.map((entry, idx) => (
                                <>
                                    <tr
                                        key={entry.address}
                                        className={mode === 'tracked' ? "table-row-clickable" : ""}
                                        onClick={() => handleRowClick(entry.address)}
                                    >
                                        <td>{idx + 1}</td>
                                        <td>
                                            <span className="td-mono">{formatAddress(entry.address)}</span>
                                            {entry.flags && entry.flags.includes('CANDIDATE') && (
                                                <span className="badge candidate-badge" style={{ marginLeft: '5px', fontSize: '0.7em' }}>CANDIDATE</span>
                                            )}
                                        </td>
                                        <td>
                                            <button
                                                className="score-badge"
                                                onClick={(e) => toggleScoreBreakdown(e, entry.address)}
                                            >
                                                {entry.score?.toFixed(0) || 0}
                                            </button>
                                        </td>
                                        <td className={getPnLClass(entry.total_pnl)}>
                                            {formatUSDCompact(entry.total_pnl)}
                                        </td>
                                        <td className={getPnLClass(entry.roi_adjusted)}>
                                            {formatPercent(entry.roi_adjusted, true)}
                                        </td>
                                        <td>{entry.trade_count !== null ? entry.trade_count : <span className="text-muted">N/A</span>}</td>
                                        <td>{entry.equity !== null ? formatUSDCompact(entry.equity) : <span className="text-muted">N/A</span>}</td>
                                        <td>
                                            <ActionsButton
                                                mode={mode}
                                                entry={entry}
                                                tracking={tracking}
                                                handleTrackWallet={handleTrackWallet}
                                                navigate={navigate}
                                            />
                                        </td>
                                    </tr>
                                    {expandedRow === entry.address && (
                                        <tr key={`${entry.address}-breakdown`}>
                                            <td colSpan={8}>
                                                <div className="card" style={{ margin: '0.5rem 0' }}>
                                                    <h4 style={{ marginTop: 0, marginBottom: '1rem' }}>Score Breakdown</h4>
                                                    <div className="score-breakdown">
                                                        <ScoreComponent
                                                            label="Net PnL / Equity"
                                                            weight={50}
                                                            value={entry.score_breakdown?.net_pnl || 0}
                                                        />
                                                        <ScoreComponent
                                                            label="Activity Score"
                                                            weight={50}
                                                            value={entry.score || 0}
                                                        />
                                                    </div>
                                                </div>
                                            </td>
                                        </tr>
                                    )}
                                </>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}
        </div>
    )
}

function ScoreComponent({ label, weight, value }) {
    const percentage = Math.min(100, Math.max(0, value))
    return (
        <div className="score-component">
            <div>
                <span>{label}</span>
                <span className="text-muted" style={{ marginLeft: '0.5rem' }}>({weight}%)</span>
            </div>
            <div style={{ width: '120px' }}>
                <div className="score-bar">
                    <div className="score-bar-fill" style={{ width: `${percentage}%` }}></div>
                </div>
            </div>
            <span style={{ width: '40px', textAlign: 'right' }}>{value.toFixed(0)}</span>
        </div>
    )
}

function ActionsButton({ mode, entry, tracking, handleTrackWallet, navigate }) {
    if (mode === 'tracked') {
        return (
            <button
                className="btn btn-sm btn-secondary"
                onClick={(e) => {
                    e.stopPropagation();
                    navigate(`/trader/${entry.address}`)
                }}
            >
                View
            </button>
        )
    }

    const isAlreadyTracked = entry.flags && entry.flags.includes('TRACKED');

    if (isAlreadyTracked) {
        return (
            <button
                className="btn btn-sm btn-secondary"
                onClick={(e) => {
                    e.stopPropagation();
                    navigate(`/trader/${entry.address}`)
                }}
            >
                View
            </button>
        )
    }

    return (
        <button
            className="btn btn-sm btn-primary"
            onClick={(e) => handleTrackWallet(e, entry.address)}
            disabled={tracking === entry.address}
        >
            {tracking === entry.address ? 'Tracking...' : 'Track'}
        </button>
    )
}

export default Leaderboard
