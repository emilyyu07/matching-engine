<script lang="ts">
  let { flash, ontoggle }: { flash: boolean; ontoggle: () => void } = $props()

  function onKey(event: KeyboardEvent) {
    const target = event.target as HTMLElement
    if (target.closest('input, select, textarea')) return
    if (event.metaKey || event.ctrlKey || event.altKey) return
    if (event.key.toLowerCase() === 'f') ontoggle()
  }
</script>

<svelte:window onkeydown={onKey} />

<footer class="hints">
  <span class="hint"><kbd>←</kbd><kbd>→</kbd> step</span>
  <span class="hint"><kbd>Space</kbd> play</span>
  <button class="hint" aria-pressed={flash} onclick={ontoggle}>
    <kbd>F</kbd> flash <b class:on={flash}>{flash ? 'on' : 'off'}</b>
  </button>
  <span class="note">Priority is sequence, not time</span>
</footer>

<style>
  .hints {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.5rem 1.5rem;
    padding: 0.55rem 1.25rem;
    border-top: 1px solid var(--border);
    background: rgb(255 255 255 / 0.015);
    color: var(--muted);
    font-size: 0.75rem;
  }
  .hint {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
  }
  button.hint:hover {
    color: var(--fg);
  }
  kbd {
    min-width: 1.25rem;
    padding: 0.05rem 0.35rem;
    border: 1px solid var(--border);
    border-radius: 3px;
    color: var(--fg);
    font-family: var(--mono);
    font-size: 0.6875rem;
    text-align: center;
  }
  b {
    color: var(--dim);
    font-weight: 500;
  }
  b.on {
    color: var(--accent);
  }
  .note {
    margin-left: auto;
    color: var(--dim);
  }
</style>
