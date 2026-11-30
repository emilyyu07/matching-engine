<script lang="ts">
  import type { Snippet } from 'svelte'

  let {
    label,
    meta = '',
    aside,
    children,
  }: { label: string; meta?: string; aside?: Snippet; children: Snippet } = $props()
</script>

<!-- A flat pane: the screen around it draws the hairlines between panes. -->
<section class="pane">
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
  header {
    display: flex;
    justify-content: space-between;
    gap: 1rem;
    padding: 0.875rem 1.25rem 0.625rem;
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
