/**
 * MyHome — Zustand device store.
 * Central state for devices, real-time data, and WebSocket connection.
 */

import { create } from 'zustand'
import { fetchDevices, sendCommand } from '../api/client'

export const useDeviceStore = create((set, get) => ({
    devices: [],
    wsConnected: false,
    _ws: null,

    // Load devices from API
    loadDevices: async () => {
        try {
            const devices = await fetchDevices()
            set({ devices })
        } catch (err) {
            console.error('Failed to load devices:', err)
        }
    },

    // Connect WebSocket for real-time updates
    connectWS: () => {
        const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws'
        const wsUrl = `${protocol}://${window.location.host}/ws`
        const ws = new WebSocket(wsUrl)

        ws.onopen = () => {
            console.log('WebSocket connected')
            set({ wsConnected: true })
        }

        ws.onmessage = (event) => {
            try {
                const msg = JSON.parse(event.data)
                const { devices } = get()

                if (msg.type === 'device_data') {
                    // Update last_data for a specific device
                    set({
                        devices: devices.map(d =>
                            d.device_id === msg.device_id
                                ? { ...d, last_data: msg.data, is_online: true }
                                : d
                        ),
                    })
                } else if (msg.type === 'device_status') {
                    set({
                        devices: devices.map(d =>
                            d.device_id === msg.device_id
                                ? { ...d, is_online: msg.is_online }
                                : d
                        ),
                    })
                }
            } catch (err) {
                console.error('WS parse error:', err)
            }
        }

        ws.onclose = () => {
            console.log('WebSocket disconnected, reconnecting in 3s...')
            set({ wsConnected: false })
            setTimeout(() => get().connectWS(), 3000)
        }

        ws.onerror = () => ws.close()

        set({ _ws: ws })
    },

    // Send command to device
    sendDeviceCommand: async (deviceDbId, deviceId, action, value) => {
        try {
            await sendCommand(deviceDbId, { action, value })
        } catch (err) {
            console.error(`Command failed for ${deviceId}:`, err)
        }
    },
}))
