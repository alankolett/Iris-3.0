import { motion } from 'framer-motion'
import { useIrisStore } from '../store'
import styles from './StatusBar.module.css'

const STATE_COLORS: Record<string, string> = {
  IDLE:      'var(--iris-muted)',
  PLANNING:  'var(--iris-indigo)',
  EXECUTING: 'var(--iris-cyan)',
  SUCCESS:   'var(--iris-green)',
  FAILED:    'var(--iris-red)',
}

export default function StatusBar() {
  const { status, plan, currentStep } = useIrisStore()
  const steps    = plan?.steps ?? []
  const progress = steps.length ? ((currentStep) / steps.length) * 100 : 0
  const color    = STATE_COLORS[status] ?? 'var(--iris-muted)'

  return (
    <div className={styles.bar}>
      {/* left — logo */}
      <div className={styles.logo}>
        IRIS<span>NEXUS</span>
        <span className={styles.version}>2.0</span>
      </div>

      {/* center — progress */}
      <div className={styles.center}>
        {steps.length > 0 && (
          <>
            <span className={styles.stepLabel}>
              STEP {Math.min(currentStep + 1, steps.length)}/{steps.length}
            </span>
            <div className={styles.track}>
              <motion.div
                className={styles.fill}
                style={{ background: color }}
                initial={{ width: 0 }}
                animate={{ width: `${progress}%` }}
                transition={{ duration: 0.4, ease: 'easeOut' }}
              />
            </div>
          </>
        )}
      </div>

      {/* right — state badge */}
      <motion.div
        className={styles.badge}
        style={{ borderColor: color, color }}
        animate={status === 'EXECUTING' ? {
          boxShadow: [`0 0 0px ${color}`, `0 0 12px ${color}`, `0 0 0px ${color}`],
        } : { boxShadow: `0 0 0px ${color}` }}
        transition={{ duration: 1, repeat: Infinity }}
      >
        <motion.span
          className={styles.dot}
          style={{ background: color }}
          animate={status === 'EXECUTING' ? { scale: [1, 1.5, 1] } : { scale: 1 }}
          transition={{ duration: 0.8, repeat: Infinity }}
        />
        {status}
      </motion.div>
    </div>
  )
}
