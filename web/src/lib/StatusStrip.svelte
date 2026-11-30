<script lang="ts">
  import { flash } from './flash'
  import { formatMid, type Stats } from './market'

  let { stats }: { stats: Stats } = $props()

  const dash = (n: number | null) => (n === null ? '—' : String(n))
</script>

<!-- The instrument line. Time here is the sequence number, not a clock. -->
<div class="strip" role="group" aria-label="Market summary">
  <div class="item">
    <span class="label">Seq</span>
    <span class="value" use:flash={stats.seq}>{String(stats.seq).padStart(4, '0')}</span>
  </div>
  <div class="item">
    <span class="label">Mid</span>
    <span class="value" use:flash={stats.mid}>{stats.mid === null ? '—' : formatMid(stats.mid)}</span>
  </div>
  <div class="item">
    <span class="label">Spread</span>
    <span class="value" use:flash={stats.spread}>{dash(stats.spread)}</span>
  </div>
  <div class="item">
    <span class="label">Last</span>
    <span class="value" use:flash={stats.last}>{dash(stats.last)}</span>
  </div>
  <div class="item">
    <span class="label">Vol</span>
    <span class="value" use:flash={stats.volume}>{stats.volume}</span>
  </div>
  <div class="item">
    <span class="label">Trades</span>
    <span class="value" use:flash={stats.trades}>{stats.trades}</span>
  </div>
</div>

<style>
  .strip {
    display: flex;
    overflow-x: auto;
    border-bottom: 1px solid var(--border);
    background: rgb(255 255 255 / 0.015);
  }
  .item {
    display: flex;
    align-items: baseline;
    gap: 0.6rem;
    flex: none;
    padding: 0.55rem 1.25rem;
  }
  .item + .item {
    border-left: 1px solid var(--hairline);
  }
  .value {
    padding: 0 0.2rem;
    font-family: var(--mono);
    font-size: 0.8125rem;
    font-weight: 500;
  }
</style>
