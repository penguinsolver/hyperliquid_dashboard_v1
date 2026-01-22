import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'

function Home() {
    const [wallets, setWallets] = useState([])
    const [newWallet, setNewWallet] = useState('')

    useEffect(() => {
        fetch('/api/wallets/')
            .then(res => res.json())
            .then(setWallets)
            .catch(console.error)
    }, [])

    const handleAdd = async (e) => {
        e.preventDefault()
        try {
            await fetch('/api/wallets/', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ address: newWallet, is_pinned: false })
            })
            window.location.reload()
        } catch (err) {
            console.error(err)
        }
    }

    return (
        <div className="page">
            <h1>Tracked Wallets</h1>

            <form onSubmit={handleAdd} className="add-form">
                <input
                    type="text"
                    placeholder="Add HL Address (0x...)"
                    value={newWallet}
                    onChange={e => setNewWallet(e.target.value)}
                    style={{ width: '300px', padding: '0.5rem' }}
                />
                <button type="submit" style={{ padding: '0.5rem 1rem' }}>Track</button>
            </form>

            <div className="wallet-list" style={{ marginTop: '2rem' }}>
                {wallets.map(w => (
                    <div key={w.address} className="wallet-card" style={{
                        padding: '1rem',
                        background: '#1e293b',
                        marginBottom: '1rem',
                        borderRadius: '0.5rem'
                    }}>
                        <Link to={`/trader/${w.address}`} style={{ color: '#38bdf8', fontWeight: 'bold' }}>
                            {w.address}
                        </Link>
                        <div style={{ fontSize: '0.9rem', color: '#94a3b8' }}>
                            Status: {w.status} | Last Seen: {w.last_seen_time || 'Never'}
                        </div>
                    </div>
                ))}
            </div>
        </div>
    )
}

export default Home
