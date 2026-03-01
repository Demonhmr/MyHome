import { Power } from 'lucide-react'

export default function ToggleSwitch({ title, isOn, onToggle, disabled }) {
    return (
        <div className="card">
            <div className="card-header">
                <span className="card-title">{title}</span>
                <Power
                    size={20}
                    style={{ color: isOn ? 'var(--color-success)' : 'var(--color-text-secondary)' }}
                />
            </div>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                <span style={{
                    fontSize: 'var(--font-size-lg)',
                    fontWeight: 600,
                    color: isOn ? 'var(--color-success)' : 'var(--color-text-secondary)',
                }}>
                    {isOn ? 'Включено' : 'Выключено'}
                </span>
                <label className="toggle-switch">
                    <input
                        type="checkbox"
                        checked={isOn}
                        onChange={() => onToggle?.(!isOn)}
                        disabled={disabled}
                    />
                    <span className="toggle-track" />
                    <span className="toggle-thumb" />
                </label>
            </div>
        </div>
    )
}
