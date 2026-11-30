<script lang="ts">
  import { onMount } from 'svelte'
  import { getScenarios, run } from './lib/api'
  import Card from './lib/Card.svelte'
  import Ladder from './lib/Ladder.svelte'
  import { lastTradePrice, outcomeOf } from './lib/ladder'
  import { narrate } from './lib/narrate'
  import Narration from './lib/Narration.svelte'
  import OrderForm from './lib/OrderForm.svelte'
  import { baseCommands, branch, hasRoom, MAX_HISTORY } from './lib/sandbox'
  import ScenarioSwitcher from './lib/ScenarioSwitcher.svelte'
  import Transport from './lib/Transport.svelte'
  import type { CommandRequest, Scenario, Snapshot, Step } from './lib/types'

  const EMPTY: Snapshot = { bids: [], asks: [], hidden_levels: { bids: 0, asks: 0 } }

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

  const scenario = $derived(scenarios.find((s) => s.name === selected))
  const step = $derived(steps[index])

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

  function select(name: string) {
    selected = name
    void load(name)
  }

  onMount(async () => {
    try {
      scenarios = await getScenarios()
      await load(selected)
    } catch (e) {
      error = e instanceof Error ? e.message : String(e)
    }
  })
</script>

<div class="page">
  <header class="brand">
    <svg class="mark" viewBox="0 0 22 12" aria-hidden="true">
      <rect x="0" y="1" width="9" height="10" rx="2" fill="var(--bid)" />
      <rect x="13" y="1" width="9" height="10" rx="2" fill="var(--ask)" />
    </svg>
    <h1>Touch</h1>
    <span class="rule" aria-hidden="true"></span>
    <span class="label">Order book simulation</span>
  </header>

  {#if error}
    <p class="error">Could not reach the server: {error}</p>
  {:else}
    <div class="grid">
      <aside class="rail">
        <ScenarioSwitcher {scenarios} {selected} onselect={select} />
        <OrderForm {busy} error={submitError} onsubmit={submit} />
      </aside>

      <div class="center">
        <Card
          label="Order book / {sandbox ? 'Sandbox' : (scenario?.title ?? '')}"
          meta={steps.length > 0 ? `Step ${index + 1} / ${steps.length}` : ''}
        >
          <Ladder snapshot={step?.snapshot ?? EMPTY} last={lastTradePrice(steps, index)} />
        </Card>
        <div class="dock"><Transport {steps} bind:index /></div>
      </div>

      <aside>
        {#if step}
          <Narration
            caption={notes[index] ?? ''}
            events={step.events}
            outcome={outcomeOf(step.events)}
          />
        {/if}
      </aside>
    </div>
  {/if}
</div>

<style>
  .page {
    max-width: 82rem;
    margin: 0 auto;
    padding: 2rem 1.5rem 3rem;
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    margin-bottom: 1.5rem;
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
  .grid {
    display: grid;
    gap: 1.25rem;
    align-items: start;
  }
  .rail {
    display: grid;
    gap: 1.25rem;
    align-content: start;
  }
  .center {
    display: grid;
    gap: 1rem;
    min-width: 0;
  }
  .dock {
    padding: 0.5rem 1.25rem;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
  }

  /* Wide: scenarios | book | narration. Narrower: book, narration, scenarios. */
  @media (min-width: 1100px) {
    .grid {
      grid-template-columns: 14.5rem minmax(0, 1fr) 21rem;
    }
  }
  @media (max-width: 1099px) {
    .center {
      order: -1;
    }
    .rail {
      order: 2;
    }
  }
</style>
