import { useEffect } from 'react'
import { Activity } from 'lucide-react'
import { useDeviceStore } from '../stores/deviceStore'
import TemperatureCard from '../components/widgets/TemperatureCard'
import ToggleSwitch from '../components/widgets/ToggleSwitch'
import SliderControl from '../components/widgets/SliderControl'

export default function Dashboard() {
    const { devices, loadDevices, connectWS, sendDeviceCommand } = useDeviceStore()

    useEffect(() => {
        loadDevices()
        connectWS()
    }, [])

    const sensors = devices.filter(d => d.device_type === 'sensor_dht')
    const relays = devices.filter(d => d.device_type === 'relay')
    const motors = devices.filter(d => d.device_type === 'motor_servo')

    return (
        <>
            <div className="page-header">
                <h2>Dashboard</h2>
                <p>
                    <Activity size={14} style={{ verticalAlign: 'middle', marginRight: 4 }} />
                    Показания и управление в реальном времени
                </p>
            </div>

            {devices.length === 0 ? (
                <div className="card" style={{ textAlign: 'center', padding: 'var(--space-2xl)' }}>
                    <p style={{ fontSize: 'var(--font-size-lg)', color: 'var(--color-text-secondary)' }}>
                        Нет подключённых устройств
                    </p>
                    <p style={{ marginTop: 'var(--space-sm)', color: 'var(--color-text-secondary)' }}>
                        Добавьте устройства в разделе <a href="/admin">Администрирование</a> или запустите эмулятор
                    </p>
                </div>
            ) : (
                <div className="widget-grid">
                    {sensors.map(d => (
                        <TemperatureCard
                            key={d.id}
                            title={d.name}
                            data={d.last_data}
                        />
                    ))}

                    {relays.map(d => (
                        <ToggleSwitch
                            key={d.id}
                            title={d.name}
                            isOn={d.last_data?.state === 'on'}
                            onToggle={(on) => sendDeviceCommand(d.id, d.device_id, on ? 'on' : 'off')}
                        />
                    ))}

                    {motors.map(d => (
                        <SliderControl
                            key={d.id}
                            title={d.name}
                            value={d.last_data?.position ?? 0}
                            onChange={(val) => sendDeviceCommand(d.id, d.device_id, 'set', val)}
                        />
                    ))}
                </div>
            )}
        </>
    )
}
