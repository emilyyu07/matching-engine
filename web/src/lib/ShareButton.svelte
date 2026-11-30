<script lang="ts">
  let { disabled = false }: { disabled?: boolean } = $props()

  let outcome = $state<'idle' | 'copied' | 'failed'>('idle')
  let timer: ReturnType<typeof setTimeout> | undefined

  // The address bar always holds the current link (the page keeps it up to date),
  // so copying it needs no extra state, and still works by hand if the clipboard is blocked.
  async function copy() {
    try {
      await navigator.clipboard.writeText(location.href)
      outcome = 'copied'
    } catch {
      outcome = 'failed'
    }
    clearTimeout(timer)
    timer = setTimeout(() => (outcome = 'idle'), 2000)
  }

  const text = $derived(
    outcome === 'copied' ? 'Link copied' : outcome === 'failed' ? 'Copy it from the address bar' : 'Share',
  )
</script>

<button
  class="share"
  class:done={outcome === 'copied'}
  onclick={copy}
  {disabled}
  title={disabled ? 'Too long to share: links hold at most 300 orders' : 'Copy a link to this exact book'}
>
  <svg viewBox="0 0 16 16" aria-hidden="true">
    <path d="M6.5 9.5l3-3M7 4.5l1-1a2.5 2.5 0 013.5 3.5l-1 1M9 11.5l-1 1A2.5 2.5 0 014.5 9l1-1" />
  </svg>
  <span class="label">{text}</span>
</button>
<span class="sr-only" role="status">{outcome === 'copied' ? 'Link copied' : ''}</span>

<style>
  .share {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    padding: 0.2rem 0.55rem;
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    color: var(--muted);
    transition:
      color 120ms ease,
      border-color 120ms ease;
  }
  .share:hover:not(:disabled) {
    color: var(--fg);
    border-color: var(--dim);
  }
  .share:disabled {
    color: var(--dim);
    cursor: default;
  }
  .share.done {
    color: var(--accent);
    border-color: var(--accent);
  }
  svg {
    width: 0.875rem;
    height: 0.875rem;
    fill: none;
    stroke: currentColor;
    stroke-width: 1.4;
    stroke-linecap: round;
    stroke-linejoin: round;
  }
  .sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
  }
</style>
