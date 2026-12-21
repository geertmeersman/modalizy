const MODALIZY_I18N = {
  nl: {
    card_status: 'Kaartstatus',
    available_budget: 'Beschikbaar budget',
    budget_total: 'Totaal budget',
    payment_frequency: 'Betalingsfrequentie',
    category: 'Categorie',
    active_services: 'Actieve diensten',
    last_transaction: 'Laatste transactie',
    recent_transactions: 'Recente transacties',
    date: 'Datum',
    service: 'Dienst',
    amount: 'Bedrag',
    connected: 'Actief',
    disconnected: 'Inactief',
  },
  en: {
    card_status: 'Card status',
    available_budget: 'Available budget',
    budget_total: 'Total budget',
    payment_frequency: 'Payment frequency',
    category: 'Category',
    active_services: 'Active services',
    last_transaction: 'Last transaction',
    recent_transactions: 'Recent transactions',
    date: 'Date',
    service: 'Service',
    amount: 'Amount',
    connected: 'Active',
    disconnected: 'Inactive',
  },
  fr: {
    card_status: 'Statut de la carte',
    available_budget: 'Budget disponible',
    budget_total: 'Budget total',
    payment_frequency: 'Fréquence de paiement',
    category: 'Catégorie',
    active_services: 'Services actifs',
    last_transaction: 'Dernière transaction',
    recent_transactions: 'Transactions récentes',
    date: 'Date',
    service: 'Service',
    amount: 'Montant',
    connected: 'Actif',
    disconnected: 'Inactif',
  },
};

function _esc(str) {
  return String(str ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

function _t(hass, key) {
  const lang = (hass?.locale?.language || 'nl').slice(0, 2).toLowerCase();
  return (MODALIZY_I18N[lang] || MODALIZY_I18N.nl)[key] || MODALIZY_I18N.nl[key] || key;
}

function _formatDate(str, hass) {
  if (!str) return '';
  const lang = hass?.locale?.language || 'nl-BE';
  let d;
  if (/^\d{2}\/\d{2}\/\d{4}$/.test(str)) {
    const [day, month, year] = str.split('/');
    d = new Date(`${year}-${month}-${day}`);
  } else {
    d = new Date(str);
  }
  if (isNaN(d)) return str;
  return d.toLocaleDateString(lang, { day: '2-digit', month: '2-digit', year: 'numeric' });
}

class ModalizyCard extends HTMLElement {
  set hass(hass) {
    const old = this._hass;
    this._hass = hass;
    if (!old || this._hasChanged(old, hass)) this._render();
  }

  setConfig(config) {
    this._config = config;
    this._render();
  }

  _entities(hass) {
    const budgets = [], statuses = [], transactions = [];
    for (const id of Object.keys(hass.states || {})) {
      if (id.startsWith('sensor.modalizy_') && id.endsWith('_available_budget')) budgets.push(id);
      else if (id.startsWith('binary_sensor.modalizy_') && id.endsWith('_card_status')) statuses.push(id);
      else if (id.startsWith('sensor.modalizy_') && id.endsWith('_last_transaction_amount')) transactions.push(id);
    }
    return { budgets, statuses, transactions };
  }

  _hasChanged(old, hass) {
    const e = this._entities(hass);
    return [...e.budgets, ...e.statuses, ...e.transactions].some(id => old.states[id] !== hass.states[id]);
  }

  _s(id) { return this._hass?.states[id]?.state ?? null; }
  _a(id, attr) { return this._hass?.states[id]?.attributes?.[attr] ?? null; }

  _moreInfo(id) {
    if (!id) return;
    this.dispatchEvent(new CustomEvent('hass-more-info', { detail: { entityId: id }, bubbles: true, composed: true }));
  }

  _render() {
    if (!this._hass || !this._config) return;
    const t = k => _t(this._hass, k);
    const maxTx = Number(this._config.max_transactions ?? 5);
    const { budgets, statuses, transactions } = this._entities(this._hass);

    const cardsHtml = budgets.map(budgetId => {
      const cardNumber = this._a(budgetId, 'card_number') || '';
      const statusId = statuses.find(id => id.includes(cardNumber.replace(/\s/g, ''))) || statuses[0];
      const isActive = this._s(statusId) === 'on';
      const budget = this._s(budgetId);
      const budgetTotal = this._a(budgetId, 'budget_total');
      const category = this._a(budgetId, 'category') || '';
      const frequency = this._a(budgetId, 'payment_frequency') || '';
      const services = this._a(budgetId, 'active_services') || [];
      const pct = budget != null && budgetTotal ? Math.round((Number(budget) / Number(budgetTotal)) * 100) : null;
      const pctColor = pct == null ? 'var(--primary-color)' : pct < 20 ? 'var(--error-color, #e05c6a)' : pct < 50 ? 'var(--warning-color, #ff9800)' : 'var(--success-color, #4caf50)';

      return `
        <div class="card-block">
          <div class="card-header">
            <div class="card-number-wrap">
              <ha-icon icon="mdi:credit-card-outline" style="--mdc-icon-size:18px;color:var(--primary-color);"></ha-icon>
              <span class="card-number">${_esc(cardNumber)}</span>
            </div>
            <div class="status-badge ${isActive ? 'active' : 'inactive'}" data-status-id="${_esc(statusId || '')}">
              <ha-icon icon="${isActive ? 'mdi:check-circle' : 'mdi:close-circle'}" style="--mdc-icon-size:13px;"></ha-icon>
              ${isActive ? t('connected') : t('disconnected')}
            </div>
          </div>
          ${category ? `<div class="category">${_esc(category)}</div>` : ''}
          <div class="budget-row" data-budget-id="${_esc(budgetId)}">
            <div class="budget-amounts">
              <span class="budget-avail" style="color:${pctColor};">€ ${budget != null ? Number(budget).toFixed(2) : '—'}</span>
              ${budgetTotal ? `<span class="budget-sep">/</span><span class="budget-total">€ ${Number(budgetTotal).toFixed(2)}</span>` : ''}
              ${frequency ? `<span class="budget-freq">${_esc(frequency)}</span>` : ''}
            </div>
            ${pct != null ? `
            <div class="progress-bar">
              <div class="progress-fill" style="width:${pct}%;background:${pctColor};"></div>
            </div>` : ''}
          </div>
          ${services.length > 0 ? `
          <div class="services">
            ${services.map(s => `<span class="service-chip"><ha-icon icon="mdi:check" style="--mdc-icon-size:11px;"></ha-icon>${_esc(s)}</span>`).join('')}
          </div>` : ''}
        </div>`;
    }).join('');

    const transactionHtml = transactions.map(txId => {
      const amount = this._s(txId);
      const date = this._a(txId, 'date') || '';
      const service = this._a(txId, 'service') || '';
      const recent = this._a(txId, 'recent_transactions') || [];

      return `
        <div class="section">
          <div class="section-title">${t('recent_transactions')}</div>
          ${recent.slice(0, maxTx).map((tx, i) => `
          <div class="tx-row ${i === 0 ? 'tx-first' : ''}" ${i === 0 ? `data-tx-id="${_esc(txId)}"` : ''}>
            <div class="tx-info">
              <div class="tx-service">${_esc(tx.service || '')}</div>
              <div class="tx-date">${_formatDate(tx.date, this._hass)}</div>
            </div>
            <div class="tx-amount">€ ${tx.amount != null ? Number(tx.amount).toFixed(2) : '—'}</div>
          </div>`).join('')}
        </div>`;
    }).join('');

    this.innerHTML = `
      <ha-card>
        <style>
          ha-card {
            background: var(--card-background-color);
            color: var(--primary-text-color);
            font-family: var(--paper-font-body1_-_font-family);
            overflow: hidden;
            border-radius: var(--ha-card-border-radius, 12px);
          }
          .header {
            display: flex; align-items: center; gap: 12px;
            padding: 14px 16px;
            border-bottom: 1px solid var(--divider-color);
          }
          .logo-wrap {
            width: 46px; height: 46px; border-radius: 50%; flex-shrink: 0;
            display: flex; align-items: center; justify-content: center;
            background: #1a3a6b;
          }
          .header-text { flex: 1; }
          .header-name { font-size: 1.1em; font-weight: 700; }
          .header-sub { font-size: 0.8em; color: var(--secondary-text-color); margin-top: 1px; }
          .card-block {
            padding: 12px 16px;
            border-bottom: 1px solid var(--divider-color);
          }
          .card-block:last-of-type { border-bottom: none; }
          .card-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 4px; }
          .card-number-wrap { display: flex; align-items: center; gap: 6px; }
          .card-number { font-size: 0.85em; font-weight: 600; }
          .status-badge {
            display: flex; align-items: center; gap: 3px;
            font-size: 0.72em; font-weight: 600; padding: 2px 7px;
            border-radius: 10px; cursor: pointer;
          }
          .status-badge.active { background: rgba(76,175,80,0.15); color: var(--success-color, #4caf50); }
          .status-badge.inactive { background: rgba(224,92,106,0.15); color: var(--error-color, #e05c6a); }
          .category { font-size: 0.75em; color: var(--secondary-text-color); margin-bottom: 8px; }
          .budget-row { cursor: pointer; }
          .budget-amounts { display: flex; align-items: baseline; gap: 4px; margin-bottom: 6px; }
          .budget-avail { font-size: 1.4em; font-weight: 700; }
          .budget-sep { color: var(--secondary-text-color); }
          .budget-total { font-size: 0.9em; color: var(--secondary-text-color); }
          .budget-freq { font-size: 0.72em; color: var(--secondary-text-color); margin-left: 6px; }
          .progress-bar {
            height: 5px; background: var(--secondary-background-color);
            border-radius: 3px; overflow: hidden; margin-bottom: 8px;
          }
          .progress-fill { height: 100%; border-radius: 3px; transition: width 0.3s; }
          .services { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 4px; }
          .service-chip {
            display: flex; align-items: center; gap: 3px;
            font-size: 0.72em; padding: 2px 7px; border-radius: 10px;
            background: var(--secondary-background-color);
            color: var(--secondary-text-color);
          }
          .section { padding: 10px 16px; }
          .section-title {
            font-size: 0.72em; font-weight: 700; color: var(--secondary-text-color);
            text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 8px;
          }
          .tx-row {
            display: flex; align-items: center; justify-content: space-between;
            padding: 5px 0; border-bottom: 1px solid var(--divider-color);
          }
          .tx-row:last-child { border-bottom: none; }
          .tx-first { cursor: pointer; }
          .tx-first:hover { filter: brightness(1.05); }
          .tx-info { flex: 1; }
          .tx-service { font-size: 0.85em; font-weight: 500; }
          .tx-date { font-size: 0.75em; color: var(--secondary-text-color); }
          .tx-amount { font-size: 0.9em; font-weight: 600; color: var(--primary-color); }
        </style>

        <div class="header">
          <div class="logo-wrap">
            <img src="/modalizy/modalizy-icon.png" alt="Modalizy" style="width:30px;height:30px;object-fit:contain;border-radius:50%;" onerror="this.style.display='none';">
          </div>
          <div class="header-text">
            <div class="header-name">Modalizy</div>
            <div class="header-sub">${budgets.length} card${budgets.length !== 1 ? 's' : ''}</div>
          </div>
        </div>

        ${cardsHtml}
        ${transactionHtml}
      </ha-card>
    `;

    this.querySelectorAll('.budget-row').forEach(el => {
      el.addEventListener('click', () => this._moreInfo(el.dataset.budgetId));
    });
    this.querySelectorAll('.status-badge').forEach(el => {
      el.addEventListener('click', e => { e.stopPropagation(); this._moreInfo(el.dataset.statusId); });
    });
    this.querySelectorAll('.tx-first').forEach(el => {
      el.addEventListener('click', () => this._moreInfo(el.dataset.txId));
    });
  }

  getCardSize() { return 4; }
  static getStubConfig() { return { max_transactions: 5 }; }

  static getConfigElement() {
    return document.createElement('modalizy-card-editor');
  }
}

class ModalizyCardEditor extends HTMLElement {
  set hass(hass) { this._hass = hass; }

  setConfig(config) {
    this._config = config;
    this._render();
  }

  _render() {
    const max = this._config?.max_transactions ?? 5;
    this.innerHTML = `
      <div style="padding:16px;display:flex;flex-direction:column;gap:12px;">
        <div>
          <label style="font-size:0.85em;color:var(--secondary-text-color);display:block;margin-bottom:4px;">Max transactions (1–10)</label>
          <input type="number" min="1" max="10" value="${max}" id="max-tx"
            style="width:60px;padding:4px 8px;border:1px solid var(--divider-color);border-radius:6px;background:var(--card-background-color);color:var(--primary-text-color);font-size:1em;">
        </div>
      </div>
    `;
    this.querySelector('#max-tx').addEventListener('change', e => {
      const val = Math.min(10, Math.max(1, parseInt(e.target.value) || 5));
      this.dispatchEvent(new CustomEvent('config-changed', { detail: { config: { ...this._config, max_transactions: val } }, bubbles: true, composed: true }));
    });
  }
}

const MODALIZY_CARD_VERSION = 'v1.0.0';
customElements.define('modalizy-card', ModalizyCard);
customElements.define('modalizy-card-editor', ModalizyCardEditor);
console.info(`%c MODALIZY-CARD %c ${MODALIZY_CARD_VERSION} `, 'color:#fff;background:#1a3a6b;font-weight:700;', 'color:#1a3a6b;background:#e8edf5;font-weight:700;');

window.customCards = window.customCards || [];
if (!window.customCards.find(c => c.type === 'modalizy-card')) {
  window.customCards.push({
    type: 'modalizy-card',
    name: 'Modalizy Card',
    description: 'Toont kaartbudget, status en transacties van je Modalizy account.',
  });
}
