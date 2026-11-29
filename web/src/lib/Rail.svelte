<script lang="ts">
  import Card from './Card.svelte'
  import type { Scenario } from './types'

  let {
    scenarios,
    selected,
    onselect,
  }: { scenarios: Scenario[]; selected: string; onselect: (name: string) => void } = $props()
</script>

<Card label="Scenarios">
  <nav aria-label="Scenarios">
    {#each scenarios as s (s.name)}
      <button
        class:active={s.name === selected}
        aria-current={s.name === selected ? 'true' : undefined}
        onclick={() => onselect(s.name)}
      >
        {s.title}
      </button>
    {/each}
  </nav>
</Card>

<style>
  nav {
    display: flex;
    flex-direction: column;
    gap: 2px;
    margin: 0 -0.5rem;
  }
  button {
    padding: 0.4rem 0.5rem 0.4rem 0.75rem;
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
  button:hover {
    color: var(--fg);
    background: rgb(255 255 255 / 0.03);
  }
  button.active {
    color: var(--fg);
    border-left-color: var(--accent);
    background: rgb(201 178 124 / 0.06);
  }
</style>
