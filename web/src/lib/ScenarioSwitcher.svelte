<script lang="ts">
  import { onMount } from 'svelte'
  import Card from './Card.svelte'
  import type { Scenario } from './types'

  let {
    scenarios,
    selected,
    onselect,
  }: { scenarios: Scenario[]; selected: string; onselect: (name: string) => void } = $props()

  // Starts open so first-time visitors see there are lessons; once they have
  // picked one it stays collapsed. Storage can be unavailable, so it is optional.
  const KEY = 'touch:scenario-picked'
  let open = $state(true)
  let list = $state<HTMLElement>()
  let toggle = $state<HTMLButtonElement>()

  onMount(() => {
    try {
      if (localStorage.getItem(KEY) === '1') open = false
    } catch {
      /* private window or blocked storage: stay open */
    }
  })

  const index = $derived(Math.max(0, scenarios.findIndex((s) => s.name === selected)))
  const current = $derived(scenarios[index])
  const pad = (n: number) => String(n).padStart(2, '0')

  function remember() {
    try {
      localStorage.setItem(KEY, '1')
    } catch {
      /* ignore */
    }
  }

  function pick(name: string) {
    onselect(name)
    open = false
    remember()
  }

  function step(delta: number) {
    const next = scenarios[index + delta]
    if (next) {
      onselect(next.name)
      remember()
    }
  }

  function toggleOpen() {
    open = !open
    // Bring the current scenario into view inside the scrolling list.
    if (open) {
      requestAnimationFrame(() => {
        const active = list?.querySelector<HTMLElement>('.active')
        if (list && active) list.scrollTop = Math.max(0, active.offsetTop - list.clientHeight / 3)
      })
    }
  }

  function onListKey(event: KeyboardEvent) {
    const items = [...(list?.querySelectorAll('button') ?? [])]
    const at = items.indexOf(document.activeElement as HTMLButtonElement)
    if (event.key === 'ArrowDown') items[Math.min(at + 1, items.length - 1)]?.focus()
    else if (event.key === 'ArrowUp') items[Math.max(at - 1, 0)]?.focus()
    else if (event.key === 'Escape') {
      open = false
      toggle?.focus()
    } else return
    event.preventDefault()
  }
</script>

<Card label="Scenario">
  {#snippet aside()}
    <span class="stepper">
      <button
        class="step"
        aria-label="Previous scenario"
        disabled={index <= 0}
        onclick={() => step(-1)}
      >
        <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M10.5 3L5.5 8l5 5" /></svg>
      </button>
      <span class="count">{pad(index + 1)}/{pad(scenarios.length)}</span>
      <button
        class="step"
        aria-label="Next scenario"
        disabled={index >= scenarios.length - 1}
        onclick={() => step(1)}
      >
        <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M5.5 3l5 5-5 5" /></svg>
      </button>
    </span>
  {/snippet}

  <button
    bind:this={toggle}
    class="current"
    aria-expanded={open}
    aria-controls="scenario-list"
    onclick={toggleOpen}
  >
    <span class="title">{current?.title ?? ''}</span>
    <svg class="chevron" class:flip={open} viewBox="0 0 16 16" aria-hidden="true">
      <path d="M3.5 6l4.5 4.5L12.5 6" />
    </svg>
  </button>

  <div class="drawer" class:open>
    <div
      class="inner"
      id="scenario-list"
      role="group"
      aria-label="Scenarios"
      bind:this={list}
      inert={!open}
    >
      {#each scenarios as s, i (s.name)}
        <button
          class:active={s.name === selected}
          aria-current={s.name === selected ? 'true' : undefined}
          onclick={() => pick(s.name)}
          onkeydown={onListKey}
        >
          <span class="n">{pad(i + 1)}</span>
          <span>{s.title}</span>
        </button>
      {/each}
    </div>
  </div>
</Card>

<style>
  .stepper {
    display: inline-flex;
    align-items: center;
    gap: 0.25rem;
    margin: -0.25rem -0.25rem -0.25rem 0;
  }
  .step {
    display: grid;
    place-items: center;
    width: 1.5rem;
    height: 1.5rem;
    border-radius: var(--radius-sm);
    color: var(--muted);
    transition:
      color 120ms ease,
      background 120ms ease;
  }
  .step:hover:not(:disabled) {
    color: var(--fg);
    background: rgb(255 255 255 / 0.05);
  }
  .step:disabled {
    color: var(--dim);
    cursor: default;
  }
  .count {
    min-width: 3rem;
    color: var(--accent);
    font-family: var(--mono);
    font-size: 0.75rem;
    letter-spacing: 0.04em;
    text-align: center;
  }
  /* The title may wrap onto two lines: it is the one thing you need to read. */
  .current {
    display: flex;
    align-items: flex-start;
    gap: 0.5rem;
    width: calc(100% + 0.5rem);
    margin: 0 -0.25rem;
    padding: 0.4rem 0.25rem;
    border-radius: var(--radius-sm);
    color: var(--fg);
    text-align: left;
    transition: background 120ms ease;
  }
  .current:hover {
    background: rgb(255 255 255 / 0.04);
  }
  .title {
    flex: 1;
    min-width: 0;
    display: -webkit-box;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    overflow: hidden;
    font-size: 0.9375rem;
    line-height: 1.35;
  }
  svg {
    width: 1rem;
    height: 1rem;
    fill: none;
    stroke: currentColor;
    stroke-width: 1.5;
    stroke-linecap: round;
    stroke-linejoin: round;
  }
  .chevron {
    flex: none;
    margin-top: 0.1rem;
    color: var(--muted);
    transition: transform 160ms ease;
  }
  .chevron.flip {
    transform: rotate(180deg);
  }

  /* Height animates without measuring: grid rows go 0fr -> 1fr. */
  .drawer {
    display: grid;
    grid-template-rows: 0fr;
    transition: grid-template-rows 160ms ease;
  }
  .drawer.open {
    grid-template-rows: 1fr;
  }
  .inner {
    min-height: 0;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    gap: 2px;
    margin: 0 -0.25rem;
  }
  /* Tall lists scroll inside the card, so opening it never pushes the order form away. */
  .drawer.open .inner {
    position: relative;
    max-height: 11.5rem;
    margin-top: 0.75rem;
    padding-top: 0.75rem;
    overflow-y: auto;
    border-top: 1px solid var(--hairline);
    scrollbar-width: thin;
    scrollbar-color: var(--border) transparent;
  }
  .inner button {
    display: flex;
    gap: 0.75rem;
    padding: 0.4rem 0.5rem;
    border-left: 2px solid transparent;
    border-radius: var(--radius-sm);
    color: var(--muted);
    font-size: 0.875rem;
    line-height: 1.35;
    text-align: left;
    transition:
      color 120ms ease,
      background 120ms ease;
  }
  .n {
    flex: none;
    color: var(--dim);
    font-family: var(--mono);
    font-size: 0.75rem;
    line-height: 1.55;
  }
  .inner button:hover {
    color: var(--fg);
    background: rgb(255 255 255 / 0.03);
  }
  .inner button.active {
    color: var(--fg);
    border-left-color: var(--accent);
    background: rgb(201 178 124 / 0.06);
  }
  .inner button.active .n {
    color: var(--accent);
  }
</style>
