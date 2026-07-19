import { useEffect, useState } from 'react'
import { Thermometer } from 'lucide-react'

function timeAgo(iso) {
    if (!iso) return null
    const seconds = Math.max(0, Math.floor((Date.now() - new Date(iso).getTime()) / 1000))
    if (seconds < 10) return 'только что'
    if (seconds < 60) return `${seconds} с назад`
    if (seconds < 3600) return `${Math.floor(seconds / 60)} мин назад`
    return `${Math.floor(seconds / 3600)} ч назад`
}

export default function TemperatureCard({ title, data, lastSeen, isOnline, unit = '°C' }) {
    const value = data?.temperature ?? '--'
    const humidity = data?.humidity

    // Re-render periodically so "N seconds ago" stays fresh
    const [, setTick] = useState(0)
    useEffect(() => {
        const timer = setInterval(() => setTick(t => t + 1), 5000)
        return () => clearInterval(timer)
    }, [])

    const ago = timeAgo(lastSeen)

    return (
        <div className="card">
            <div className="card-header">
                <span className="card-title">{title}</span>
                <Thermometer size={20} style={{ color: 'var(--color-warning)' }} />
            </div>
            <div className="card-value">
                {typeof value === 'number' ? value.toFixed(1) : value}
                <span className="card-unit"> {unit}</span>
            </div>
            {humidity !== undefined && (
                <div style={{ marginTop: 'var(--space-sm)', color: 'var(--color-text-secondary)', fontSize: 'var(--font-size-sm)' }}>
                    💧 Влажность: {humidity.toFixed(1)}%
                </div>
            )}
            {ago && (
                <div style={{ marginTop: 'var(--space-xs)', color: 'var(--color-text-secondary)', fontSize: 'var(--font-size-xs)' }}>
                    {isOnline ? `Обновлено ${ago}` : `Не в сети · последний сигнал ${ago}`}
                </div>
            )}
        </div>
    )
}
