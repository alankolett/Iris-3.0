import { useState, useRef, useEffect } from 'react'
import type { KeyboardEvent } from 'react'
import { motion } from 'framer-motion'
import { useIrisStore } from '../store'
import styles from './CommandInput.module.css'

interface Props { onSend: (text: string) => void }

export default function CommandInput({ onSend }: Props) {
  const [input,   setInput]   = useState('')
  const [histIdx, setHistIdx] = useState(-1)
  const [focused, setFocused] = useState(false)
  const inputRef              = useRef<HTMLInputElement>(null)
  const { status, history }   = useIrisStore()
  const busy = status === 'PLANNING' || status === 'EXECUTING'

  useEffect(() => { inputRef.current?.focus() }, [])

  const send = () => {
    const text = input.trim()
    if (!text || busy) return
    onSend(text)
    setInput('')
    setHistIdx(-1)
  }

  const onKey = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter') { send(); return }
    if (e.key === 'ArrowUp') {
      e.preventDefault()
      const next = Math.min(histIdx + 1, (history?.length ?? 1) - 1)
      setHistIdx(next)
      setInput(history?.[next] ?? '')
    }
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      const next = histIdx - 1
      if (next < 0) { setHistIdx(-1); setInput(''); return }
      setHistIdx(next)
      setInput(history?.[next] ?? '')
    }
  }

  return (
    <div className={styles.wrapper}>
      {/* busy indicator */}
      {busy && (
        <motion.div
          className={styles.busyBar}
          animate={{ scaleX: [0, 1, 0], x: ['0%', '50%', '100%'] }}
          transition={{ duration: 1.2, repeat: Infinity, ease: 'easeInOut' }}
        />
      )}

      <motion.div 
        className={styles.row}
        animate={{
          backgroundColor: focused ? 'rgba(0, 245, 255, 0.03)' : 'transparent',
          boxShadow: focused ? '0 0 15px rgba(0, 245, 255, 0.1)' : '0 0 0px transparent'
        }}
        transition={{ duration: 0.3 }}
        style={{ padding: '4px 8px', borderRadius: 'var(--radius)' }}
      >
        {/* prompt symbol */}
        <motion.span
          className={styles.prompt}
          animate={busy
            ? { color: ['var(--iris-cyan)', 'var(--iris-indigo)', 'var(--iris-cyan)'] }
            : { color: focused ? 'var(--iris-cyan)' : 'var(--iris-muted)' }
          }
          transition={{ duration: 1.5, repeat: Infinity }}
        >
          ❯
        </motion.span>

        <input
          ref={inputRef}
          className={styles.input}
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={onKey}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          placeholder={busy ? 'IRIS is thinking...' : 'Enter a command...'}
          disabled={busy}
          autoComplete="off"
          spellCheck={false}
        />

        <motion.button
          className={styles.send}
          onClick={send}
          disabled={busy || !input.trim()}
          whileTap={{ scale: 0.92 }}
          whileHover={{ scale: 1.05 }}
        >
          {busy ? '◌' : '▶'}
        </motion.button>
      </motion.div>

      <div className={styles.hint}>
        ENTER to send · ↑↓ history · ESC to cancel
      </div>
    </div>
  )
}
