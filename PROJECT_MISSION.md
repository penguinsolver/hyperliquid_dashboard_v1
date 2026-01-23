# Hyperliquid Discovery Dashboard: Mission & Overview

## 🎯 The Mission
The trading world is full of noise. Thousands of wallets trade daily, but identifying true skill versus luck is difficult.

**The Hyperliquid Discovery Dashboard exists to solve one problem: Finding the best traders on the Hyperliquid exchange.**

Our mission is to provide transparency and deep analytics, allowing users to:
1.  **Discover** hidden talent among thousands of public wallets.
2.  **Separate** high-risk gamblers from consistent performers.
3.  **Track** specific traders in real-time to learn from their strategies.

---

## 💡 Core Concepts
To understand the dashboard, you need to understand two key states of data:

### 1. Global (Public) data
*   **What it is:** A broad, high-level view of the entire exchange.
*   **The Limitation:** We only see "snapshots" of performance (e.g., "This wallet made $50k last week"). We don't verify *how* they made it or what their risk was.
*   **Use Case:** Scouting. This is like looking at a scoreboard to see who is winning right now.

### 2. Tracked (Verified) Data
*   **What it is:** When you click **"Track"** on a wallet, the system wakes up and begins a deep historical analysis.
*   **The Power:** It downloads *every single trade, funding payment, and transfer* that wallet has ever made.
*   **Use Case:** Verification. This allows us to calculate:
    *   **True ROI**: Adjusted for deposits and withdrawals.
    *   **Drawdown**: How much money did they risk losing to get their profit?
    *   **Win Rate**: Are they consistent?

---

## 🚀 What It Does (Key Features)

### 📊 The Leaderboard
The heart of the application. It ranks traders not just by who made the most money, but by a **Proprietary Score** that rewards:
*   Consistent daily profits.
*   Low volatility (smooth equity curves).
*   High risk-adjusted returns (Calmar Ratio).

### 🔍 Deep Dive Analysis
Clicking on any **Tracked Wallet** reveals their DNA:
*   **Equity Curve**: Visualizes their balance growth over time.
*   **Daily PnL**: See exactly which days were red and which were green.
*   **Composition**: A breakdown of their trading metrics (Fees paid, Funding collected, Trade count).

### ⏳ The Time Machine (Backfilling)
Most dashboards only show data from "today" onwards. Our dashboard includes a powerful **Backfill Engine**. When you track a new wallet, it effectively goes back in time to reconstruct their entire trading history, giving you the full picture immediately.

---

## ⚙️ How It Works (Simplified)

Imagine the system as three distinct team members working together:

### 1. The Scout (Ingestion Engine)
*   *Role:* Constantly watches the Hyperliquid blockchain.
*   *Task:* It grabs raw data—trades, prices, funding rates—and specifically monitors the wallets you care about.
*   *Behavior:* It respects API limits (politeness) but works 24/7 to ensure data is never stale.

### 2. The Analyst (Metrics Service)
*   *Role:* Takes the raw messy data from the Scout and makes sense of it.
*   *Task:* It calculates the hard numbers. It asks: "He made $1000, but he deposited $5000 yesterday, so his actual profit is different."
*   *Output:* Daily stats, risk scores, and performance graphs.

### 3. The Presenter (Frontend Dashboard)
*   *Role:* The website you interact with.
*   *Task:* It takes the complex work of the Analyst and displays it simply. It highlights winners, flags high-risk traders, and lets you filter through the noise (e.g., "Show me traders with >$10k equity and <10% drawdown").

---

## 🛣️ User Workflow
1.  **Browse Global**: Look at the public leaderboard to find interesting candidates.
2.  **Filter**: Use filters to hide high-frequency bots or low-equity accounts.
3.  **Track**: Found someone interesting? Click **"Track"**.
4.  **Wait & Watch**: The system ingests their history (usually takes 10-30 seconds).
5.  **Analyze**: Open their profile to see their true performance metrics.
