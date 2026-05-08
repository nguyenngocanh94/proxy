const $ = (id) => document.getElementById(id);
const urlEl = $('url');
const btn = $('toggle');
const dot = $('dot');
const stateEl = $('state');
const errEl = $('err');

function render(enabled) {
  btn.textContent = enabled ? 'Disable' : 'Enable';
  btn.classList.toggle('on', enabled);
  dot.classList.toggle('on', enabled);
  stateEl.textContent = enabled ? 'Enabled' : 'Disabled';
}

async function load() {
  const { proxyUrl = '', enabled = false, lastError = '' } =
    await chrome.storage.local.get(['proxyUrl', 'enabled', 'lastError']);
  urlEl.value = proxyUrl;
  errEl.textContent = lastError;
  render(enabled);
}

btn.addEventListener('click', async () => {
  errEl.textContent = '';
  const { enabled = false } = await chrome.storage.local.get('enabled');
  const msg = enabled ? { type: 'disable' } : { type: 'enable', url: urlEl.value.trim() };
  const res = await chrome.runtime.sendMessage(msg);
  if (!res?.ok) {
    errEl.textContent = res?.error || 'Unknown error';
    return;
  }
  render(!enabled);
});

load();
