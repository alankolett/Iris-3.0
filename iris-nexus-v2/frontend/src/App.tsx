import { AnimatePresence, motion } from 'framer-motion'
import { Toaster } from 'react-hot-toast'
import { useIrisStore } from './store'
import { useIris } from './hooks/useIris'
import ParticleField   from './components/ParticleField'
import StatusBar       from './components/StatusBar'
import ChatFeed        from './components/ChatFeed'
import CommandInput    from './components/CommandInput'
import ConfirmCard     from './components/ConfirmCard'
import AgentMonitor    from './components/AgentMonitor'
import BootScreen      from './components/BootScreen'
import styles          from './App.module.css'

export default function App() {
  const { status, pendingPlan }  = useIrisStore()
  const { sendCommand, confirm, reject } = useIris()

  // glow color based on state
  const glowVar =
    status === 'EXECUTING' ? 'var(--iris-glow-c)' :
    status === 'SUCCESS'   ? 'var(--iris-glow-g)' :
    status === 'FAILED'    ? 'var(--iris-glow-r)' :
    'var(--iris-glow-v)'

  return (
    <div className={styles.shell} style={{ '--active-glow': glowVar } as React.CSSProperties}>
      {/* animated canvas background */}
      <ParticleField />

      {/* ambient border glow that reacts to state */}
      <motion.div
        className={styles.glowRing}
        animate={{ opacity: status === 'IDLE' ? 0.3 : 0.8 }}
        transition={{ duration: 1.2, ease: 'easeInOut' }}
      />

      {/* boot screen — shows once on load */}
      <BootScreen />

      {/* main UI */}
      <div className={styles.layout}>
        <StatusBar />

        <div className={styles.body}>
          <ChatFeed />
          <AgentMonitor />
        </div>

        <AnimatePresence>
          {pendingPlan && (
            <ConfirmCard
              key="confirm"
              plan={pendingPlan}
              onConfirm={confirm}
              onReject={reject}
            />
          )}
        </AnimatePresence>

        <CommandInput onSend={sendCommand} />
      </div>

      {/* toast notifications */}
      <Toaster
        position="top-right"
        toastOptions={{
          style: {
            background: 'var(--iris-surface)',
            color: 'var(--iris-text)',
            border: '1px solid var(--iris-border)',
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: '12px',
          },
          success: { iconTheme: { primary: 'var(--iris-green)', secondary: 'black' } },
          error:   { iconTheme: { primary: 'var(--iris-red)',   secondary: 'black' } },
        }}
      />
    </div>
  )
}
