import { useState, useEffect } from 'react'
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom'
import './App.css'
import TraderDetail from './pages/TraderDetail'
import Home from './pages/Home'

function App() {
    return (
        <Router>
            <div className="app-container">
                <nav className="navbar">
                    <Link to="/" className="brand">Hyperliquid Discovery</Link>
                    <div className="links">
                        <Link to="/">Leaderboard</Link>
                    </div>
                </nav>

                <Routes>
                    <Route path="/" element={<Home />} />
                    <Route path="/trader/:address" element={<TraderDetail />} />
                </Routes>
            </div>
        </Router>
    )
}

export default App
