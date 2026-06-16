import { useEffect, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useIrisStore } from '../store'
import PlanCard from './PlanCard'
import styles from './ChatFeed.module.css'

const TYPE_COLOR: Record<string, string> = {
  user:    'var(--iris-text)',
  iris:    'var(--iris-cyan)',
  success: 'var(--iris-green)',
  error:   'var(--iris-red)',
  memory:  'var(--iris-indigo)',
  system:  'var(--iris-muted)',
}

const TYPE_PREFIX: Record<string, string> = {
  user:    '▶ YOU',
  iris:    '◈ IRIS',
  success: '✓ DONE',
  error:   '✗ ERROR',
  memory:  '◉ MEMORY',
  system:  '· SYS',
}

export default function ChatFeed() {
  const { messages } = useIrisStore()
  const feedRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (feedRef.current) {
      setTimeout(() => {
        if (feedRef.current) {
          feedRef.current.scrollTo({
            top: feedRef.current.scrollHeight,
            behavior: 'smooth'
          })
        }
      }, 50)
    }
  }, [messages])

  return (
    <div className={styles.feed} ref={feedRef}>
      {/* welcome */}
      {messages.length === 0 && (
        <motion.div
          className={styles.welcome}
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 1.8 }}
        >
          <div className={styles.welcomeLogo}>IRIS NEXUS 2.0</div>
          <div className={styles.welcomeSub}>
            AI agent system ready. Type a command below.
          </div>
          <motion.div 
            className={styles.suggestions}
            initial="hidden"
            animate="visible"
            variants={{
              hidden: { opacity: 0 },
              visible: {
                opacity: 1,
                transition: { staggerChildren: 0.15, delayChildren: 2.2 }
              }
            }}
          >
            {['open notepad', 'search the web for AI news', 'list files on desktop', 'run command ipconfig'].map(s => (
              <motion.div 
                key={s} 
                className={styles.suggestion}
                variants={{
                  hidden: { opacity: 0, y: 10 },
                  visible: { opacity: 1, y: 0 }
                }}
                whileHover={{ scale: 1.03, backgroundColor: 'rgba(0, 245, 255, 0.08)', borderColor: 'var(--iris-cyan)' }}
                whileTap={{ scale: 0.96 }}
              >
                {s}
              </motion.div>
            ))}
          </motion.div>
        </motion.div>
      )}

      {/* messages */}
      <AnimatePresence initial={false}>
        {messages.map((msg, i) => (
          <motion.div
            key={msg.id ?? i}
            className={`${styles.msg} ${styles[msg.type] ?? ''}`}
            initial={{ opacity: 0, y: 12, scale: 0.98 }}
            animate={{ opacity: 1, y: 0,  scale: 1 }}
            exit={{ opacity: 0, scale: 0.95 }}
            transition={{ duration: 0.25, ease: 'easeOut' }}
          >
            <span
              className={styles.prefix}
              style={{ color: TYPE_COLOR[msg.type] ?? 'var(--iris-muted)' }}
            >
              {TYPE_PREFIX[msg.type] ?? '·'}
            </span>
            <div className={styles.content}>
              {msg.text}
              {msg.plan && <PlanCard plan={msg.plan} />}
            </div>
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  )
}
