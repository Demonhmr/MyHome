/**
 * MyHome — API client functions.
 */

const API_BASE = '/api'

async function request(url, options = {}) {
    const res = await fetch(`${API_BASE}${url}`, {
        headers: { 'Content-Type': 'application/json', ...options.headers },
        ...options,
    })
    if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }))
        throw new Error(err.detail || `HTTP ${res.status}`)
    }
    if (res.status === 204) return null
    return res.json()
}

// Devices
export const fetchDevices = () => request('/devices')
export const createDevice = (data) => request('/devices', { method: 'POST', body: JSON.stringify(data) })
export const updateDevice = (id, data) => request(`/devices/${id}`, { method: 'PUT', body: JSON.stringify(data) })
export const deleteDevice = (id) => request(`/devices/${id}`, { method: 'DELETE' })
export const sendCommand = (id, cmd) => request(`/devices/${id}/command`, { method: 'POST', body: JSON.stringify(cmd) })

// Rooms
export const fetchRooms = () => request('/rooms')
export const createRoom = (data) => request('/rooms', { method: 'POST', body: JSON.stringify(data) })
export const updateRoom = (id, data) => request(`/rooms/${id}`, { method: 'PUT', body: JSON.stringify(data) })
export const deleteRoom = (id) => request(`/rooms/${id}`, { method: 'DELETE' })

// Widgets
export const fetchWidgets = () => request('/widgets')
export const createWidget = (data) => request('/widgets', { method: 'POST', body: JSON.stringify(data) })
export const updateWidget = (id, data) => request(`/widgets/${id}`, { method: 'PUT', body: JSON.stringify(data) })
export const deleteWidget = (id) => request(`/widgets/${id}`, { method: 'DELETE' })

// System
export const fetchSystemStatus = () => request('/system/status')
