<script lang="ts">
  import { segmentWidths } from './ladder'
  import type { OrderView } from './types'

  let {
    orders,
    hidden = 0,
    max,
    selected = null,
    onselect = () => {},
  }: {
    orders: OrderView[]
    hidden?: number
    max: number
    selected?: number | null
    onselect?: (id: number) => void
  } = $props()

  const widths = $derived(segmentWidths(orders, max))
  const describe = (o: OrderView) =>
    `Order ${o.id}: ${o.remaining} of ${o.qty} remaining` +
    (o.remaining < o.qty ? ` (${o.qty - o.remaining} filled)` : '') +
    (o.stp_id !== null ? `, self-trade prevention group ${o.stp_id}` : '')
</script>

<!-- One slot per order, as wide as the order originally was, on a scale shared by
     every level. The coloured part is what is still resting; a dashed outline
     marks what has been filled. The front segment is brighter: it trades first.
     Click a slot to inspect that order. -->
<div class="queue" role="group" aria-label="Queue, front first">
  {#each orders as order, i (order.id)}
    <button
      type="button"
      class="slot"
      class:ghost={widths[i].filled < 1}
      class:selected={selected === order.id}
      style:flex="0 1 {widths[i].slot * 100}%"
      aria-label={describe(order)}
      aria-pressed={selected === order.id}
      title={describe(order)}
      onclick={() => onselect(order.id)}
    >
      <span
        class="seg"
        class:front={i === 0}
        class:stp={order.stp_id !== null}
        style:flex="0 0 {widths[i].filled * 100}%"
      >
        <span class="id">#{order.id}</span>
      </span>
    </button>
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
    padding: 0;
    border-radius: var(--radius-sm);
    text-align: left;
    cursor: pointer;
  }
  .slot:hover .seg {
    filter: brightness(1.35);
  }
  .slot.selected {
    outline: 1.5px solid var(--accent);
    outline-offset: 1px;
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
