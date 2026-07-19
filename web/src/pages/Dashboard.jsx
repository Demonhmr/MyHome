import { Activity, HelpCircle } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useDeviceStore } from '../stores/deviceStore'
import TemperatureCard from '../components/widgets/TemperatureCard'
import ToggleSwitch from '../components/widgets/ToggleSwitch'
import SliderControl from '../components/widgets/SliderControl'

function DeviceCard({ device }) {
    const sendDeviceCommand = useDeviceStore(s => s.sendDeviceCommand)

    switch (device.device_type) {
        case 'sensor_dht':
            return (
                <TemperatureCard
                    title={device.name}
                    data={device.last_data}
                    lastSeen={device.last_seen}
                    isOnline={device.is_online}
                />
            )
        case 'relay':
            return (
                <ToggleSwitch
                    title={device.name}
                    isOn={device.last_data?.state === 'on'}
                    disabled={!device.is_online}
                    onToggle={(on) => sendDeviceCommand(
                        device,
                        on ? 'on' : 'off',
                        null,
                        { state: on ? 'on' : 'off' },
                    )}
                />
            )
        case 'motor_servo':
            return (
                <SliderControl
                    title={device.name}
                    value={device.last_data?.position ?? 0}
                    disabled={!device.is_online}
                    onChange={(val) => sendDeviceCommand(device, 'set', val, { position: val })}
                />
            )
        default:
            return (
                <div className="card">
                    <div className="card-header">
                        <span className="card-title">{device.name}</span>
                        <HelpCircle size={20} style={{ color: 'var(--color-text-secondary)' }} />
                    </div>
                    <p style={{ color: 'var(--color-text-secondary)', fontSize: 'var(--font-size-sm)' }}>
                        Нет виджета для типа «{device.device_type}»
                    </p>
                </div>
            )
    }
}

export default function Dashboard() {
    const { devices, rooms, loadError } = useDeviceStore()

    // Group devices by room; devices without a room go to the "unassigned" bucket
    const byRoom = new Map(rooms.map(r => [r.id, []]))
    const unassigned = []
    for (const d of devices) {
        if (d.room_id != null && byRoom.has(d.room_id)) {
            byRoom.get(d.room_id).push(d)
        } else {
            unassigned.push(d)
        }
    }
    const sections = [
        ...rooms.filter(r => byRoom.get(r.id).length > 0).map(r => ({ key: `room-${r.id}`, title: r.name, devices: byRoom.get(r.id) })),
        ...(unassigned.length > 0 ? [{ key: 'unassigned', title: rooms.length > 0 ? 'Без комнаты' : null, devices: unassigned }] : []),
    ]

    return (
        <>
            <div className="page-header">
                <h2>Dashboard</h2>
                <p>
                    <Activity size={14} style={{ verticalAlign: 'middle', marginRight: 4 }} />
                    Показания и управление в реальном времени
                </p>
            </div>

            {loadError && <div className="alert-error">{loadError}</div>}

            {devices.length === 0 ? (
                <div className="card" style={{ textAlign: 'center', padding: 'var(--space-2xl)' }}>
                    <p style={{ fontSize: 'var(--font-size-lg)', color: 'var(--color-text-secondary)' }}>
                        Нет подключённых устройств
                    </p>
                    <p style={{ marginTop: 'var(--space-sm)', color: 'var(--color-text-secondary)' }}>
                        Добавьте устройства в разделе <Link to="/admin">Администрирование</Link> или запустите эмулятор
                    </p>
                </div>
            ) : (
                sections.map(section => (
                    <section key={section.key} className="room-section">
                        {section.title && <h3>{section.title}</h3>}
                        <div className="widget-grid">
                            {section.devices.map(d => <DeviceCard key={d.id} device={d} />)}
                        </div>
                    </section>
                ))
            )}
        </>
    )
}
