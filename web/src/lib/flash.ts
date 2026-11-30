/**
 * Svelte action: when the value changes in place, flash the element (mint if it
 * rose, rose if it fell, gold for anything else). The first value is not a change.
 * The animation classes live in app.css and are switched off by `.no-flash` and
 * by prefers-reduced-motion.
 */
export function flash(node: HTMLElement, value: unknown) {
  let previous = value
  return {
    update(next: unknown) {
      if (next === previous) return
      const kind =
        typeof next === 'number' && typeof previous === 'number'
          ? next > previous
            ? 'up'
            : 'down'
          : 'change'
      previous = next
      node.classList.remove('flash-up', 'flash-down', 'flash-change')
      void node.offsetWidth // restart the animation if it is already running
      node.classList.add(`flash-${kind}`)
    },
  }
}
