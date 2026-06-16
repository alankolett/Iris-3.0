import { motion } from 'framer-motion'
import styles from './ConfirmCard.module.css'

interface Props {
  plan: any
  onConfirm: () => void
  onReject: () => void
}

export default function ConfirmCard({ plan, onConfirm, onReject }: Props) {
  return (
    <motion.div
      className={styles.overlay}
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
    >
      <motion.div
        className={styles.card}
        initial={{ scale: 0.9, y: 20 }}
        animate={{ scale: 1, y: 0 }}
        exit={{ scale: 0.9, y: 20 }}
        transition={{ type: 'spring', stiffness: 300, damping: 24 }}
      >
        <div className={styles.header}>
          <span className={styles.icon}>⚠</span>
          <div>
            <div className={styles.title}>CONFIRM ACTION</div>
            <div className={styles.sub}>{plan?.reasoning ?? 'Review before executing'}</div>
          </div>
        </div>

        <div className={styles.steps}>
          {(plan?.steps ?? []).map((step: any, i: number) => (
            <div key={i} className={styles.step}>
              <span className={styles.num}>{i + 1}</span>
              <span className={styles.stepText}>
                [{step.tool}] {JSON.stringify(step.params ?? {}).slice(0, 60)}
              </span>
            </div>
          ))}
        </div>

        <div className={styles.actions}>
          <motion.button
            className={styles.reject}
            onClick={onReject}
            whileTap={{ scale: 0.95 }}
          >
            ✗ CANCEL
          </motion.button>
          <motion.button
            className={styles.confirm}
            onClick={onConfirm}
            whileTap={{ scale: 0.95 }}
          >
            ✓ EXECUTE
          </motion.button>
        </div>
      </motion.div>
    </motion.div>
  )
}
