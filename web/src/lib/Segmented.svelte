<script lang="ts">
  type Option = { value: string; label: string; tone?: 'bid' | 'ask' }

  let {
    options,
    value = $bindable(),
    label,
  }: { options: Option[]; value: string; label: string } = $props()
</script>

<div class="segmented" role="group" aria-label={label}>
  {#each options as option (option.value)}
    <button
      type="button"
      class={option.tone}
      class:on={value === option.value}
      aria-pressed={value === option.value}
      onclick={() => (value = option.value)}
    >
      {option.label}
    </button>
  {/each}
</div>

<style>
  .segmented {
    display: flex;
    padding: 2px;
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    gap: 2px;
  }
  button {
    flex: 1;
    padding: 0.3rem 0.5rem;
    border-radius: 3px;
    color: var(--muted);
    font-size: 0.8125rem;
    transition:
      color 120ms ease,
      background 120ms ease;
  }
  button:hover:not(.on) {
    color: var(--fg);
  }
  button.on {
    color: var(--fg);
    background: rgb(255 255 255 / 0.07);
  }
  button.on.bid {
    color: var(--bid);
    background: var(--bid-soft);
  }
  button.on.ask {
    color: var(--ask);
    background: var(--ask-soft);
  }
</style>
