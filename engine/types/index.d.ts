export type Snapshot = {
  isBrain: boolean
  counts: Record<string, number>
  waiting: string[]
  recent: string[]
  error: string | null
  at: string
}

declare module 'claude-code' {
  interface PluginState {
    'aibrain': { snap: Shaped<Snapshot> }
  }
}
