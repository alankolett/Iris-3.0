import { motion, AnimatePresence } from 'framer-motion'
import { useIrisStore } from '../store'
import styles from './PlanCard.module.css'

interface Props { plan: any }

export default function PlanCard({ plan }: Props) {
  const { currentStep, status } = useIrisStore()
  const steps = plan?.steps ?? []
  if (!steps.length) return null

  return (
    <motion.div
      className={styles.card}
      initial={{ opacity: 0, height: 0 }}
      animate={{ opacity: 1, height: 'auto' }}
      transition={{ duration: 0.3 }}
    >
      <div className={styles.header}>
        <span className={styles.intent}>{plan.intent ?? 'plan'}</span>
        <span className={styles.confidence}>
          {Math.round((plan.confidence ?? 0) * 100)}% confidence
        </span>
      </div>

      <div className={styles.steps}>
        <AnimatePresence>
          {steps.map((step: any, i: number) => {
            const isDone    = status !== 'IDLE' && i < currentStep
            const isCurrent = i === currentStep && status === 'EXECUTING'

            return (
              <motion.div
                key={i}
                className={styles.step}
                initial={{ opacity: 0, x: -8 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.05 }}
              >
                {/* icon */}
                <motion.span
                  className={styles.icon}
                  style={{
                    color: isDone    ? 'var(--iris-green)'  :
                           isCurrent ? 'var(--iris-cyan)'   :
                           'var(--iris-border)',
                  }}
                  animate={isCurrent ? { scale: [1, 1.3, 1] } : {}}
                  transition={{ duration: 0.7, repeat: Infinity }}
                >
                  {isDone ? '✓' : isCurrent ? '◆' : '◇'}
                </motion.span>

                {/* label */}
                <span
                  className={styles.label}
                  style={{
                    color: isDone    ? 'var(--iris-green)' :
                           isCurrent ? 'var(--iris-cyan)'  :
                           'var(--iris-muted)',
                  }}
                >
                  [{step.tool}] {step.description}
                </span>

                {/* pulsing bar for active step */}
                {isCurrent && (
                  <motion.div
                    className={styles.activeBar}
                    animate={{ scaleX: [0, 1] }}
                    transition={{ duration: 1, repeat: Infinity }}
                  />
                )}
              </motion.div>
            )
          })}
        </AnimatePresence>
      </div>
    </motion.div>
  )
}
