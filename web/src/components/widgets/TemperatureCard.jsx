import { Thermometer } from 'lucide-react'

export default function TemperatureCard({ title, data, unit = '°C' }) {
    const value = data?.temperature ?? '--'
    const humidity = data?.humidity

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
        </div>
    )
}
