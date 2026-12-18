import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { Snapshot } from '../types'

const PANE = 'aibrain'
const TITLE = 'Brain'
const EVERY_MS = 30_000
const RECENT = 8

const EMPTY: Snapshot = { isBrain: false, counts: {}, waiting: [], recent: [], error: null, at: '' }
const snap = atom({ plugin: 'aibrain', key: 'snap' } as const, EMPTY, { shape: 'snap-1' })

// What each count means to the owner, in the order the panel shows them.
const LABELS: [string, string][] = [
  ['approvals', 'waiting for your yes'],
  ['reminders', 'reminders due'],
  ['senses', 'new inputs to take in'],
  ['inbox', 'inbox notes'],
  ['sleep', 'to consolidate'],
  ['decisions', 'decisions to review'],
  ['rehearse', 'pages to practise'],
]

// ctrl+x then a letter, from the prompt: what it types into the box.
const KEYS: Record<string, string> = { 'ctrl+x a': '/ask ', 'ctrl+x c': '/capture ', 'ctrl+x n': '/next' }

function shorten(line: string): string {
  // "2026-12-18 17:20 owner approve page x -> [[x]], reviewed" -> "17:20 owner approve page x"
  const head = (line.split(' -> ')[0] ?? line).replace(/\[\[|\]\]/g, '')
  const m = head.match(/^\d{4}-\d{2}-\d{2} (\d{2}:\d{2}) (.*)$/)
  const text = m ? `${m[1]} ${m[2]}` : head
  return text.length > 70 ? text.slice(0, 69) + '…' : text
}

let root = ''

async function brain($: EngineInterface, args: string[]): Promise<any> {
  const ran = await $.process.run(['brain', ...args], { cwd: root, stdin: '', timeoutMs: 20_000 })
  if (ran.exitCode !== 0) throw new Error(ran.stderr.trim().split('\n').pop() || `brain ${args[0]} failed`)
  return JSON.parse(ran.stdout)
}

async function refresh($: EngineInterface): Promise<void> {
  if (!root) return
  try {
    const counts = await brain($, ['statusline', '--json'])
    const waits = await brain($, ['approve', 'waiting', '--json'])
    const waiting = ['specs', 'steps', 'decisions', 'pages'].flatMap(kind =>
      (waits[kind] ?? []).map((name: string) => `${kind.replace(/s$/, '')} ${name}`),
    )
    const log: string = await $.fs.read(`${root}/hippocampus/log.md`)
    const recent = log
      .split('\n')
      .filter(l => /^\d{4}-\d{2}-\d{2} /.test(l))
      .slice(-RECENT)
      .reverse()
      .map(shorten)
    const now = new Date(await $.clock.now())
    const at = now.toTimeString().slice(0, 5)
    await update($, snap, () => ({ isBrain: true, counts, waiting, recent, error: null, at }))
  } catch (err) {
    const error = err instanceof Error ? err.message : String(err)
    await update($, snap, s => ({ ...s, isBrain: true, error }))
  }
}

async function open($: EngineInterface) {
  return $.ui.open({ id: PANE, title: TITLE })
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({ name: 'brain-panel', description: 'Show the brain panel: what waits, what changed' })
    const cwd: string = await $.session.cwd()
    try {
      await $.fs.stat(`${cwd}/hippocampus/index.md`)
      root = cwd
    } catch {
      root = ''
    }
    if (root) {
      await refresh($)
      $.clock.every(EVERY_MS, () => refresh($))
      void open($)
    }
    return next(e)
  })

  on('command.run', { command: 'brain-panel' }, async $ => {
    if (!root) return { text: 'This folder is not a brain.' }
    await refresh($)
    const opened = await open($)
    return { text: opened.isPlaced ? 'Brain panel open.' : 'Brain panel opens when the window is wider.' }
  })

  // After each reply, so the panel shows what that turn changed.
  on('turn.complete', async ($, e, next) => {
    const done = await next(e)
    void refresh($)
    return done
  })

  on('ui.key', { component: 'Prompt' }, async ($, e, next) => {
    const text = KEYS[e.key]
    if (!text || !root) return next(e)
    await $.prompt.fill({ text, mode: 'replace' })
    return {}
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Text, Button } = $.ui.resolve(e)
    const s = await read($, snap)
    const fill = (text: string) => () => $.prompt.fill({ text, mode: 'replace' })
    const due = LABELS.filter(([k]) => (s.counts[k] ?? 0) > 0)

    return (
      <Box flexDirection="column" gap="sm">
        <Box flexDirection="column">
          <Text bold>Waiting</Text>
          {due.length === 0 && <Text dimColor>Nothing waits.</Text>}
          {due.map(([k, label]) => (
            <Text>
              {s.counts[k]} {label}
            </Text>
          ))}
          {s.waiting.slice(0, 5).map(w => (
            <Text dimColor>  {w}</Text>
          ))}
        </Box>
        <Box flexDirection="column">
          <Text bold>Recent</Text>
          {s.recent.length === 0 && <Text dimColor>Nothing yet.</Text>}
          {s.recent.map(r => (
            <Text dimColor wrap="truncate-end">{r}</Text>
          ))}
        </Box>
        {s.error && <Text color="error">{s.error}</Text>}
        <Box gap="sm">
          <Button key="next" label="Next" hotkey="n" onPress={fill('/next')} />
          <Button key="ask" label="Ask" hotkey="a" onPress={fill('/ask ')} />
          <Button key="capture" label="Capture" hotkey="c" onPress={fill('/capture ')} />
          <Button key="refresh" label="Refresh" hotkey="r" onPress={() => refresh($)} />
        </Box>
        <Text dimColor>
          ctrl+x a ask · ctrl+x c capture · ctrl+x n next{s.at ? ` · ${s.at}` : ''}
        </Text>
      </Box>
    )
  })
}
