import { SlidersHorizontal } from 'lucide-react'

export default function SliderControl({ title, value = 0, min = 0, max = 100, unit = '%', onChange }) {
    return (
        <div className="card">
            <div className="card-header">
                <span className="card-title">{title}</span>
                <SlidersHorizontal size={20} style={{ color: 'var(--color-info)' }} />
            </div>
            <div className="card-value">
                {value}
                <span className="card-unit"> {unit}</span>
            </div>
            <input
                type="range"
                className="range-slider"
                min={min}
                max={max}
                value={value}
                onChange={(e) => onChange?.(parseInt(e.target.value))}
                style={{ marginTop: 'var(--space-md)' }}
            />
        </div>
    )
}
