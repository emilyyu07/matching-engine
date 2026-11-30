<script lang="ts">
  import { flash } from './flash'
  import { barFraction } from './ladder'
  import QueueStrip from './QueueStrip.svelte'
  import type { LevelView } from './types'

  let {
    level,
    cumulative,
    side,
    max,
    maxLevel,
    selected = null,
    onselect = () => {},
  }: {
    level: LevelView
    cumulative: number
    side: 'bid' | 'ask'
    max: number
    maxLevel: number
    selected?: number | null
    onselect?: (id: number) => void
  } = $props()
</script>

<div class="row {side}" role="row">
  <span class="price" role="cell">{level.price}</span>
  <span class="queue" role="cell">
    <QueueStrip
      orders={level.orders}
      hidden={level.hidden_orders}
      max={maxLevel}
      {selected}
      {onselect}
    />
  </span>
  <span class="depth" role="cell">
    <span class="bar" aria-hidden="true" style:width="{barFraction(cumulative, max) * 100}%"
    ></span>
    <span class="num" use:flash={level.total}>{level.total}</span>
    <span class="num" use:flash={cumulative}>{cumulative}</span>
  </span>
</div>

<style>
  .row {
    display: grid;
    grid-template-columns: var(--cols);
    align-items: center;
    gap: var(--gap, 1rem);
    height: var(--row-h);
    --side: var(--bid);
    --side-soft: var(--bid-soft);
    --side-strong: var(--bid-strong);
  }
  .row.ask {
    --side: var(--ask);
    --side-soft: var(--ask-soft);
    --side-strong: var(--ask-strong);
  }
  .price {
    font-family: var(--mono);
    font-weight: 500;
    text-align: right;
    color: var(--side);
  }
  .queue {
    min-width: 0;
  }
  .depth {
    position: relative;
    display: grid;
    grid-template-columns: 1fr 1fr;
    height: 1.5rem;
    align-items: center;
    font-family: var(--mono);
  }
  .bar {
    position: absolute;
    inset: 0 0 0 auto;
    background: var(--side-soft);
    border-radius: var(--radius-sm);
    transition: width 200ms ease;
  }
  .num {
    position: relative;
    padding: 0 var(--num-pad, 0.5rem);
    text-align: right;
  }
  .num:first-of-type {
    color: var(--fg);
  }
  .num:last-of-type {
    color: var(--muted);
  }
</style>
