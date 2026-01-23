import { BrowserRouter as Router, Routes, Route, Link, NavLink } from 'react-router-dom'
import './App.css'
import TraderDetail from './pages/TraderDetail'
import Home from './pages/Home'
import Leaderboard from './pages/Leaderboard'

function App() {
    return (
        <Router>
            <div className="app-container">
                <nav className="navbar">
                    <Link to="/" className="brand">
                        <span className="brand-icon">◈</span>
                        Hyperliquid Discovery
                    </Link>
                    <div className="nav-links">
                        <NavLink to="/" end className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}>
                            Wallets
                        </NavLink>
                        <NavLink to="/leaderboard" className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}>
                            Leaderboard
                        </NavLink>
                    </div>
                </nav>

                <main className="main-content">
                    <Routes>
                        <Route path="/" element={<Home />} />
                        <Route path="/leaderboard" element={<Leaderboard />} />
                        <Route path="/trader/:address" element={<TraderDetail />} />
                    </Routes>
                </main>
            </div>
        </Router>
    )
}

export default App
