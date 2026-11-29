<script lang="ts">
  import { segmentWidths } from './ladder'
  import type { OrderView } from './types'

  let { orders, hidden = 0, max }: { orders: OrderView[]; hidden?: number; max: number } = $props()

  const widths = $derived(segmentWidths(orders, max))
  const describe = (o: OrderView) =>
    `Order ${o.id}: ${o.remaining} of ${o.qty} remaining` +
    (o.remaining < o.qty ? ` (${o.qty - o.remaining} filled)` : '') +
    (o.stp_id !== null ? `, STP group ${o.stp_id}` : '')
  const summary = $derived(
    `Queue, front first. ${orders.map(describe).join('. ')}.` +
      (hidden > 0 ? ` ${hidden} more not shown.` : ''),
  )
</script>

<!-- One slot per order, as wide as the order originally was, on a scale shared by
     every level. The coloured part is what is still resting; a dashed outline
     marks what has been filled. The front segment is brighter: it trades first. -->
<div class="queue" role="img" aria-label={summary}>
  {#each orders as order, i (order.id)}
    <span
      class="slot"
      class:ghost={widths[i].filled < 1}
      style:flex="0 1 {widths[i].slot * 100}%"
      title={describe(order)}
    >
      <span
        class="seg"
        class:front={i === 0}
        class:stp={order.stp_id !== null}
        style:flex="0 0 {widths[i].filled * 100}%"
      >
        <span class="id">#{order.id}</span>
      </span>
    </span>
  {/each}
  {#if hidden > 0}<span class="more">+{hidden}</span>{/if}
</div>

<style>
  .queue {
    display: flex;
    gap: 3px;
    align-items: center;
    min-width: 0;
  }
  .slot {
    display: flex;
    min-width: 6px;
    height: 1rem;
    border-radius: var(--radius-sm);
  }
  /* The filled part is drawn as an outline of the order's original size. */
  .slot.ghost {
    box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--side) 38%, transparent);
    background-image: repeating-linear-gradient(
      135deg,
      transparent 0 3px,
      color-mix(in srgb, var(--side) 10%, transparent) 3px 4px
    );
  }
  .seg {
    container-type: inline-size;
    min-width: 6px;
    height: 1rem;
    padding: 0 0.35rem;
    overflow: hidden;
    border-radius: var(--radius-sm);
    background: var(--side-soft);
    font-family: var(--mono);
    font-size: 0.625rem;
    line-height: 1rem;
    color: var(--muted);
    white-space: nowrap;
  }
  .seg.front {
    background: var(--side-strong);
    color: var(--fg);
  }
  .seg.stp {
    box-shadow: inset 0 -2px 0 var(--accent);
  }
  .id {
    display: none;
  }
  /* Show the id only when the segment is wide enough to hold it. */
  @container (min-width: 2.6rem) {
    .id {
      display: inline;
    }
  }
  .more {
    flex: none;
    margin-left: 0.25rem;
    color: var(--muted);
    font-family: var(--mono);
    font-size: 0.6875rem;
  }
</style>
