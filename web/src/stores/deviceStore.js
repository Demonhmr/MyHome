/**
 * MyHome — Zustand device store.
 * Central state for devices, rooms, real-time data, WebSocket connection
 * and toast notifications.
 *
 * The WebSocket is app-wide: App.jsx calls connectWS() once on mount and
 * disconnectWS() on unmount. Pages must not manage the socket themselves.
 */

import { create } from 'zustand'
import { fetchDevices, fetchRooms, sendCommand } from '../api/client'

let toastTimer = null

export const useDeviceStore = create((set, get) => ({
    devices: [],
    rooms: [],
    wsConnected: false,
    loadError: null,
    toast: null,
    _ws: null,
    _reconnectTimer: null,

    loadDevices: async () => {
        try {
            const devices = await fetchDevices()
            set({ devices, loadError: null })
        } catch (err) {
            console.error('Failed to load devices:', err)
            set({ loadError: `Не удалось загрузить устройства: ${err.message}` })
        }
    },

    loadRooms: async () => {
        try {
            const rooms = await fetchRooms()
            set({ rooms })
        } catch (err) {
            console.error('Failed to load rooms:', err)
        }
    },

    showToast: (message, type = 'error') => {
        clearTimeout(toastTimer)
        set({ toast: { message, type } })
        toastTimer = setTimeout(() => set({ toast: null }), 4000)
    },

    // Connect WebSocket for real-time updates (idempotent — one socket per app)
    connectWS: () => {
        const { _ws } = get()
        if (_ws && (_ws.readyState === WebSocket.OPEN || _ws.readyState === WebSocket.CONNECTING)) {
            return
        }

        const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws'
        const ws = new WebSocket(`${protocol}://${window.location.host}/ws`)

        ws.onopen = () => set({ wsConnected: true })

        ws.onmessage = (event) => {
            try {
                const msg = JSON.parse(event.data)

                if (msg.type === 'device_data') {
                    set(({ devices }) => ({
                        devices: devices.map(d =>
                            d.device_id === msg.device_id
                                ? { ...d, last_data: msg.data, is_online: true, last_seen: new Date().toISOString() }
                                : d
                        ),
                    }))
                } else if (msg.type === 'device_status') {
                    set(({ devices }) => ({
                        devices: devices.map(d =>
                            d.device_id === msg.device_id
                                ? { ...d, is_online: msg.is_online }
                                : d
                        ),
                    }))
                }
            } catch (err) {
                console.error('WS parse error:', err)
            }
        }

        ws.onclose = () => {
            set({ wsConnected: false, _ws: null })
            const timer = setTimeout(() => get().connectWS(), 3000)
            set({ _reconnectTimer: timer })
        }

        ws.onerror = () => ws.close()

        set({ _ws: ws })
    },

    disconnectWS: () => {
        const { _ws, _reconnectTimer } = get()
        clearTimeout(_reconnectTimer)
        if (_ws) {
            _ws.onclose = null // don't schedule a reconnect on intentional close
            _ws.close()
        }
        set({ _ws: null, _reconnectTimer: null, wsConnected: false })
    },

    /**
     * Send a command to a device. `optimisticData` (optional) is merged into
     * the device's last_data immediately so the UI reacts without waiting for
     * the device to echo its state; on error the list is re-synced.
     */
    sendDeviceCommand: async (device, action, value = null, optimisticData = null) => {
        if (optimisticData) {
            set(({ devices }) => ({
                devices: devices.map(d =>
                    d.id === device.id
                        ? { ...d, last_data: { ...d.last_data, ...optimisticData } }
                        : d
                ),
            }))
        }
        try {
            await sendCommand(device.id, { action, value })
        } catch (err) {
            get().showToast(`Команда для «${device.name}» не отправлена: ${err.message}`)
            get().loadDevices() // re-sync optimistic state
        }
    },
}))
