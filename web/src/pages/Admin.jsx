import { useEffect, useState } from 'react'
import { Plus, Trash2, RefreshCw, Pencil, X } from 'lucide-react'
import { useDeviceStore } from '../stores/deviceStore'
import {
    createDevice, updateDevice, deleteDevice,
    createRoom, deleteRoom, fetchSystemStatus,
} from '../api/client'

const DEVICE_TYPES = [
    { value: 'sensor_dht', label: '🌡 Датчик (DHT)' },
    { value: 'relay', label: '💡 Реле' },
    { value: 'motor_servo', label: '🔌 Привод' },
]

const EMPTY_DEVICE_FORM = { device_id: '', name: '', device_type: 'sensor_dht', room_id: '' }

function RoomSelect({ value, onChange, rooms }) {
    return (
        <select className="form-input" value={value ?? ''} onChange={(e) => onChange(e.target.value)}>
            <option value="">Без комнаты</option>
            {rooms.map(r => <option key={r.id} value={r.id}>{r.name}</option>)}
        </select>
    )
}

function SystemStatusCard() {
    const [status, setStatus] = useState(null)

    const refresh = () => fetchSystemStatus().then(setStatus).catch(() => setStatus(null))
    useEffect(() => { refresh() }, [])

    if (!status) return null

    return (
        <div className="card" style={{ marginBottom: 'var(--space-xl)' }}>
            <div className="card-header">
                <span className="card-title">Статус системы</span>
                <RefreshCw
                    size={16}
                    style={{ cursor: 'pointer', color: 'var(--color-text-secondary)' }}
                    onClick={refresh}
                />
            </div>
            <div style={{ display: 'flex', gap: 'var(--space-xl)', flexWrap: 'wrap', fontSize: 'var(--font-size-sm)' }}>
                <div><span className="muted">Версия: </span><strong>{status.version}</strong></div>
                <div><span className="muted">Uptime: </span><strong>{Math.floor(status.uptime_seconds / 60)} мин</strong></div>
                <div><span className="muted">Устройств: </span><strong>{status.devices_online} / {status.devices_total}</strong></div>
                <div>
                    <span className="muted">MQTT: </span>
                    {status.mqtt_connected
                        ? <span style={{ color: 'var(--color-success)' }}>✓ подключено</span>
                        : <span style={{ color: 'var(--color-danger)' }}>✗ отключено</span>}
                </div>
            </div>
        </div>
    )
}

function RoomsSection() {
    const { rooms, loadRooms, showToast } = useDeviceStore()
    const [name, setName] = useState('')

    const handleAdd = async (e) => {
        e.preventDefault()
        if (!name.trim()) return
        try {
            await createRoom({ name: name.trim(), sort_order: rooms.length })
            setName('')
            loadRooms()
        } catch (err) {
            showToast(`Не удалось создать комнату: ${err.message}`)
        }
    }

    const handleDelete = async (room) => {
        if (!confirm(`Удалить комнату «${room.name}»? Устройства останутся, но без комнаты.`)) return
        try {
            await deleteRoom(room.id)
            loadRooms()
            useDeviceStore.getState().loadDevices()
        } catch (err) {
            showToast(`Не удалось удалить комнату: ${err.message}`)
        }
    }

    return (
        <div className="card" style={{ marginBottom: 'var(--space-xl)' }}>
            <div className="card-header">
                <span className="card-title">Комнаты ({rooms.length})</span>
            </div>
            <form onSubmit={handleAdd} style={{ display: 'flex', gap: 'var(--space-sm)', marginBottom: rooms.length ? 'var(--space-md)' : 0 }}>
                <input
                    className="form-input"
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Название комнаты (Гостиная…)"
                    style={{ flex: 1 }}
                />
                <button type="submit" className="btn btn-primary"><Plus size={16} />Добавить</button>
            </form>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-sm)' }}>
                {rooms.map(r => (
                    <span key={r.id} className="room-chip">
                        {r.name}
                        <X size={14} style={{ cursor: 'pointer' }} onClick={() => handleDelete(r)} />
                    </span>
                ))}
            </div>
        </div>
    )
}

function DeviceRow({ device }) {
    const { rooms, loadDevices, showToast } = useDeviceStore()
    const [editing, setEditing] = useState(false)
    const [form, setForm] = useState({ name: device.name, room_id: device.room_id })

    const roomName = rooms.find(r => r.id === device.room_id)?.name

    const handleSave = async (e) => {
        e.preventDefault()
        try {
            await updateDevice(device.id, {
                name: form.name,
                room_id: form.room_id === '' || form.room_id == null ? null : Number(form.room_id),
            })
            setEditing(false)
            loadDevices()
            showToast('Устройство обновлено', 'success')
        } catch (err) {
            showToast(`Ошибка сохранения: ${err.message}`)
        }
    }

    const handleDelete = async () => {
        if (!confirm(`Удалить устройство «${device.name}»?`)) return
        try {
            await deleteDevice(device.id)
            loadDevices()
        } catch (err) {
            showToast(`Ошибка удаления: ${err.message}`)
        }
    }

    return (
        <div className="card" style={{ padding: 'var(--space-md)' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-md)' }}>
                    <span className={`status-dot ${device.is_online ? 'online' : 'offline'}`} />
                    <div>
                        <strong>{device.name}</strong>
                        <div className="muted" style={{ fontSize: 'var(--font-size-xs)' }}>
                            {device.device_id} · {device.device_type}{roomName ? ` · ${roomName}` : ''}
                        </div>
                    </div>
                </div>
                <div style={{ display: 'flex', gap: 'var(--space-xs)' }}>
                    <button className="btn btn-ghost" onClick={() => setEditing(!editing)} title="Редактировать">
                        <Pencil size={16} />
                    </button>
                    <button className="btn btn-ghost" onClick={handleDelete} style={{ color: 'var(--color-danger)' }} title="Удалить">
                        <Trash2 size={16} />
                    </button>
                </div>
            </div>

            {editing && (
                <form onSubmit={handleSave} className="device-edit-form">
                    <div className="form-field">
                        <label className="form-label">Название</label>
                        <input
                            className="form-input"
                            type="text"
                            value={form.name}
                            onChange={(e) => setForm({ ...form, name: e.target.value })}
                            required
                        />
                    </div>
                    <div className="form-field">
                        <label className="form-label">Комната</label>
                        <RoomSelect value={form.room_id} onChange={(v) => setForm({ ...form, room_id: v })} rooms={rooms} />
                    </div>
                    <button type="submit" className="btn btn-primary">Сохранить</button>
                </form>
            )}
        </div>
    )
}

export default function Admin() {
    const { devices, rooms, loadDevices, loadError, showToast } = useDeviceStore()
    const [showAddForm, setShowAddForm] = useState(false)
    const [form, setForm] = useState(EMPTY_DEVICE_FORM)

    useEffect(() => { loadDevices() }, [])

    const handleAdd = async (e) => {
        e.preventDefault()
        try {
            await createDevice({
                device_id: form.device_id,
                name: form.name,
                device_type: form.device_type,
                room_id: form.room_id === '' ? null : Number(form.room_id),
            })
            setForm(EMPTY_DEVICE_FORM)
            setShowAddForm(false)
            loadDevices()
            showToast('Устройство добавлено', 'success')
        } catch (err) {
            showToast(`Ошибка: ${err.message}`)
        }
    }

    return (
        <>
            <div className="page-header">
                <h2>Администрирование</h2>
                <p>Управление устройствами и настройками системы</p>
            </div>

            {loadError && <div className="alert-error">{loadError}</div>}

            <SystemStatusCard />
            <RoomsSection />

            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-md)' }}>
                <h3 style={{ fontSize: 'var(--font-size-lg)' }}>Устройства ({devices.length})</h3>
                <button className="btn btn-primary" onClick={() => setShowAddForm(!showAddForm)}>
                    <Plus size={16} />
                    Добавить
                </button>
            </div>

            {showAddForm && (
                <form onSubmit={handleAdd} className="card device-add-form">
                    <div className="form-field">
                        <label className="form-label">ID устройства</label>
                        <input
                            className="form-input"
                            type="text"
                            value={form.device_id}
                            onChange={(e) => setForm({ ...form, device_id: e.target.value })}
                            placeholder="sensor_dht_01"
                            required
                        />
                    </div>
                    <div className="form-field">
                        <label className="form-label">Название</label>
                        <input
                            className="form-input"
                            type="text"
                            value={form.name}
                            onChange={(e) => setForm({ ...form, name: e.target.value })}
                            placeholder="Датчик гостиная"
                            required
                        />
                    </div>
                    <div className="form-field">
                        <label className="form-label">Тип</label>
                        <select
                            className="form-input"
                            value={form.device_type}
                            onChange={(e) => setForm({ ...form, device_type: e.target.value })}
                        >
                            {DEVICE_TYPES.map(t => <option key={t.value} value={t.value}>{t.label}</option>)}
                        </select>
                    </div>
                    <div className="form-field">
                        <label className="form-label">Комната</label>
                        <RoomSelect value={form.room_id} onChange={(v) => setForm({ ...form, room_id: v })} rooms={rooms} />
                    </div>
                    <button type="submit" className="btn btn-primary">Сохранить</button>
                </form>
            )}

            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-sm)' }}>
                {devices.map(d => <DeviceRow key={d.id} device={d} />)}
            </div>
        </>
    )
}
