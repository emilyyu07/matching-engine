<script lang="ts">
  import { onMount } from 'svelte'
  import { getScenarios, run } from './lib/api'
  import Card from './lib/Card.svelte'
  import HintBar from './lib/HintBar.svelte'
  import { findOrder } from './lib/inspect'
  import Inspector from './lib/Inspector.svelte'
  import Ladder from './lib/Ladder.svelte'
  import { outcomeOf } from './lib/ladder'
  import { marketStats, tapeRows } from './lib/market'
  import { narrate } from './lib/narrate'
  import Narration from './lib/Narration.svelte'
  import OrderForm from './lib/OrderForm.svelte'
  import { baseCommands, branch, hasRoom, MAX_HISTORY } from './lib/sandbox'
  import ScenarioSwitcher from './lib/ScenarioSwitcher.svelte'
  import { canShare, decodeShare, encodeShare, type Share } from './lib/share'
  import ShareButton from './lib/ShareButton.svelte'
  import StatusStrip from './lib/StatusStrip.svelte'
  import Tape from './lib/Tape.svelte'
  import Transport from './lib/Transport.svelte'
  import type { CommandRequest, Scenario, Snapshot, Step } from './lib/types'

  const EMPTY: Snapshot = { bids: [], asks: [], hidden_levels: { bids: 0, asks: 0 } }
  const FLASH_KEY = 'touch:flash'

  let scenarios = $state<Scenario[]>([])
  let selected = $state('starting-book')
  let steps = $state<Step[]>([])
  let index = $state(0)
  let error = $state<string | null>(null)
  // Text under each step: a scenario's written caption, or generated for your own orders.
  let notes = $state<string[]>([])
  let sandbox = $state(false)
  let busy = $state(false)
  let submitError = $state<string | null>(null)
  let selectedId = $state<number | null>(null) // the order open in the inspector
  // How many leading steps are still the scenario's own; the rest are your orders.
  let kept = $state(0)
  let ready = $state(false) // the address bar is only rewritten once the first load is done
  let notice = $state<string | null>(null)
  let flashOn = $state(true) // tick flashes are on unless you turned them off

  const scenario = $derived(scenarios.find((s) => s.name === selected))
  const step = $derived(steps[index])
  const stats = $derived(marketStats(steps, index))
  const tape = $derived(tapeRows(steps, index))
  const extraCommands = $derived(steps.slice(kept).map((s) => s.command))
  const shareable = $derived(canShare(kept, extraCommands))
  const pristine = $derived(
    selected === 'starting-book' && extraCommands.length === 0 && index === steps.length - 1,
  )
  // Follows the order through time: it vanishes when filled or cancelled, and
  // comes back if you scrub to a step where it rests.
  const inspected = $derived(
    selectedId !== null && step ? findOrder(step.snapshot, selectedId) : null,
  )

  async function load(name: string) {
    const target = scenarios.find((s) => s.name === name)
    if (!target) return
    try {
      steps = await run(
        target.steps.map((s) => s.command),
        'all',
      )
      notes = target.steps.map((s) => s.caption)
      kept = steps.length
      index = steps.length - 1
      sandbox = false
      submitError = null
      selectedId = null
    } catch (e) {
      error = e instanceof Error ? e.message : String(e)
    }
  }

  // Replay everything up to the current step plus the new order; the server holds
  // no session, so scrubbing back and submitting simply starts a new timeline.
  async function submit(command: CommandRequest) {
    if (busy) return
    if (!hasRoom(steps, index)) {
      submitError = `History is full (${MAX_HISTORY} orders). Pick a scenario to start over.`
      return
    }
    busy = true
    submitError = null
    try {
      const [step] = await run([...baseCommands(steps, index), command], 'last')
      kept = Math.min(kept, index + 1)
      notes = branch(notes, index, narrate(command, step.events))
      steps = branch(steps, index, step)
      index = steps.length - 1
      sandbox = true
    } catch (e) {
      submitError = e instanceof Error ? e.message : String(e)
    } finally {
      busy = false
    }
  }

  // Rebuild a shared book. The server holds no session, so the link carries the
  // orders and the server replays them.
  async function restore(share: Share): Promise<boolean> {
    const target = scenarios.find((s) => s.name === share.scenario)
    if (!target) return false
    const own = target.steps.length
    if (share.extra.length === 0) {
      if (share.index >= own) return false
      selected = share.scenario
      await load(share.scenario)
      index = share.index
      return true
    }
    const k = Math.min(share.kept ?? 0, own)
    try {
      const commands = [...target.steps.slice(0, k).map((s) => s.command), ...share.extra]
      const result = await run(commands, 'all')
      if (share.index >= result.length) return false
      steps = result
      notes = result.map((s, i) => (i < k ? target.steps[i].caption : narrate(s.command, s.events)))
      selected = share.scenario
      kept = k
      index = share.index
      sandbox = true
      selectedId = null
      submitError = null
      return true
    } catch {
      return false
    }
  }

  // True when the address bar held a link that was restored.
  async function applyHash(): Promise<boolean> {
    if (location.hash.length <= 1) return false
    const share = decodeShare(location.hash)
    if (share && (await restore(share))) {
      notice = null
      return true
    }
    notice = 'That link could not be loaded, so this is the starting book instead.'
    return false
  }

  async function onHashChange() {
    if (!(await applyHash())) select('starting-book')
  }

  function toggleOrder(id: number) {
    selectedId = selectedId === id ? null : id
  }

  async function cancel(id: number) {
    await submit({ type: 'cancel', order_id: id })
    if (submitError === null) selectedId = null
  }

  function select(name: string) {
    selected = name
    void load(name)
  }

  function toggleFlash() {
    flashOn = !flashOn
    try {
      localStorage.setItem(FLASH_KEY, flashOn ? '1' : '0')
    } catch {
      /* storage unavailable: the choice just lasts for this visit */
    }
  }

  onMount(async () => {
    try {
      if (localStorage.getItem(FLASH_KEY) === '0') flashOn = false
    } catch {
      /* ignore */
    }
    try {
      scenarios = await getScenarios()
      if (!(await applyHash())) await load(selected)
    } catch (e) {
      error = e instanceof Error ? e.message : String(e)
    }
    ready = true
  })

  // The address bar always holds the current link, so sharing is just copying it.
  $effect(() => {
    if (!ready) return
    let hash = ''
    if (!pristine && shareable) {
      hash = encodeShare({
        scenario: selected,
        index,
        kept: extraCommands.length > 0 ? kept : null,
        extra: extraCommands,
      })
    }
    history.replaceState(null, '', location.pathname + location.search + (hash ? `#${hash}` : ''))
  })
</script>

<svelte:window onhashchange={onHashChange} />

<div class="page">
  <div class="screen" class:no-flash={!flashOn}>
    <header class="titlebar">
      <svg class="mark" viewBox="0 0 22 12" aria-hidden="true">
        <rect x="0" y="1" width="9" height="10" rx="2" fill="var(--bid)" />
        <rect x="13" y="1" width="9" height="10" rx="2" fill="var(--ask)" />
      </svg>
      <h1>Touch</h1>
      <span class="rule" aria-hidden="true"></span>
      <span class="label tagline">Order book simulation</span>
      <span class="end">
        <ShareButton disabled={!shareable} />
        <span class="label mode">
          <span class="mode-pip" class:live={sandbox} aria-hidden="true"></span>
          {sandbox ? 'Sandbox' : 'Replay'}
        </span>
      </span>
    </header>

    <StatusStrip {stats} />

    {#if notice}
      <p class="notice" role="status">
        {notice}
        <button onclick={() => (notice = null)}>Dismiss</button>
      </p>
    {/if}

    {#if error}
      <p class="error failure">Could not reach the server: {error}</p>
    {:else}
      <div class="panes">
        <section class="col rail">
          <ScenarioSwitcher {scenarios} {selected} onselect={select} />
          <OrderForm {busy} error={submitError} onsubmit={submit} />
        </section>

        <section class="col center">
          <Card
            label="Order book / {sandbox ? 'Sandbox' : (scenario?.title ?? '')}"
            meta={steps.length > 0 ? `Step ${index + 1} / ${steps.length}` : ''}
          >
            <Ladder
              snapshot={step?.snapshot ?? EMPTY}
              last={stats.last}
              selected={selectedId}
              onselect={toggleOrder}
            />
          </Card>
          <div class="dock"><Transport {steps} bind:index /></div>
        </section>

        <section class="col side">
          {#if step}
            <Narration
              caption={notes[index] ?? ''}
              events={step.events}
              outcome={outcomeOf(step.events)}
            />
          {/if}
          {#if inspected}
            <Inspector found={inspected} {busy} oncancel={cancel} />
          {/if}
          <Tape rows={tape} total={stats.trades} current={stats.seq} />
        </section>
      </div>
    {/if}

    <HintBar flash={flashOn} ontoggle={toggleFlash} />
  </div>
</div>

<style>
  /* The screen fills the viewport (up to a cap) and sits in the middle of it. */
  .page {
    --pad: clamp(0.5rem, 2.5vw, 2rem);
    display: grid;
    place-items: center;
    min-height: 100vh;
    min-height: 100dvh;
    padding: var(--pad);
  }

  /* One instrument: a single bordered screen, panes divided by hairlines. */
  .screen {
    width: 100%;
    max-width: 100rem;
    overflow: hidden;
    border: 1px solid var(--border);
    border-radius: var(--radius);
    background: var(--surface);
    box-shadow: 0 30px 70px -40px rgb(0 0 0 / 0.9);
  }
  .titlebar {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 0.75rem 1.25rem;
    border-bottom: 1px solid var(--border);
  }
  .mark {
    width: 1.375rem;
    height: 0.75rem;
  }
  h1 {
    margin: 0;
    font-size: 0.9375rem;
    font-weight: 600;
    letter-spacing: 0.28em;
    text-transform: uppercase;
  }
  .rule {
    width: 1px;
    height: 0.875rem;
    background: var(--border);
  }
  .end {
    display: flex;
    align-items: center;
    gap: 1rem;
    margin-left: auto;
  }
  .mode {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
  }
  .notice {
    display: flex;
    justify-content: space-between;
    gap: 1rem;
    margin: 0;
    padding: 0.5rem 1.25rem;
    border-bottom: 1px solid var(--border);
    color: var(--warn);
    font-size: 0.8125rem;
  }
  .notice button {
    color: var(--muted);
    text-decoration: underline;
  }
  .mode-pip {
    width: 0.4375rem;
    height: 0.4375rem;
    border-radius: 50%;
    background: var(--dim);
  }
  .mode-pip.live {
    background: var(--accent);
  }
  .failure {
    margin: 0;
    padding: 1.25rem;
  }

  .panes {
    display: grid;
  }
  .col {
    display: grid;
    align-content: start;
    min-width: 0;
  }
  .col > :global(* + *) {
    border-top: 1px solid var(--border);
  }
  .dock {
    padding: 0.5rem 1.25rem;
  }

  /* Wide: scenarios | book | narration and tape. Narrower: book first, rail last. */
  @media (min-width: 1100px) {
    .screen {
      display: flex;
      flex-direction: column;
      height: min(calc(100vh - 2 * var(--pad)), 60rem);
      height: min(calc(100dvh - 2 * var(--pad)), 60rem);
      min-height: 34rem;
    }
    .panes {
      flex: 1;
      min-height: 0;
      grid-template-columns: 14.5rem minmax(0, 1fr) 21rem;
      grid-template-rows: minmax(0, 1fr);
    }
    .col {
      overflow-y: auto;
    }
    /* The book takes the spare height, its rows centred; the transport stays put. */
    .center {
      display: flex;
      flex-direction: column;
    }
    .center > :global(.pane:first-child) {
      display: flex;
      flex: 1;
      flex-direction: column;
      min-height: 0;
    }
    .center > :global(.pane:first-child .body) {
      display: flex;
      flex: 1;
      flex-direction: column;
    }
    .center > :global(.pane:first-child .body > .ladder) {
      flex: 1;
    }
    .col + .col {
      border-left: 1px solid var(--border);
    }
  }
  @media (max-width: 640px) {
    .titlebar {
      padding: 0.6rem 1rem;
    }
    .rule,
    .tagline {
      display: none;
    }
    .end {
      gap: 0.6rem;
    }
  }
  @media (max-width: 1099px) {
    .col + .col {
      border-top: 1px solid var(--border);
    }
    .center {
      order: -1;
    }
    .rail {
      order: 2;
    }
  }
</style>
