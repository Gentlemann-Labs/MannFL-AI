// Optional browser integration test. Requires Playwright and an installed Chromium.
// Run: node tests/paste_ui.integration.cjs
// CHROMIUM_PATH may identify a non-default Chromium binary.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

async function main() {
  const launchOptions = { headless: true, args: ['--no-sandbox'] };
  if (process.env.CHROMIUM_PATH) launchOptions.executablePath = process.env.CHROMIUM_PATH;
  const browser = await chromium.launch(launchOptions);
  const page = await browser.newPage();
  const html = fs.readFileSync(path.join(__dirname, '../src/mannfl_ai/web/index.html'), 'utf8');
  let lastSend = null;
  const chat = { id: 'test-chat', title: 'Test song', messages: [] };
  await page.route('http://127.0.0.1:8765/**', async route => {
    const request = route.request();
    const url = new URL(request.url());
    if (url.pathname === '/') return route.fulfill({ status: 200, contentType: 'text/html', body: html });
    const data = {
      '/api/v1/chats': { chats: [chat] },
      '/api/v1/chat': { chat },
      '/api/v1/references': { references: [] },
      '/api/v1/listen/outputs': { outputs: [] },
      '/api/v1/listen/status': { armed: false, seconds_buffered: 0, detail: 'Recorder off' },
      '/api/v1/track-audio/sources': { sources: [] },
      '/api/v1/context': { fl_studio: { connected: true }, ai_configured: true, model: 'mock' },
    };
    if (url.pathname === '/api/v1/chat/send') {
      lastSend = request.postDataJSON();
      return route.fulfill({ json: { chat, capture: null } });
    }
    return route.fulfill({ json: data[url.pathname] || { error: 'Unexpected test route' }, status: data[url.pathname] ? 200 : 404 });
  });
  try {
    await page.goto('http://127.0.0.1:8765/');
    await page.waitForFunction(() => document.querySelector('#chat-title').textContent === 'TEST SONG');
    assert.equal(await page.locator('textarea').count(), 1);
    assert.equal(await page.locator('#screen').count(), 0);
    await page.locator('#question').fill('Help');
    // Pure text must not be intercepted: a real browser will perform its native paste.
    const textAllowed = await page.evaluate(() => {
      const d = new DataTransfer(); d.setData('text/plain', ' text');
      const e = new ClipboardEvent('paste', { clipboardData: d, bubbles: true, cancelable: true });
      return document.querySelector('#question').dispatchEvent(e);
    });
    assert.equal(textAllowed, true);
    assert.equal(await page.locator('#question').inputValue(), 'Help');
    // Include text with image to verify the handler does not swallow accompanying text.
    const pasteImage = () => page.evaluate(async () => {
      const c = document.createElement('canvas'); c.width = 40; c.height = 30;
      const ctx = c.getContext('2d'); ctx.fillStyle = '#f00'; ctx.fillRect(0, 0, 40, 30);
      const blob = await new Promise(resolve => c.toBlob(resolve, 'image/png'));
      const transfer = new DataTransfer();
      transfer.setData('text/plain', ' image');
      transfer.items.add(new File([blob], 'screenshot.png', { type: 'image/png' }));
      const event = new ClipboardEvent('paste', { clipboardData: transfer, bubbles: true, cancelable: true });
      const textarea = document.querySelector('#question'); textarea.selectionStart = textarea.selectionEnd = textarea.value.length;
      textarea.dispatchEvent(event);
    });
    await pasteImage();
    await page.locator('#paste-chip').waitFor({ state: 'visible' });
    assert.equal(await page.locator('#question').inputValue(), 'Help image');
    assert.match(await page.locator('#paste-preview').getAttribute('src'), /^data:image\/jpeg;base64,/);
    await page.locator('#remove-image').click();
    assert.equal(await page.locator('#paste-chip').isVisible(), false);
    await pasteImage();
    await page.locator('#paste-chip').waitFor({ state: 'visible' });
    await page.locator('#send').click();
    await page.waitForFunction(() => document.querySelector('#question').value === '');
    assert.equal(lastSend.image.mime_type, 'image/jpeg');
    assert.deepEqual([...Buffer.from(lastSend.image.data, 'base64').subarray(0, 3)], [0xff, 0xd8, 0xff]);
    assert.equal(await page.locator('#paste-chip').isVisible(), false);
    console.log('Synthetic clipboard image integration passed.');
  } finally { await browser.close(); }
}
main().catch(e => { console.error(e); process.exitCode = 1; });
