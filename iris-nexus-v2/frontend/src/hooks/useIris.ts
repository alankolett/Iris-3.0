import { useEffect, useRef, useCallback } from 'react'
import toast from 'react-hot-toast'
import { useIrisStore } from '../store'

const WS_URL = 'ws://localhost:8000/ws'
const HTTP_URL = 'http://localhost:8000'

export function useIris() {
  const ws  = useRef<WebSocket | null>(null)
  const store = useIrisStore()

  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  useEffect(() => {
    connect()
    return () => {
      if (timeoutRef.current) clearTimeout(timeoutRef.current)
      ws.current?.close()
    }
  }, [])

  const connect = () => {
    const socket = new WebSocket(WS_URL)
    ws.current = socket

    socket.onopen = () => {
      store.addMessage({ type: 'system', text: 'Connected to IRIS NEXUS 2.0' })
    }

    socket.onclose = () => {
      store.addMessage({ type: 'system', text: 'Connection lost — reconnecting...' })
      timeoutRef.current = setTimeout(connect, 2000)
    }

    socket.onerror = () => {
      console.error('WebSocket error occurred')
    }

    socket.onmessage = (e) => {
      try {
        const msg = JSON.parse(e.data)
        handleMessage(msg)
      } catch {
        console.error('Bad WS message', e.data)
      }
    }
  }

  const handleMessage = (msg: any) => {
    switch (msg.type) {
      case 'STATUS':
        store.setStatus(msg.status)
        if (msg.message) store.addMessage({ type: 'iris', text: msg.message })
        break

      case 'PLAN_READY':
        store.setPlan(msg.plan)
        store.addMessage({ type: 'iris', text: `Plan ready: ${msg.plan?.steps?.length ?? 0} steps`, plan: msg.plan })
        break

      case 'NEED_CONFIRM':
        store.setPendingPlan(msg.plan)
        store.addMessage({ type: 'iris', text: msg.message ?? 'Confirm required' })
        break

      case 'STEP_START':
        store.setCurrentStep(msg.step_index ?? 0)
        store.addMessage({ type: 'iris', text: `▶ Step ${(msg.step_index ?? 0) + 1}: ${msg.description ?? ''}` })
        break

      case 'STEP_DONE':
        store.addMessage({ type: 'success', text: `✓ ${msg.result ?? 'Done'}` })
        break

      case 'STEP_FAIL':
        store.addMessage({ type: 'error', text: `✗ ${msg.error ?? 'Step failed'}` })
        break

      case 'DONE':
        store.setStatus('SUCCESS')
        store.setPendingPlan(null)
        toast.success(`Done in ${msg.elapsed_ms ? (msg.elapsed_ms / 1000).toFixed(1) + 's' : '?'}`)
        store.addMessage({ type: 'success', text: `✓ All steps complete` })
        setTimeout(() => store.setStatus('IDLE'), 2000)
        break

      case 'ERROR':
        store.setStatus('FAILED')
        store.addMessage({ type: 'error', text: msg.message ?? 'Unknown error' })
        toast.error(msg.message ?? 'Error')
        setTimeout(() => store.setStatus('IDLE'), 2000)
        break

      case 'ROLLBACK':
        store.addMessage({ type: 'system', text: `↩ Rollback: ${msg.message ?? ''}` })
        break
    }
  }

  const sendCommand = useCallback(async (text: string) => {
    store.addMessage({ type: 'user', text })
    store.addHistory(text)
    
    if (ws.current && ws.current.readyState === WebSocket.OPEN) {
      ws.current.send(JSON.stringify({ type: 'command', text }))
    } else {
      // HTTP Fallback if WS is reconnecting
      try {
        store.setStatus('PLANNING')
        const res = await fetch(`${HTTP_URL}/api/command`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ command: text }),
        })
        const data = await res.json()
        if (data.status === 'SUCCESS') {
          store.addMessage({ type: 'success', text: `✓ Done: ${data.result?.message || JSON.stringify(data.result)}` })
          store.setStatus('SUCCESS')
          setTimeout(() => store.setStatus('IDLE'), 2000)
        } else if (data.status === 'NEED_CONFIRM') {
          store.setPendingPlan(data.plan)
          store.addMessage({ type: 'iris', text: data.message ?? 'Confirm required' })
        } else {
          store.setStatus('FAILED')
          store.addMessage({ type: 'error', text: data.message ?? 'Error' })
          setTimeout(() => store.setStatus('IDLE'), 2000)
        }
      } catch (e: any) {
        store.setStatus('FAILED')
        store.addMessage({ type: 'error', text: e.message })
        setTimeout(() => store.setStatus('IDLE'), 2000)
      }
    }
  }, [])

  const confirm = useCallback(async () => {
    const plan = useIrisStore.getState().pendingPlan
    if (!plan) return
    store.setPendingPlan(null)
    
    if (ws.current && ws.current.readyState === WebSocket.OPEN) {
      ws.current.send(JSON.stringify({ type: 'confirm', plan }))
    } else {
      // HTTP Fallback
      try {
        store.setStatus('EXECUTING')
        const res = await fetch(`${HTTP_URL}/api/confirm`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ plan }),
        })
        const data = await res.json()
        if (data.status === 'SUCCESS') {
          store.addMessage({ type: 'success', text: `✓ Done: ${data.result?.message || JSON.stringify(data.result)}` })
          store.setStatus('SUCCESS')
          setTimeout(() => store.setStatus('IDLE'), 2000)
        } else {
          store.setStatus('FAILED')
          store.addMessage({ type: 'error', text: data.message ?? 'Error' })
          setTimeout(() => store.setStatus('IDLE'), 2000)
        }
      } catch (e: any) {
        store.setStatus('FAILED')
        store.addMessage({ type: 'error', text: e.message })
        setTimeout(() => store.setStatus('IDLE'), 2000)
      }
    }
  }, [])

  const reject = useCallback(() => {
    store.setPendingPlan(null)
    store.setStatus('IDLE')
    if (ws.current && ws.current.readyState === WebSocket.OPEN) {
      ws.current.send(JSON.stringify({ type: 'reject' }))
    }
    toast('Action cancelled')
  }, [])

  return { sendCommand, confirm, reject }
}
