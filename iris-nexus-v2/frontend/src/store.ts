import { create } from 'zustand'

export type AgentStatus = 'IDLE' | 'PLANNING' | 'EXECUTING' | 'SUCCESS' | 'FAILED'

export interface IrisMessage {
  id:   string
  type: 'user' | 'iris' | 'success' | 'error' | 'memory' | 'system'
  text: string
  plan?: any
  ts:   number
}

interface IrisState {
  status:      AgentStatus
  plan:        any | null
  pendingPlan: any | null
  currentStep: number
  messages:    IrisMessage[]
  history:     string[]

  setStatus:      (s: AgentStatus) => void
  setPlan:        (p: any | null) => void
  setPendingPlan: (p: any | null) => void
  setCurrentStep: (n: number) => void
  addMessage:     (m: Omit<IrisMessage, 'id' | 'ts'>) => void
  addHistory:     (text: string) => void
  reset:          () => void
}

export const useIrisStore = create<IrisState>((set) => ({
  status:      'IDLE',
  plan:        null,
  pendingPlan: null,
  currentStep: 0,
  messages:    [],
  history:     [],

  setStatus:      (status)      => set({ status }),
  setPlan:        (plan)        => set({ plan, currentStep: 0 }),
  setPendingPlan: (pendingPlan) => set({ pendingPlan }),
  setCurrentStep: (currentStep) => set({ currentStep }),

  addMessage: (m) => set(s => ({
    messages: [...s.messages, { ...m, id: crypto.randomUUID(), ts: Date.now() }],
  })),

  addHistory: (text) => set(s => ({
    history: [text, ...s.history.slice(0, 49)],
  })),

  reset: () => set({ status: 'IDLE', plan: null, pendingPlan: null, currentStep: 0 }),
}))
