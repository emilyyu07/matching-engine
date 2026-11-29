<script lang="ts">
  import type { Snippet } from 'svelte'

  let {
    label,
    meta = '',
    aside,
    children,
  }: { label: string; meta?: string; aside?: Snippet; children: Snippet } = $props()
</script>

<section class="card">
  <header>
    <span class="label name">{label}</span>
    {#if aside}
      <span class="label meta">{@render aside()}</span>
    {:else if meta}
      <span class="label meta">{meta}</span>
    {/if}
  </header>
  <div class="body">{@render children()}</div>
</section>

<style>
  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    box-shadow: inset 0 1px 0 rgb(255 255 255 / 0.03);
  }
  header {
    display: flex;
    justify-content: space-between;
    gap: 1rem;
    padding: 1rem 1.25rem 0.75rem;
  }
  .name {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .meta {
    flex: none;
  }
  .body {
    padding: 0 1.25rem 1.25rem;
  }
</style>
