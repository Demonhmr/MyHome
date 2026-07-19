import { useDeviceStore } from '../../stores/deviceStore'

export default function Toast() {
    const toast = useDeviceStore(s => s.toast)
    if (!toast) return null

    return (
        <div className="toast-container">
            <div className={`toast ${toast.type}`}>{toast.message}</div>
        </div>
    )
}
