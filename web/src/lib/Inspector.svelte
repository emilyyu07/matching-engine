<script lang="ts">
  import Card from './Card.svelte'
  import type { Found } from './inspect'

  let {
    found,
    busy = false,
    oncancel,
  }: { found: Found; busy?: boolean; oncancel: (id: number) => void } = $props()

  const filled = $derived(found.order.qty - found.order.remaining)
  const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? '' : 's'}`
</script>

<Card label="Order #{found.order.id}">
  {#snippet aside()}
    <span class="side {found.side}">{found.side} @ {found.price}</span>
  {/snippet}

  <dl>
    <dt class="label">Remaining</dt>
    <dd>
      {found.order.remaining} of {found.order.qty}
      {#if filled > 0}<span class="note">({filled} filled)</span>{/if}
    </dd>

    <dt class="label">Queue</dt>
    <dd>{found.position} of {found.of}{found.position === 1 ? ' · front' : ''}</dd>

    <dt class="label">Ahead</dt>
    <dd>
      {#if found.aheadOrders === 0}
        <span class="note">nothing, it trades first</span>
      {:else}
        {plural(found.aheadQty, 'lot')} in {plural(found.aheadOrders, 'order')}
      {/if}
    </dd>

    {#if found.order.stp_id !== null}
      <dt class="label">Group</dt>
      <dd>self-trade prevention {found.order.stp_id}</dd>
    {/if}
  </dl>

  <button class="cancel" onclick={() => oncancel(found.order.id)} disabled={busy}>
    {busy ? 'Sending…' : `Cancel order #${found.order.id}`}
  </button>
</Card>

<style>
  .side {
    font-family: var(--mono);
  }
  .side.buy {
    color: var(--bid);
  }
  .side.sell {
    color: var(--ask);
  }
  dl {
    display: grid;
    grid-template-columns: 5.5rem 1fr;
    gap: 0.4rem 0.75rem;
    margin: 0 0 1rem;
    align-items: baseline;
  }
  dt,
  dd {
    margin: 0;
  }
  dd {
    font-family: var(--mono);
    font-size: 0.8125rem;
  }
  .note {
    color: var(--muted);
    font-family: var(--sans);
  }
  .cancel {
    width: 100%;
    padding: 0.5rem 0.75rem;
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    color: var(--fg);
    font-weight: 500;
    transition:
      border-color 120ms ease,
      color 120ms ease;
  }
  .cancel:hover:not(:disabled) {
    border-color: var(--warn);
    color: var(--warn);
  }
  .cancel:disabled {
    opacity: 0.5;
    cursor: default;
  }
</style>
