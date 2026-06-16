import { useEffect, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import styles from './BootScreen.module.css'

const BOOT_LINES = [
  '> IRIS NEXUS 2.0 — INITIALIZING...',
  '> LOADING NEURAL NETWORKS...',
  '> CONNECTING TOOL LAYER...',
  '> MEMORY SYSTEMS ONLINE...',
  '> ALL SYSTEMS NOMINAL',
  '> READY.',
]

export default function BootScreen() {
  const [visible, setVisible]   = useState(true)
  const [lines,   setLines]     = useState<string[]>([])
  const [done,    setDone]      = useState(false)

  useEffect(() => {
    if (!visible) return
    let i = 0
    const interval = setInterval(() => {
      setLines(prev => [...prev, BOOT_LINES[i]])
      i++
      if (i >= BOOT_LINES.length) {
        clearInterval(interval)
        setTimeout(() => setDone(true), 600)
        setTimeout(() => setVisible(false), 1400)
      }
    }, 260)
    return () => clearInterval(interval)
  }, [])

  return (
    <AnimatePresence>
      {visible && (
        <motion.div
          className={styles.overlay}
          initial={{ opacity: 1 }}
          exit={{ opacity: 0, filter: 'blur(12px)' }}
          transition={{ duration: 0.7, ease: 'easeInOut' }}
        >
          {/* scanline effect */}
          <div className={styles.scanlines} />

          <motion.div className={styles.box}>
            {/* logo */}
            <motion.div
              className={styles.logo}
              initial={{ scale: 0.8, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              transition={{ duration: 0.5 }}
            >
              IRIS<span>NEXUS</span>
            </motion.div>
            <div className={styles.version}>v2.0.0 — AI AGENT SYSTEM</div>

            {/* boot lines */}
            <div className={styles.terminal}>
              <AnimatePresence>
                {lines.map((line, i) => (
                  <motion.div
                    key={i}
                    className={styles.line}
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ duration: 0.2 }}
                  >
                    {line}
                  </motion.div>
                ))}
              </AnimatePresence>
              {!done && <span className={styles.cursor}>█</span>}
            </div>

            {/* progress bar */}
            <div className={styles.progressTrack}>
              <motion.div
                className={styles.progressBar}
                initial={{ width: '0%' }}
                animate={{ width: done ? '100%' : `${(lines.length / BOOT_LINES.length) * 100}%` }}
                transition={{ duration: 0.3 }}
              />
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
