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
      <div className={styles.metrics}>
        <Metric label="STATE"    value={status} color={STATUS_COLOR[status]} />
        <Metric label="STEP"     value={steps.length ? `${currentStep + 1}/${steps.length}` : '—'} />
        <Metric label="MEMORY"   value={`${memHits} hits`} color="var(--iris-indigo)" />
        <Metric label="MSGS"     value={String(messages.length)} />
      </div>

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
        <div className={styles.memList}>
          {messages
            .filter(m => m.type === 'memory')
            .slice(-3)
            .map((m, i) => (
              <div key={i} className={styles.memItem}>
                <span className={styles.memDot}>◈</span>
                <span className={styles.memText}>{m.text?.slice(0, 60)}...</span>
              </div>
            ))}
          {memHits === 0 && <div className={styles.empty}>No memory recall yet</div>}
        </div>
      </div>
    </div>
  )
}

function Metric({ label, value, color }: { label: string; value: string; color?: string }) {
  return (
    <div className={styles.metric}>
      <span className={styles.metricLabel}>{label}</span>
      <span className={styles.metricValue} style={{ color: color ?? 'var(--iris-text)' }}>
        {value}
      </span>
    </div>
  )
}
