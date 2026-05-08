let creds = null;

function parseProxyUrl(input) {
  if (!input) throw new Error('Enter a proxy URL');
  const u = new URL(input);
  if (u.protocol !== 'http:') throw new Error('Only http:// is supported');
  if (!u.hostname) throw new Error('Missing host');
  const port = parseInt(u.port || '80', 10);
  if (!Number.isFinite(port) || port < 1 || port > 65535) throw new Error('Invalid port');
  return {
    host: u.hostname,
    port,
    username: decodeURIComponent(u.username || ''),
    password: decodeURIComponent(u.password || ''),
  };
}

function authHandler(details) {
  if (details.isProxy && creds && creds.username) {
    return { authCredentials: { username: creds.username, password: creds.password } };
  }
  return {};
}

function attachAuth() {
  if (!chrome.webRequest.onAuthRequired.hasListener(authHandler)) {
    chrome.webRequest.onAuthRequired.addListener(
      authHandler,
      { urls: ['<all_urls>'] },
      ['blocking']
    );
  }
}

function detachAuth() {
  if (chrome.webRequest.onAuthRequired.hasListener(authHandler)) {
    chrome.webRequest.onAuthRequired.removeListener(authHandler);
  }
}

async function enable(url) {
  const parsed = parseProxyUrl(url);
  await chrome.proxy.settings.set({
    value: {
      mode: 'fixed_servers',
      rules: {
        singleProxy: { scheme: 'http', host: parsed.host, port: parsed.port },
      },
    },
    scope: 'regular',
  });
  creds = { username: parsed.username, password: parsed.password };
  if (creds.username) attachAuth(); else detachAuth();
  await chrome.storage.local.set({
    proxyUrl: url,
    enabled: true,
    username: creds.username,
    password: creds.password,
    lastError: '',
  });
}

async function disable() {
  await chrome.proxy.settings.clear({ scope: 'regular' });
  detachAuth();
  creds = null;
  await chrome.storage.local.set({ enabled: false, lastError: '' });
}

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  (async () => {
    try {
      if (msg?.type === 'enable') {
        await enable(msg.url);
        sendResponse({ ok: true });
      } else if (msg?.type === 'disable') {
        await disable();
        sendResponse({ ok: true });
      } else {
        sendResponse({ ok: false, error: 'Unknown message' });
      }
    } catch (e) {
      await chrome.storage.local.set({ lastError: e.message });
      sendResponse({ ok: false, error: e.message });
    }
  })();
  return true;
});

async function restore() {
  const { enabled, username, password } = await chrome.storage.local.get(
    ['enabled', 'username', 'password']
  );
  if (enabled) {
    creds = { username: username || '', password: password || '' };
    if (creds.username) attachAuth();
  }
}

chrome.runtime.onStartup.addListener(restore);
chrome.runtime.onInstalled.addListener(restore);
restore();
