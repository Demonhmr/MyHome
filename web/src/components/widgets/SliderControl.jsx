import { useEffect, useRef, useState } from 'react'
import { SlidersHorizontal } from 'lucide-react'

const DEBOUNCE_MS = 300

export default function SliderControl({ title, value = 0, min = 0, max = 100, unit = '%', disabled, onChange }) {
    // While dragging, show the local value; commit to the device after a pause.
    // The local value clears once the device echoes a new position (prop change).
    const [local, setLocal] = useState(null)
    const timer = useRef(null)

    useEffect(() => {
        setLocal(null)
    }, [value])

    useEffect(() => () => clearTimeout(timer.current), [])

    const shown = local ?? value

    const handleInput = (val) => {
        setLocal(val)
        clearTimeout(timer.current)
        timer.current = setTimeout(() => onChange?.(val), DEBOUNCE_MS)
    }

    return (
        <div className="card">
            <div className="card-header">
                <span className="card-title">{title}</span>
                <SlidersHorizontal size={20} style={{ color: 'var(--color-info)' }} />
            </div>
            <div className="card-value">
                {shown}
                <span className="card-unit"> {unit}</span>
            </div>
            <input
                type="range"
                className="range-slider"
                min={min}
                max={max}
                value={shown}
                disabled={disabled}
                onChange={(e) => handleInput(parseInt(e.target.value))}
                style={{ marginTop: 'var(--space-md)' }}
            />
        </div>
    )
}
