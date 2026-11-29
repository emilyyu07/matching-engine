<script lang="ts">
  import { onMount } from 'svelte'
  import { getScenarios, run } from './lib/api'
  import type { Scenario, Snapshot } from './lib/types'

  let scenarios = $state<Scenario[]>([])
  let book = $state<Snapshot | null>(null)
  let error = $state<string | null>(null)

  // Placeholder: proves the proxy, the typed client and the server agree.
  onMount(async () => {
    try {
      scenarios = await getScenarios()
      const start = scenarios.find((s) => s.name === 'starting-book')
      if (start) {
        const [last] = await run(
          start.steps.map((s) => s.command),
          'last',
        )
        book = last.snapshot
      }
    } catch (e) {
      error = e instanceof Error ? e.message : String(e)
    }
  })
</script>

<main>
  <h1>Limit order book</h1>
  {#if error}
    <p class="error">Could not reach the server: {error}</p>
  {:else}
    <p>{scenarios.length} scenarios loaded.</p>
    {#if book}
      <p>
        Starting book: best bid {book.bids[0]?.price ?? '-'}, best ask
        {book.asks[0]?.price ?? '-'}.
      </p>
    {/if}
  {/if}
</main>
