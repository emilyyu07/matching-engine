<script lang="ts">
  import { flash } from './flash'

  let {
    bid,
    ask,
    spread,
    last,
  }: { bid: number | null; ask: number | null; spread: number | null; last: number | null } =
    $props()

  const show = (n: number | null) => (n === null ? '—' : String(n))
</script>

<!-- "The touch": best bid and best ask, the only prices that can trade right now. -->
<div class="touch" role="row">
  <div class="quote" role="cell" aria-label="Best bid and best ask">
    <span class="bid" use:flash={bid}>{show(bid)}</span>
    <span class="sep" aria-hidden="true"></span>
    <span class="ask" use:flash={ask}>{show(ask)}</span>
  </div>
  <div class="meta" role="cell">
    <span>Spread <b use:flash={spread}>{show(spread)}</b></span>
    <span>Last <b use:flash={last}>{show(last)}</b></span>
  </div>
</div>

<style>
  .touch {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: baseline;
    gap: 0.5rem 1rem;
    margin: 0.35rem 0;
    padding: 0.5rem 0;
    border-block: 1px solid var(--hairline);
  }
  .quote {
    display: flex;
    align-items: center;
    gap: 0.9rem;
    font-family: var(--mono);
    font-size: 1.5rem;
    font-weight: 500;
    letter-spacing: -0.01em;
  }
  .bid {
    color: var(--bid);
  }
  .ask {
    color: var(--ask);
  }
  .sep {
    width: 1px;
    height: 1.25rem;
    background: var(--border);
  }
  .meta {
    display: flex;
    gap: 1.25rem;
    color: var(--muted);
    font-size: 0.8125rem;
  }
  .meta b {
    margin-left: 0.25rem;
    color: var(--fg);
    font-family: var(--mono);
    font-weight: 500;
  }
</style>
