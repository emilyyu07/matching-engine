<script lang="ts">
  import Card from './Card.svelte'
  import type { TapeRow } from './market'

  let { rows, total, current }: { rows: TapeRow[]; total: number; current: number } = $props()
</script>

<!-- Time and sales: newest first. The arrow shows who aggressed, not just the colour. -->
<Card label="Tape" meta="{total} {total === 1 ? 'trade' : 'trades'}">
  {#if rows.length === 0}
    <p class="empty">No trades yet</p>
  {:else}
    <div class="head label" aria-hidden="true">
      <span>Seq</span><span>Price</span><span>Qty</span>
    </div>
    <ol>
      {#each rows as row (`${row.seq}:${row.resting}:${row.incoming}:${row.price}:${row.qty}`)}
        <li
          class={row.aggressor}
          class:fresh={row.seq === current}
          aria-label="Step {row.seq}: {row.aggressor} order #{row.incoming} traded {row.qty} at {row.price} against order #{row.resting}"
        >
          <span class="seq">{String(row.seq).padStart(4, '0')}</span>
          <span class="price">{row.aggressor === 'buy' ? '▲' : '▼'} {row.price}</span>
          <span class="qty">{row.qty}</span>
        </li>
      {/each}
    </ol>
  {/if}
</Card>

<style>
  .empty {
    margin: 0;
    color: var(--muted);
    font-size: 0.8125rem;
  }
  .head,
  li {
    display: grid;
    grid-template-columns: 3.25rem 1fr 3rem;
    gap: 0.5rem;
  }
  .head {
    padding-bottom: 0.35rem;
  }
  .head span:last-child,
  .qty {
    text-align: right;
  }
  ol {
    max-height: 13rem;
    margin: 0;
    padding: 0;
    overflow-y: auto;
    list-style: none;
  }
  li {
    padding: 0.15rem 0;
    border-radius: 3px;
    font-family: var(--mono);
    font-size: 0.8125rem;
  }
  .seq {
    color: var(--dim);
  }
  li.buy .price {
    color: var(--bid);
  }
  li.sell .price {
    color: var(--ask);
  }
  li.fresh {
    animation: flash-change 700ms ease-out;
  }
</style>
