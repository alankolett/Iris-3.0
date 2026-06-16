import { motion, AnimatePresence } from 'framer-motion'
import { useIrisStore } from '../store'
import styles from './AgentMonitor.module.css'

const STATUS_COLOR: Record<string, string> = {
  IDLE:      'var(--iris-muted)',
  PLANNING:  'var(--iris-indigo)',
  EXECUTING: 'var(--iris-cyan)',
  SUCCESS:   'var(--iris-green)',
  FAILED:    'var(--iris-red)',
}

const STATUS_LABEL: Record<string, string> = {
  IDLE:      '◉ STANDBY',
  PLANNING:  '◈ PLANNING',
  EXECUTING: '◆ EXECUTING',
  SUCCESS:   '◉ SUCCESS',
  FAILED:    '◉ FAILED',
}

export default function AgentMonitor() {
  const { status, plan, currentStep, messages } = useIrisStore()

  const steps   = plan?.steps ?? []
  const memHits = messages.filter(m => m.type === 'memory').length

  return (
    <div className={styles.panel}>
      {/* header */}
      <div className={styles.header}>
        <span className={styles.title}>AGENT MONITOR</span>
        <motion.span
          className={styles.statusBadge}
          style={{ color: STATUS_COLOR[status] ?? 'var(--iris-muted)' }}
          animate={{ opacity: [1, 0.6, 1] }}
          transition={{
            duration: status === 'EXECUTING' ? 1 : 999,
            repeat: Infinity,
            ease: 'easeInOut',
          }}
        >
          {STATUS_LABEL[status] ?? status}
        </motion.span>
      </div>

      {/* metrics */}
      <motion.div 
        className={styles.metrics}
        initial="hidden"
        animate="visible"
        variants={{
          hidden: { opacity: 0 },
          visible: { opacity: 1, transition: { staggerChildren: 0.1 } }
        }}
      >
        <Metric label="STATE"    value={status} color={STATUS_COLOR[status]} />
        <Metric label="STEP"     value={steps.length ? `${currentStep + 1}/${steps.length}` : '—'} />
        <Metric label="MEMORY"   value={`${memHits} hits`} color="var(--iris-indigo)" />
        <Metric label="MSGS"     value={String(messages.length)} />
      </motion.div>

      {/* step list */}
      <div className={styles.section}>
        <div className={styles.sectionTitle}>EXECUTION PLAN</div>
        <div className={styles.stepList}>
          <AnimatePresence>
            {steps.length === 0 ? (
              <div className={styles.empty}>Awaiting command...</div>
            ) : steps.map((step: any, i: number) => {
              const isDone    = i < currentStep
              const isCurrent = i === currentStep && status === 'EXECUTING'
              return (
                <motion.div
                  key={i}
                  className={styles.step}
                  initial={{ opacity: 0, x: 20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.06 }}
                >
                  <motion.div
                    className={styles.stepDot}
                    style={{
                      background: isDone    ? 'var(--iris-green)'  :
                                  isCurrent ? 'var(--iris-cyan)'   :
                                  'var(--iris-border)',
                    }}
                    animate={isCurrent ? { scale: [1, 1.4, 1] } : {}}
                    transition={{ duration: 0.8, repeat: Infinity }}
                  />
                  <span
                    className={styles.stepText}
                    style={{
                      color: isDone    ? 'var(--iris-green)' :
                             isCurrent ? 'var(--iris-cyan)'  :
                             'var(--iris-muted)',
                    }}
                  >
                    {step.tool ?? step.action ?? JSON.stringify(step).slice(0, 40)}
                  </span>
                </motion.div>
              )
            })}
          </AnimatePresence>
        </div>
      </div>

      {/* memory section */}
      <div className={styles.section}>
        <div className={styles.sectionTitle}>MEMORY CONTEXT</div>
        <motion.div 
          className={styles.memList}
          initial="hidden"
          animate="visible"
          variants={{
            hidden: { opacity: 0 },
            visible: { opacity: 1, transition: { staggerChildren: 0.1 } }
          }}
        >
          <AnimatePresence>
            {messages
              .filter(m => m.type === 'memory')
              .slice(-3)
              .map((m, i) => (
                <motion.div 
                  key={i} 
                  className={styles.memItem}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, scale: 0.9 }}
                >
                  <motion.span 
                    className={styles.memDot}
                    animate={{ opacity: [0.5, 1, 0.5] }}
                    transition={{ duration: 2, repeat: Infinity }}
                  >◈</motion.span>
                  <span className={styles.memText}>{m.text?.slice(0, 60)}...</span>
                </motion.div>
              ))}
          </AnimatePresence>
          {memHits === 0 && <div className={styles.empty}>No memory recall yet</div>}
        </motion.div>
      </div>
    </div>
  )
}

function Metric({ label, value, color }: { label: string; value: string; color?: string }) {
  return (
    <motion.div 
      className={styles.metric}
      variants={{
        hidden: { opacity: 0, scale: 0.9 },
        visible: { opacity: 1, scale: 1 }
      }}
      whileHover={{ scale: 1.05, backgroundColor: 'rgba(255, 255, 255, 0.03)' }}
    >
      <span className={styles.metricLabel}>{label}</span>
      <span className={styles.metricValue} style={{ color: color ?? 'var(--iris-text)' }}>
        {value}
      </span>
    </motion.div>
  )
}
