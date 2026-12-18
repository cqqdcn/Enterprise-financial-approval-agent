import { create } from 'zustand'
import type { EventItem } from '../types'

type State = {
  events: EventItem[]
  currentTaskId?: string
  currentExpenseId?: string
  setCurrent: (taskId: string, expenseId: string) => void
  appendEvent: (event: EventItem) => void
  clearEvents: () => void
}

export const useAppStore = create<State>((set) => ({
  events: [],
  setCurrent: (taskId, expenseId) => set({ currentTaskId: taskId, currentExpenseId: expenseId }),
  appendEvent: (event) => set((s) => ({ events: [...s.events, event] })),
  clearEvents: () => set({ events: [] }),
}))
