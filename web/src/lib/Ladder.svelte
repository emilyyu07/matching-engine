<script lang="ts">
  import { asksForDisplay, maxCumulative, maxLevelExtent, spread, withCumulative } from './ladder'
  import LevelRow from './LevelRow.svelte'
  import Touch from './Touch.svelte'
  import type { Snapshot } from './types'

  let { snapshot, last = null }: { snapshot: Snapshot; last?: number | null } = $props()

  const max = $derived(maxCumulative(snapshot))
  const maxLevel = $derived(maxLevelExtent(snapshot))
  const asks = $derived(asksForDisplay(withCumulative(snapshot.asks)))
  const bids = $derived(withCumulative(snapshot.bids))
  const empty = $derived(snapshot.bids.length === 0 && snapshot.asks.length === 0)
</script>

<div class="ladder" role="table" aria-label="Order book">
  <div class="head label" role="row">
    <span class="price" role="columnheader">Price</span>
    <span role="columnheader">Queue</span>
    <span class="depth" role="columnheader"><span>Size</span><span>Total</span></span>
  </div>

  {#if snapshot.hidden_levels.asks > 0}
    <p class="hidden">+{snapshot.hidden_levels.asks} more ask levels</p>
  {/if}
  {#each asks as { level, cumulative } (level.price)}
    <LevelRow {level} {cumulative} side="ask" {max} {maxLevel} />
  {/each}

  <Touch
    bid={snapshot.bids[0]?.price ?? null}
    ask={snapshot.asks[0]?.price ?? null}
    spread={spread(snapshot)}
    {last}
  />

  {#each bids as { level, cumulative } (level.price)}
    <LevelRow {level} {cumulative} side="bid" {max} {maxLevel} />
  {/each}
  {#if snapshot.hidden_levels.bids > 0}
    <p class="hidden">+{snapshot.hidden_levels.bids} more bid levels</p>
  {/if}
  {#if empty}
    <p class="hidden">The book is empty</p>
  {/if}
</div>

<style>
  .ladder {
    --cols: 3.5rem minmax(8rem, 1fr) 10rem;
    /* Room for ~5 levels: the book's height must not jump as you scrub. */
    min-height: 21rem;
  }
  .head {
    display: grid;
    grid-template-columns: var(--cols);
    gap: 1rem;
    padding-bottom: 0.5rem;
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
    padding: 0 0.5rem;
  }
  .hidden {
    margin: 0.25rem 0;
    color: var(--muted);
    font-size: 0.8125rem;
    text-align: center;
  }
</style>
