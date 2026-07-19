import { useEffect } from 'react'
import { Routes, Route } from 'react-router-dom'
import Sidebar from './components/layout/Sidebar'
import Toast from './components/layout/Toast'
import Dashboard from './pages/Dashboard'
import Admin from './pages/Admin'
import { useDeviceStore } from './stores/deviceStore'

export default function App() {
    const { loadDevices, loadRooms, connectWS, disconnectWS } = useDeviceStore()

    useEffect(() => {
        loadDevices()
        loadRooms()
        connectWS()
        return () => disconnectWS()
    }, [])

    return (
        <div className="app-layout">
            <Sidebar />
            <main className="main-content">
                <Routes>
                    <Route path="/" element={<Dashboard />} />
                    <Route path="/admin" element={<Admin />} />
                </Routes>
            </main>
            <Toast />
        </div>
    )
}
