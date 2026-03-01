import { useEffect, useState } from 'react'
import { Plus, Trash2, RefreshCw, Wifi, WifiOff } from 'lucide-react'
import { useDeviceStore } from '../stores/deviceStore'
import { createDevice, deleteDevice, fetchSystemStatus } from '../api/client'

export default function Admin() {
    const { devices, loadDevices } = useDeviceStore()
    const [systemStatus, setSystemStatus] = useState(null)
    const [showAddForm, setShowAddForm] = useState(false)
    const [form, setForm] = useState({ device_id: '', name: '', device_type: 'sensor_dht' })

    useEffect(() => {
        loadDevices()
        fetchSystemStatus().then(setSystemStatus).catch(() => { })
    }, [])

    const handleAdd = async (e) => {
        e.preventDefault()
        try {
            await createDevice(form)
            setForm({ device_id: '', name: '', device_type: 'sensor_dht' })
            setShowAddForm(false)
            loadDevices()
        } catch (err) {
            alert(`Ошибка: ${err.message}`)
        }
    }

    const handleDelete = async (id, name) => {
        if (!confirm(`Удалить устройство "${name}"?`)) return
        try {
            await deleteDevice(id)
            loadDevices()
        } catch (err) {
            alert(`Ошибка: ${err.message}`)
        }
    }

    const deviceTypes = [
        { value: 'sensor_dht', label: '🌡 Датчик (DHT)' },
        { value: 'relay', label: '💡 Реле' },
        { value: 'motor_servo', label: '🔌 Привод' },
        { value: 'rgb_led', label: '🌈 RGB' },
    ]

    return (
        <>
            <div className="page-header">
                <h2>Администрирование</h2>
                <p>Управление устройствами и настройками системы</p>
            </div>

            {/* System Status */}
            {systemStatus && (
                <div className="card" style={{ marginBottom: 'var(--space-xl)' }}>
                    <div className="card-header">
                        <span className="card-title">Статус системы</span>
                        <RefreshCw
                            size={16}
                            style={{ cursor: 'pointer', color: 'var(--color-text-secondary)' }}
                            onClick={() => fetchSystemStatus().then(setSystemStatus)}
                        />
                    </div>
                    <div style={{ display: 'flex', gap: 'var(--space-xl)', flexWrap: 'wrap', fontSize: 'var(--font-size-sm)' }}>
                        <div>
                            <span style={{ color: 'var(--color-text-secondary)' }}>Версия: </span>
                            <strong>{systemStatus.version}</strong>
                        </div>
                        <div>
                            <span style={{ color: 'var(--color-text-secondary)' }}>Uptime: </span>
                            <strong>{Math.floor(systemStatus.uptime_seconds / 60)} мин</strong>
                        </div>
                        <div>
                            <span style={{ color: 'var(--color-text-secondary)' }}>Устройств: </span>
                            <strong>{systemStatus.devices_online} / {systemStatus.devices_total}</strong>
                        </div>
                        <div>
                            <span style={{ color: 'var(--color-text-secondary)' }}>MQTT: </span>
                            {systemStatus.mqtt_connected
                                ? <span style={{ color: 'var(--color-success)' }}>✓ подключено</span>
                                : <span style={{ color: 'var(--color-danger)' }}>✗ отключено</span>
                            }
                        </div>
                    </div>
                </div>
            )}

            {/* Devices List */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-md)' }}>
                <h3 style={{ fontSize: 'var(--font-size-lg)' }}>Устройства ({devices.length})</h3>
                <button className="btn btn-primary" onClick={() => setShowAddForm(!showAddForm)}>
                    <Plus size={16} />
                    Добавить
                </button>
            </div>

            {showAddForm && (
                <form onSubmit={handleAdd} className="card" style={{ marginBottom: 'var(--space-lg)' }}>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr auto', gap: 'var(--space-md)', alignItems: 'end' }}>
                        <div>
                            <label style={{ display: 'block', fontSize: 'var(--font-size-xs)', color: 'var(--color-text-secondary)', marginBottom: 4 }}>
                                ID устройства
                            </label>
                            <input
                                type="text"
                                value={form.device_id}
                                onChange={(e) => setForm({ ...form, device_id: e.target.value })}
                                placeholder="sensor_dht_01"
                                required
                                style={{
                                    width: '100%', padding: '8px 12px', background: 'var(--color-bg)',
                                    border: '1px solid var(--color-border)', borderRadius: 'var(--radius-sm)',
                                    color: 'var(--color-text)', fontFamily: 'var(--font-family)',
                                }}
                            />
                        </div>
                        <div>
                            <label style={{ display: 'block', fontSize: 'var(--font-size-xs)', color: 'var(--color-text-secondary)', marginBottom: 4 }}>
                                Название
                            </label>
                            <input
                                type="text"
                                value={form.name}
                                onChange={(e) => setForm({ ...form, name: e.target.value })}
                                placeholder="Датчик гостиная"
                                required
                                style={{
                                    width: '100%', padding: '8px 12px', background: 'var(--color-bg)',
                                    border: '1px solid var(--color-border)', borderRadius: 'var(--radius-sm)',
                                    color: 'var(--color-text)', fontFamily: 'var(--font-family)',
                                }}
                            />
                        </div>
                        <div>
                            <label style={{ display: 'block', fontSize: 'var(--font-size-xs)', color: 'var(--color-text-secondary)', marginBottom: 4 }}>
                                Тип
                            </label>
                            <select
                                value={form.device_type}
                                onChange={(e) => setForm({ ...form, device_type: e.target.value })}
                                style={{
                                    width: '100%', padding: '8px 12px', background: 'var(--color-bg)',
                                    border: '1px solid var(--color-border)', borderRadius: 'var(--radius-sm)',
                                    color: 'var(--color-text)', fontFamily: 'var(--font-family)',
                                }}
                            >
                                {deviceTypes.map(t => (
                                    <option key={t.value} value={t.value}>{t.label}</option>
                                ))}
                            </select>
                        </div>
                        <button type="submit" className="btn btn-primary">Сохранить</button>
                    </div>
                </form>
            )}

            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-sm)' }}>
                {devices.map(d => (
                    <div key={d.id} className="card" style={{ padding: 'var(--space-md)' }}>
                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-md)' }}>
                                <span className={`status-dot ${d.is_online ? 'online' : 'offline'}`} />
                                <div>
                                    <strong>{d.name}</strong>
                                    <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--color-text-secondary)' }}>
                                        {d.device_id} · {d.device_type}
                                    </div>
                                </div>
                            </div>
                            <button
                                className="btn btn-ghost"
                                onClick={() => handleDelete(d.id, d.name)}
                                style={{ color: 'var(--color-danger)' }}
                            >
                                <Trash2 size={16} />
                            </button>
                        </div>
                    </div>
                ))}
            </div>
        </>
    )
}
