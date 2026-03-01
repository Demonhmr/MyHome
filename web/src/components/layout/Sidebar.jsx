import { NavLink } from 'react-router-dom'
import { Home, Settings, Wifi, WifiOff } from 'lucide-react'
import { useDeviceStore } from '../../stores/deviceStore'

export default function Sidebar() {
    const { devices, wsConnected } = useDeviceStore()
    const onlineCount = devices.filter(d => d.is_online).length

    return (
        <aside className="sidebar">
            <div className="sidebar-logo">
                <Home size={24} style={{ color: 'var(--color-accent)' }} />
                <h1>MyHome</h1>
            </div>

            <nav className="sidebar-nav">
                <NavLink to="/" className={({ isActive }) => isActive ? 'active' : ''}>
                    <Home size={18} />
                    Dashboard
                </NavLink>
                <NavLink to="/admin" className={({ isActive }) => isActive ? 'active' : ''}>
                    <Settings size={18} />
                    Администрирование
                </NavLink>
            </nav>

            <div className="sidebar-status">
                <div>
                    <span className={`status-dot ${wsConnected ? 'online' : 'offline'}`} />
                    {wsConnected ? 'Подключено' : 'Нет связи'}
                </div>
                <div style={{ marginTop: '4px' }}>
                    Устройств онлайн: {onlineCount} / {devices.length}
                </div>
            </div>
        </aside>
    )
}
