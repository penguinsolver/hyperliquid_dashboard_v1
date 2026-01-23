import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { formatAddress, formatRelativeTime } from '../utils/formatters'

function Home() {
    const [wallets, setWallets] = useState([])
    const [newWallet, setNewWallet] = useState('')
    const [loading, setLoading] = useState(true)
    const [submitting, setSubmitting] = useState(false)
    const [error, setError] = useState(null)

    useEffect(() => {
        fetchWallets()
    }, [])

    const fetchWallets = async () => {
        try {
            const res = await fetch('/api/wallets/')
            if (res.ok) {
                setWallets(await res.json())
            }
        } catch (err) {
            console.error(err)
        } finally {
            setLoading(false)
        }
    }

    const handleAdd = async (e) => {
        e.preventDefault()
        if (!newWallet.trim()) return

        // Basic validation
        if (!newWallet.match(/^0x[a-fA-F0-9]{40}$/)) {
            setError('Invalid address format. Must be 0x followed by 40 hex characters.')
            return
        }

        setSubmitting(true)
        setError(null)

        try {
            const res = await fetch('/api/wallets/', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ address: newWallet.toLowerCase(), is_pinned: false })
            })

            if (res.ok) {
                setNewWallet('')
                fetchWallets()
            } else {
                const data = await res.json()
                setError(data.detail || 'Failed to add wallet')
            }
        } catch (err) {
            setError('Network error. Please try again.')
        } finally {
            setSubmitting(false)
        }
    }

    const handleTogglePin = async (address, currentPinned) => {
        try {
            await fetch(`/api/wallets/${address}/pin`, {
                method: 'PATCH',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ is_pinned: !currentPinned })
            })
            fetchWallets()
        } catch (err) {
            console.error(err)
        }
    }

    // Sort wallets: pinned first, then by last_seen
    const sortedWallets = [...wallets].sort((a, b) => {
        if (a.is_pinned && !b.is_pinned) return -1
        if (!a.is_pinned && b.is_pinned) return 1
        return new Date(b.last_seen_time || 0) - new Date(a.last_seen_time || 0)
    })

    return (
        <div className="page">
            <div className="page-header">
                <div>
                    <h1 className="page-title">Tracked Wallets</h1>
                    <p className="page-subtitle">Monitor and analyze Hyperliquid traders</p>
                </div>
            </div>

            {/* Add Wallet Form */}
            <div className="card mb-6">
                <form onSubmit={handleAdd} className="flex gap-3">
                    <div style={{ flex: 1 }}>
                        <input
                            type="text"
                            className="input"
                            placeholder="Enter wallet address (0x...)"
                            value={newWallet}
                            onChange={e => {
                                setNewWallet(e.target.value)
                                setError(null)
                            }}
                            disabled={submitting}
                        />
                    </div>
                    <button
                        type="submit"
                        className="btn btn-primary"
                        disabled={submitting || !newWallet.trim()}
                    >
                        {submitting ? 'Adding...' : '+ Track Wallet'}
                    </button>
                </form>
                {error && (
                    <div className="mt-2 text-negative" style={{ fontSize: '0.875rem' }}>
                        ⚠️ {error}
                    </div>
                )}
            </div>

            {/* Wallet List */}
            {loading ? (
                <div className="loading">
                    <div className="spinner"></div>
                </div>
            ) : wallets.length === 0 ? (
                <div className="empty-state">
                    <div className="empty-state-icon">👛</div>
                    <div className="empty-state-title">No wallets tracked yet</div>
                    <p>Add a Hyperliquid wallet address above to start tracking.</p>
                </div>
            ) : (
                <div className="wallet-grid">
                    {sortedWallets.map(w => (
                        <WalletCard
                            key={w.address}
                            wallet={w}
                            onTogglePin={handleTogglePin}
                        />
                    ))}
                </div>
            )}
        </div>
    )
}

function WalletCard({ wallet, onTogglePin }) {
    const statusConfig = {
        active: { class: 'badge-success', label: 'Active' },
        inactive: { class: 'badge-neutral', label: 'Inactive' },
        error: { class: 'badge-danger', label: 'Error' }
    }

    const backfillConfig = {
        true: { class: 'badge-success', label: 'Synced' },
        false: { class: 'badge-warning', label: 'Backfilling' }
    }

    const status = statusConfig[wallet.status] || statusConfig.inactive
    const backfill = backfillConfig[wallet.is_backfilled] || backfillConfig.false

    return (
        <Link to={`/trader/${wallet.address}`} className="wallet-card">
            <div className="wallet-info">
                <div className="flex items-center gap-2">
                    <span className="wallet-address">{formatAddress(wallet.address, 10, 8)}</span>
                    {wallet.is_pinned && <span title="Pinned">📌</span>}
                </div>
                <div className="wallet-meta">
                    <span className={`badge ${status.class}`}>{status.label}</span>
                    <span className={`badge ${backfill.class}`}>{backfill.label}</span>
                    <span className="text-muted">
                        {wallet.last_seen_time ? `Updated ${formatRelativeTime(wallet.last_seen_time)}` : 'Never synced'}
                    </span>
                </div>
            </div>
            <div className="wallet-actions" onClick={e => e.preventDefault()}>
                <button
                    className="btn-icon"
                    onClick={(e) => {
                        e.preventDefault()
                        e.stopPropagation()
                        onTogglePin(wallet.address, wallet.is_pinned)
                    }}
                    title={wallet.is_pinned ? 'Unpin' : 'Pin'}
                >
                    {wallet.is_pinned ? '📌' : '📍'}
                </button>
            </div>
        </Link>
    )
}

export default Home
