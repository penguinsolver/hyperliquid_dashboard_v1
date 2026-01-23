/**
 * Utility functions for formatting values in the UI
 */

/**
 * Format a number as USD currency with 2 decimal places
 * @param {number} value - The value to format
 * @param {boolean} showSign - Whether to show + for positive values
 * @returns {string} Formatted USD string
 */
export function formatUSD(value, showSign = false) {
    if (value === null || value === undefined || isNaN(value)) return '$0.00';
    const prefix = showSign && value > 0 ? '+' : '';
    return prefix + '$' + value.toLocaleString('en-US', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
}

/**
 * Format large numbers in compact form (1.2M, 500K, etc.)
 * @param {number} value - The value to format
 * @returns {string} Compact formatted string
 */
export function formatCompact(value) {
    if (value === null || value === undefined || isNaN(value)) return '0';

    const absValue = Math.abs(value);
    const sign = value < 0 ? '-' : '';

    if (absValue >= 1_000_000_000) {
        return sign + (absValue / 1_000_000_000).toFixed(1) + 'B';
    } else if (absValue >= 1_000_000) {
        return sign + (absValue / 1_000_000).toFixed(1) + 'M';
    } else if (absValue >= 1_000) {
        return sign + (absValue / 1_000).toFixed(1) + 'K';
    }
    return sign + absValue.toFixed(0);
}

/**
 * Format a USD value in compact form with $ prefix
 * @param {number} value - The value to format  
 * @returns {string} Compact USD string
 */
export function formatUSDCompact(value) {
    if (value === null || value === undefined || isNaN(value)) return '$0';
    return '$' + formatCompact(value);
}

/**
 * Format a number as percentage with 2 decimal places
 * @param {number} value - The value to format (already as percentage, e.g., 12.5 for 12.5%)
 * @param {boolean} showSign - Whether to show + for positive values
 * @returns {string} Formatted percentage string
 */
export function formatPercent(value, showSign = false) {
    if (value === null || value === undefined || isNaN(value)) return '0.00%';
    const prefix = showSign && value > 0 ? '+' : '';
    return prefix + value.toFixed(2) + '%';
}

/**
 * Format an Ethereum address in shortened form
 * @param {string} address - The full address
 * @param {number} startChars - Number of characters to show at start (including 0x)
 * @param {number} endChars - Number of characters to show at end
 * @returns {string} Shortened address
 */
export function formatAddress(address, startChars = 6, endChars = 4) {
    if (!address) return '';
    if (address.length <= startChars + endChars) return address;
    return `${address.slice(0, startChars)}...${address.slice(-endChars)}`;
}

/**
 * Format a timestamp as a readable date/time
 * @param {number|string} timestamp - Unix timestamp in ms or ISO string
 * @returns {string} Formatted date string
 */
export function formatDateTime(timestamp) {
    if (!timestamp) return 'N/A';
    const date = new Date(typeof timestamp === 'number' ? timestamp : timestamp);
    return date.toLocaleString('en-US', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

/**
 * Format a timestamp as relative time (e.g., "2h ago")
 * @param {number|string} timestamp - Unix timestamp in ms or ISO string
 * @returns {string} Relative time string
 */
export function formatRelativeTime(timestamp) {
    if (!timestamp) return 'N/A';
    const date = new Date(typeof timestamp === 'number' ? timestamp : timestamp);
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMins < 1) return 'just now';
    if (diffMins < 60) return `${diffMins}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays < 7) return `${diffDays}d ago`;
    return formatDateTime(timestamp);
}

/**
 * Format duration in human readable form
 * @param {number} seconds - Duration in seconds
 * @returns {string} Formatted duration
 */
export function formatDuration(seconds) {
    if (!seconds || seconds < 0) return '0s';

    if (seconds < 60) return `${Math.floor(seconds)}s`;
    if (seconds < 3600) return `${Math.floor(seconds / 60)}m`;
    if (seconds < 86400) return `${(seconds / 3600).toFixed(1)}h`;
    return `${(seconds / 86400).toFixed(1)}d`;
}

/**
 * Get CSS class for PnL value coloring
 * @param {number} value - The PnL value
 * @returns {string} CSS class name
 */
export function getPnLClass(value) {
    if (value > 0) return 'positive';
    if (value < 0) return 'negative';
    return 'neutral';
}

/**
 * Copy text to clipboard
 * @param {string} text - Text to copy
 * @returns {Promise<boolean>} Whether copy succeeded
 */
export async function copyToClipboard(text) {
    try {
        await navigator.clipboard.writeText(text);
        return true;
    } catch (err) {
        console.error('Failed to copy:', err);
        return false;
    }
}
