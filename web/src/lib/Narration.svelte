<script lang="ts">
  import Card from './Card.svelte'
  import { describeEvent, type Outcome } from './ladder'
  import type { BookEvent } from './types'

  let {
    caption,
    events,
    outcome,
  }: { caption: string; events: BookEvent[]; outcome: Outcome } = $props()

  const NAME: Record<Outcome, string> = {
    trade: 'Trade',
    rested: 'Rested',
    cancelled: 'Cancelled',
    rejected: 'Rejected',
  }
</script>

<Card label="Narration">
  {#snippet aside()}
    <span class="status {outcome}"><span class="status-pip" aria-hidden="true"></span>{NAME[outcome]}</span>
  {/snippet}

  <p class="caption">{caption}</p>
  <ul class="events" aria-label="Events from this step">
    {#each events as event, i (i)}
      {@const d = describeEvent(event)}
      <li class={event.type}>
        <span class="kind label">{d.label}</span>
        <span class="text">{d.text}</span>
      </li>
    {/each}
  </ul>
</Card>

<style>
  .status {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
  }
  .status-pip {
    width: 0.5rem;
    height: 0.5rem;
    border-radius: 50%;
    background: var(--dot);
  }
  .trade {
    --dot: var(--accent);
  }
  .rested {
    --dot: var(--dim);
  }
  .cancelled {
    --dot: var(--muted);
  }
  .rejected {
    --dot: var(--warn);
  }
  .caption {
    margin: 0 0 1rem;
    min-height: 3rem;
    font-size: 1rem;
    line-height: 1.55;
  }
  .events {
    margin: 0;
    padding: 0.75rem 0 0;
    list-style: none;
    border-top: 1px solid var(--hairline);
  }
  li {
    display: grid;
    grid-template-columns: 5.5rem 1fr;
    gap: 0.5rem;
    padding: 0.2rem 0;
    align-items: baseline;
  }
  .text {
    font-family: var(--mono);
    font-size: 0.8125rem;
  }
</style>
