<script lang="ts">
  import Card from './Card.svelte'
  import { INVALID_ORDERS } from './invalid'
  import { toCommand, type OrderForm } from './order'
  import Segmented from './Segmented.svelte'
  import type { CommandRequest } from './types'

  let {
    busy = false,
    error = null,
    onsubmit,
  }: { busy?: boolean; error?: string | null; onsubmit: (command: CommandRequest) => void } =
    $props()

  let side = $state<OrderForm['side']>('buy')
  let kind = $state<OrderForm['kind']>('limit')
  let price = $state('100')
  let qty = $state('1')
  let stpOn = $state(false)
  let stpId = $state('1')
  let policy = $state<OrderForm['policy']>('cancel_newest')
  let formError = $state<string | null>(null)

  function submit(event: SubmitEvent) {
    event.preventDefault()
    if (busy) return
    const parsed = toCommand({ side, kind, price, qty, stpOn, stpId, policy })
    if ('error' in parsed) {
      formError = parsed.error
      return
    }
    formError = null
    onsubmit(parsed.command)
  }

  function tryInvalid(event: Event) {
    const select = event.currentTarget as HTMLSelectElement
    const chosen = INVALID_ORDERS[Number(select.value)]
    select.value = ''
    if (chosen && !busy) {
      formError = null
      onsubmit(chosen.command)
    }
  }

  const shown = $derived(formError ?? error)
</script>

<Card label="Order">
  <form onsubmit={submit} novalidate>
    <Segmented
      label="Side"
      bind:value={side}
      options={[
        { value: 'buy', label: 'Buy', tone: 'bid' },
        { value: 'sell', label: 'Sell', tone: 'ask' },
      ]}
    />
    <Segmented
      label="Order type"
      bind:value={kind}
      options={[
        { value: 'limit', label: 'Limit' },
        { value: 'market', label: 'Market' },
      ]}
    />

    <div class="fields">
      <label>
        <span class="label">Price</span>
        <input
          inputmode="decimal"
          autocomplete="off"
          bind:value={price}
          disabled={kind === 'market'}
          placeholder={kind === 'market' ? 'Market' : ''}
        />
      </label>
      <label>
        <span class="label">Qty</span>
        <input inputmode="decimal" autocomplete="off" bind:value={qty} />
      </label>
    </div>

    <label class="stp">
      <input type="checkbox" bind:checked={stpOn} />
      <span>Self-trade prevention</span>
    </label>
    {#if stpOn}
      <div class="fields">
        <label>
          <span class="label">Group</span>
          <input inputmode="numeric" autocomplete="off" bind:value={stpId} />
        </label>
        <div class="policy">
          <span class="label">Cancel</span>
          <Segmented
            label="Self-trade policy"
            bind:value={policy}
            options={[
              { value: 'cancel_newest', label: 'Newest' },
              { value: 'cancel_oldest', label: 'Oldest' },
            ]}
          />
        </div>
      </div>
    {/if}

    <button type="submit" class="submit {side}" disabled={busy}>
      {busy ? 'Sending…' : `Place ${side} order`}
    </button>

    <select class="invalid" onchange={tryInvalid} disabled={busy} aria-label="Try an invalid order">
      <option value="">Try an invalid order…</option>
      {#each INVALID_ORDERS as item, i (item.label)}
        <option value={i}>{item.label}</option>
      {/each}
    </select>

    {#if shown}<p class="error" role="alert">{shown}</p>{/if}
  </form>
</Card>

<style>
  form {
    display: grid;
    gap: 0.75rem;
  }
  .fields {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.5rem;
  }
  label:not(.stp) {
    display: grid;
    gap: 0.25rem;
  }
  .policy {
    display: grid;
    gap: 0.25rem;
    align-content: start;
  }
  input:not([type='checkbox']),
  select {
    width: 100%;
    padding: 0.4rem 0.6rem;
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    background: rgb(255 255 255 / 0.03);
    font-family: var(--mono);
    font-size: 0.875rem;
  }
  input:disabled {
    color: var(--dim);
  }
  .stp {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    color: var(--muted);
    font-size: 0.8125rem;
    cursor: pointer;
  }
  .stp input {
    accent-color: var(--accent);
  }
  .submit {
    padding: 0.55rem 0.75rem;
    border: 1px solid;
    border-radius: var(--radius-sm);
    font-weight: 500;
    transition: background 120ms ease;
  }
  .submit.buy {
    color: var(--bid);
    border-color: var(--bid-strong);
    background: var(--bid-soft);
  }
  .submit.sell {
    color: var(--ask);
    border-color: var(--ask-strong);
    background: var(--ask-soft);
  }
  .submit:disabled {
    opacity: 0.5;
    cursor: default;
  }
  select {
    appearance: none;
    color: var(--muted);
    font-family: var(--sans);
    font-size: 0.8125rem;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' fill='none' stroke='%238a919c' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M3.5 6l4.5 4.5L12.5 6'/%3E%3C/svg%3E");
    background-repeat: no-repeat;
    background-position: right 0.5rem center;
    background-size: 1rem;
    cursor: pointer;
  }
  .error {
    margin: 0;
    font-size: 0.8125rem;
  }
</style>
