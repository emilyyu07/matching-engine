<script lang="ts">
  import { outcomeOf } from './ladder'
  import type { Step } from './types'

  let { steps, index = $bindable(0) }: { steps: Step[]; index: number } = $props()

  const STEP_MS = 900
  let playing = $state(false)
  const last = $derived(steps.length - 1)

  // A new scenario stops playback.
  $effect(() => {
    void steps
    playing = false
  })

  $effect(() => {
    if (!playing) return
    const timer = setInterval(() => {
      if (index >= last) playing = false
      else index += 1
    }, STEP_MS)
    return () => clearInterval(timer)
  })

  function togglePlay() {
    if (!playing && index >= last) index = 0
    playing = !playing
  }

  function go(to: number) {
    index = Math.max(0, Math.min(last, to))
  }

  function onKey(event: KeyboardEvent) {
    const target = event.target as HTMLElement
    if (target.closest('input, select, textarea')) return
    if (event.key === 'ArrowRight') go(index + 1)
    else if (event.key === 'ArrowLeft') go(index - 1)
    else if (event.key === ' ' && !target.closest('button, a')) {
      event.preventDefault() // a focused button keeps Space for itself
      togglePlay()
    }
  }
</script>

<svelte:window onkeydown={onKey} />

<div class="transport">
  <div class="buttons" role="group" aria-label="Playback">
    <button aria-label="First step" onclick={() => go(0)} disabled={index <= 0}>
      <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 3h1.5v10H3zM13 3v10L5.5 8z" /></svg>
    </button>
    <button aria-label="Previous step" onclick={() => go(index - 1)} disabled={index <= 0}>
      <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M11.5 3v10L4.5 8z" /></svg>
    </button>
    <button class="play" aria-label={playing ? 'Pause' : 'Play'} onclick={togglePlay}>
      <svg viewBox="0 0 16 16" aria-hidden="true">
        {#if playing}<path d="M4 3h3v10H4zM9 3h3v10H9z" />{:else}<path d="M4.5 3v10L12.5 8z" />{/if}
      </svg>
    </button>
    <button aria-label="Next step" onclick={() => go(index + 1)} disabled={index >= last}>
      <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4.5 3v10L11.5 8z" /></svg>
    </button>
    <button aria-label="Last step" onclick={() => go(last)} disabled={index >= last}>
      <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M11.5 3H13v10h-1.5zM3 3l7.5 5L3 13z" /></svg>
    </button>
  </div>

  <div class="timeline" role="group" aria-label="Steps">
    {#each steps as s, i (s.index)}
      <button
        class="tick {outcomeOf(s.events)}"
        class:current={i === index}
        class:ahead={i > index}
        aria-label="Step {i + 1}: {outcomeOf(s.events)}"
        aria-current={i === index ? 'step' : undefined}
        onclick={() => go(i)}
      ></button>
    {/each}
  </div>
</div>

<style>
  .transport {
    display: flex;
    align-items: center;
    gap: 1.25rem;
    flex-wrap: wrap;
  }
  .buttons {
    display: flex;
    gap: 0.25rem;
  }
  .buttons button {
    display: grid;
    place-items: center;
    width: 2rem;
    height: 2rem;
    border-radius: var(--radius-sm);
    color: var(--muted);
    transition:
      color 120ms ease,
      background 120ms ease;
  }
  .buttons button:hover:not(:disabled) {
    color: var(--fg);
    background: rgb(255 255 255 / 0.05);
  }
  .buttons button:disabled {
    color: var(--dim);
    cursor: default;
  }
  .buttons .play {
    color: var(--accent);
  }
  svg {
    width: 1rem;
    height: 1rem;
    fill: currentColor;
  }
  .timeline {
    display: flex;
    flex: 1;
    flex-wrap: wrap;
    gap: 0.5rem;
    min-width: 8rem;
  }
  .tick {
    width: 0.625rem;
    height: 0.625rem;
    border-radius: 50%;
    background: var(--dot);
    transition:
      opacity 150ms ease,
      box-shadow 150ms ease;
  }
  .tick.trade {
    --dot: var(--accent);
  }
  .tick.rested {
    --dot: var(--dim);
  }
  .tick.cancelled {
    --dot: transparent;
    box-shadow: inset 0 0 0 1.5px var(--muted);
  }
  .tick.rejected {
    --dot: var(--warn);
  }
  .tick.ahead {
    opacity: 0.4;
  }
  .tick.current {
    opacity: 1;
    box-shadow: 0 0 0 2px var(--bg), 0 0 0 3.5px var(--fg);
  }
</style>
