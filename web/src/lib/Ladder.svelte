<script lang="ts">
  import {
    askSlots,
    bidSlots,
    maxCumulative,
    maxLevelExtent,
    overflow,
    SLOTS,
    spread,
    withCumulative,
  } from './ladder'
  import LevelRow from './LevelRow.svelte'
  import Touch from './Touch.svelte'
  import type { Snapshot } from './types'

  let {
    snapshot,
    last = null,
    selected = null,
    onselect = () => {},
  }: {
    snapshot: Snapshot
    last?: number | null
    selected?: number | null
    onselect?: (id: number) => void
  } = $props()

  // Both scales cover only the levels actually drawn.
  const max = $derived(maxCumulative(snapshot, SLOTS))
  const maxLevel = $derived(maxLevelExtent(snapshot, SLOTS))

  // Exactly SLOTS rows per side: the touch sits in the same place for every book.
  const asks = $derived(askSlots(withCumulative(snapshot.asks), SLOTS))
  const bids = $derived(bidSlots(withCumulative(snapshot.bids), SLOTS))
  const moreAsks = $derived(overflow(snapshot.asks.length, snapshot.hidden_levels.asks, SLOTS))
  const moreBids = $derived(overflow(snapshot.bids.length, snapshot.hidden_levels.bids, SLOTS))
  const empty = $derived(snapshot.bids.length === 0 && snapshot.asks.length === 0)
</script>

<div class="ladder" role="table" aria-label="Order book">
  <div class="head label" role="row">
    <span class="price" role="columnheader">Price</span>
    <span role="columnheader">Queue</span>
    <span class="depth" role="columnheader"><span>Size</span><span>Total</span></span>
  </div>

  <div class="rows">
    <p class="more">{moreAsks > 0 ? `+${moreAsks} more ask levels` : ''}</p>
    {#each asks as slot, i (slot ? slot.level.price : `blank-ask-${i}`)}
      {#if slot}
        <LevelRow
          level={slot.level}
          cumulative={slot.cumulative}
          side="ask"
          {max}
          {maxLevel}
          {selected}
          {onselect}
        />
      {:else}
        <div class="blank" aria-hidden="true"></div>
      {/if}
    {/each}

    <Touch
      bid={snapshot.bids[0]?.price ?? null}
      ask={snapshot.asks[0]?.price ?? null}
      spread={spread(snapshot)}
      {last}
    />

    {#each bids as slot, i (slot ? slot.level.price : `blank-bid-${i}`)}
      {#if slot}
        <LevelRow
          level={slot.level}
          cumulative={slot.cumulative}
          side="bid"
          {max}
          {maxLevel}
          {selected}
          {onselect}
        />
      {:else}
        <div class="blank" aria-hidden="true"></div>
      {/if}
    {/each}
    <p class="more">
      {empty ? 'The book is empty' : moreBids > 0 ? `+${moreBids} more bid levels` : ''}
    </p>
  </div>
</div>

<style>
  .ladder {
    --cols: 3.5rem minmax(8rem, 1fr) 10rem;
    --gap: 1rem;
    --num-pad: 0.5rem;
    --row-h: 1.9rem;
    display: flex;
    flex-direction: column;
  }
  /* Spare height goes around the rows; the column header stays at the top. */
  .rows {
    display: flex;
    flex: 1;
    flex-direction: column;
    justify-content: center;
  }
  .head {
    display: grid;
    grid-template-columns: var(--cols);
    gap: var(--gap);
    padding-bottom: 0.25rem;
  }
  .price {
    text-align: right;
  }
  .depth {
    display: grid;
    grid-template-columns: 1fr 1fr;
    text-align: right;
  }
  .depth span {
    padding: 0 var(--num-pad);
  }
  .blank {
    height: var(--row-h);
  }
  /* A phone: tighter columns so Size and Total are not cut off. */
  @media (max-width: 640px) {
    .ladder {
      --cols: 2.75rem minmax(3.5rem, 1fr) 6.5rem;
      --gap: 0.5rem;
      --num-pad: 0.25rem;
    }
  }
  /* A fixed-height line, so "+N more" appearing never moves anything. */
  .more {
    height: 1rem;
    margin: 0;
    color: var(--muted);
    font-size: 0.6875rem;
    line-height: 1rem;
    text-align: center;
  }
</style>
