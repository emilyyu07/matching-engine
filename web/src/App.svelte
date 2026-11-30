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
  let flashOn = $state(true) // tick flashes are on unless you turned them off

  const scenario = $derived(scenarios.find((s) => s.name === selected))
  const step = $derived(steps[index])
  const stats = $derived(marketStats(steps, index))
  const tape = $derived(tapeRows(steps, index))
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
      await load(selected)
    } catch (e) {
      error = e instanceof Error ? e.message : String(e)
    }
  })
</script>

<div class="page">
  <div class="screen" class:no-flash={!flashOn}>
    <header class="titlebar">
      <svg class="mark" viewBox="0 0 22 12" aria-hidden="true">
        <rect x="0" y="1" width="9" height="10" rx="2" fill="var(--bid)" />
        <rect x="13" y="1" width="9" height="10" rx="2" fill="var(--ask)" />
      </svg>
      <h1>Touch</h1>
      <span class="rule" aria-hidden="true"></span>
      <span class="label">Order book simulation</span>
      <span class="label mode">
        <span class="mode-pip" class:live={sandbox} aria-hidden="true"></span>
        {sandbox ? 'Sandbox' : 'Replay'}
      </span>
    </header>

    <StatusStrip {stats} />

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
  .page {
    max-width: 84rem;
    margin: 0 auto;
    padding: 2rem 1.5rem 3rem;
  }

  /* One instrument: a single bordered screen, panes divided by hairlines. */
  .screen {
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
  .mode {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    margin-left: auto;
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
    .panes {
      grid-template-columns: 14.5rem minmax(0, 1fr) 21rem;
    }
    .col + .col {
      border-left: 1px solid var(--border);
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
