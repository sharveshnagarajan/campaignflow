/* eslint no-use-before-define: ["error", { "functions": false }] */
/* eslint-disable no-alert -- Explicit confirmation for destructive actions. */
const $ = (id) => document.getElementById(id);
let token = '';
let org = '';
let role = '';
let busy = false;
let assets = [];
let metrics = [];
const imageUrls = new Map();
function clearImages() { imageUrls.forEach((url) => URL.revokeObjectURL(url)); imageUrls.clear(); }
const notice = (message) => { $('notice').textContent = message; };
async function api(path, method = 'GET', data = undefined) {
  const response = await fetch(`/api/v1${path}`, {
    method,
    headers: { 'Content-Type': 'application/json', 'X-CF-CSRF': '1', ...(token && token !== 'cookie' ? { Authorization: `Bearer ${token}` } : {}) },
    ...(data ? { body: JSON.stringify(data) } : {}),
  });
  if (response.status === 401 && token) reset();
  if (!response.ok) {
    const result = await response.json().catch(() => ({}));
    throw new Error(typeof result.detail === 'string' ? result.detail : `Request failed (${response.status})`);
  }
  return response.status === 204 ? null : response.json();
}
function clearPrivateFields() {
  $('workspace').querySelectorAll('form').forEach((form) => form.reset());
  $('media-file').value = '';
  $('retention-days').value = '365';
  $('campaign').elements.brand_id.replaceChildren();
  $('brand-count').textContent = '0';
  $('campaign-count').textContent = '0';
  ['lead-list', 'audit-list', 'member-list', 'analytics-report', 'analytics-filter'].forEach((id) => $(id).replaceChildren());
  metrics = [];
}
function reset() {
  clearPrivateFields();
  token = ''; org = ''; role = ''; closeBuilder();
  $('auth').hidden = false; $('workspace').hidden = true; $('logout').hidden = true; $('revoke-all').hidden = true; $('security').hidden = true; $('member-list').replaceChildren(); $('audit-list').replaceChildren();
  clearImages(); assets = []; $('media-list').replaceChildren(); $('media').hidden = true;
  metrics = []; $('analytics-report').replaceChildren(); $('analytics-filter').replaceChildren(); $('analytics').hidden = true;
  $('lead-list').replaceChildren(); $('leads').hidden = true;
  $('login').elements.email.focus();
  $('org').replaceChildren(); $('brand-list').replaceChildren(); $('campaign-list').replaceChildren();
}
async function run(task) {
  if (busy) return;

  busy = true; notice('Loading…');
  const buttons = [...document.querySelectorAll('button:enabled')];
  buttons.forEach((b) => { b.disabled = true; });
  $('org').disabled = true;
  try {
    await task();
    if ($('notice').textContent === 'Loading…') notice('Ready');
  } catch (error) {
    notice(error.message);
    $('notice').focus();
  } finally { busy = false; $('org').disabled = false; buttons.forEach((b) => { b.disabled = false; }); }
}
const values = (form) => Object.fromEntries(new FormData(form));
function option(value, label) { const el = document.createElement('option'); el.value = value; el.textContent = label; return el; }
function item(list, label) { const el = document.createElement('li'); el.textContent = label; list.append(el); return el; }
function action(parent, label, handler) { const button = document.createElement('button'); button.textContent = label; button.type = 'button'; button.addEventListener('click', () => run(handler)); parent.append(button); }
const base = () => `/organizations/${org}`;
async function organizations() {
  const rows = await api('/organizations');
  $('org').replaceChildren(option('', 'Select organization'));
  rows.forEach((row) => { const el = option(row.id, row.name); el.dataset.role = row.role; el.dataset.slug = row.slug; $('org').append(el); });
  $('org').value = rows.some((row) => String(row.id) === org) ? org : String(rows[0]?.id || '');
  await selectOrg();
}
async function selectOrg() {
  clearPrivateFields();
  closeBuilder(); org = $('org').value; role = $('org').selectedOptions[0]?.dataset.role || '';
  await refresh();
}
async function refresh() {
  closeBuilder();
  $('brand-list').replaceChildren(); $('campaign-list').replaceChildren();
  $('brand-count').textContent = '0'; $('campaign-count').textContent = '0';
  const select = $('campaign').elements.brand_id; select.replaceChildren();
  const manager = ['owner', 'admin'].includes(role);
  const editor = manager || role === 'author';
  const reviewer = manager || role === 'reviewer';
  clearImages(); assets = []; $('media-list').replaceChildren(); $('media').hidden = !org || !editor;
  if (org && editor) await loadMedia();
  $('lead-list').replaceChildren(); $('leads').hidden = !org || !manager;
  if (org && manager) await loadLeads();
  metrics = []; $('analytics-report').replaceChildren(); $('analytics-filter').replaceChildren(); $('analytics').hidden = !org || !manager;
  if (org && manager) await loadAnalytics();
  $('security').hidden = !org || role !== 'owner';
  $('member-list').replaceChildren(); $('audit-list').replaceChildren();
  if (org && role === 'owner') await loadSecurity();
  $('brand').hidden = !org || !manager; $('campaign').hidden = !org || !editor;
  if (!org) { item($('brand-list'), 'Create an organization to begin.'); return; }
  const [brands, campaigns] = await Promise.all([api(`${base()}/brands`), api(`${base()}/campaigns`)]);
  $('brand-count').textContent = brands.length; $('campaign-count').textContent = campaigns.length;
  brands.forEach((brand) => {
    select.append(option(brand.id, brand.name));
    const row = item($('brand-list'), brand.name);
    if (brand.logo_id && imageUrls.has(brand.logo_id)) {
      row.append(mediaImage(brand.logo_id, brand.name));
    }
    if (manager) {
      const logo = document.createElement('select');
      logo.setAttribute('aria-label', 'Brand logo');
      logo.append(option('', 'No logo'));
      assets.forEach((a) => logo.append(option(a.id, a.name)));
      logo.value = brand.logo_id || '';
      row.append(logo);
      action(row, 'Set logo', async () => { await api(`${base()}/brands/${brand.id}/logo`, 'PUT', { asset_id: Number(logo.value) || null }); await refresh(); });
      action(row, 'Edit', async () => {
        const name = window.prompt('Brand name', brand.name);
        if (name !== null) { await api(`${base()}/brands/${brand.id}`, 'PUT', { name }); await refresh(); }
      });
    }
    if (manager) action(row, 'Delete', async () => { if (window.confirm('Delete this brand?')) { await api(`${base()}/brands/${brand.id}`, 'DELETE'); await refresh(); } });
  });
  if (!brands.length) item($('brand-list'), 'No brands yet.');
  $('campaign').hidden = !editor || !brands.length;
  campaigns.forEach((campaign) => {
    const row = item($('campaign-list'), `${campaign.title} · ${campaign.status}`);
    const path = `${base()}/campaigns/${campaign.id}`;
    if (editor && campaign.status === 'draft') action(row, 'Page builder', async () => openBuilder(path, campaign.title));
    if (editor && campaign.status === 'draft') {
      action(row, 'Edit', async () => {
        const title = window.prompt('Campaign title', campaign.title);
        if (title === null) return;
        const slug = window.prompt('Campaign slug', campaign.slug);
        if (slug === null) return;
        await api(path, 'PUT', { title, slug, brand_id: campaign.brand_id });
        await refresh();
      });
    }
    if (editor && campaign.status === 'draft') action(row, 'Submit for review', async () => { await api(`${path}/transition`, 'POST', { status: 'in_review' }); await refresh(); });
    if (reviewer && campaign.status === 'in_review') action(row, 'Return to draft', async () => { await api(`${path}/transition`, 'POST', { status: 'draft' }); await refresh(); });
    const transition = (label, status) => action(row, label, async () => {
      await api(`${path}/transition`, 'POST', { status }); await refresh();
    });
    if (reviewer && campaign.status === 'in_review') transition('Approve', 'approved');
    if (reviewer && campaign.status === 'approved') transition('Revoke approval', 'draft');
    if (manager && campaign.status === 'approved') transition('Publish', 'published');
    if (manager && campaign.status === 'published') transition('Unpublish', 'draft');
    if (campaign.status === 'published') {
      const link = document.createElement('a');
      link.href = `/p/${$('org').selectedOptions[0].dataset.slug}/${campaign.slug}`;
      link.textContent = 'View published page'; link.target = '_blank'; link.rel = 'noopener';
      row.append(link);
      action(row, 'Export EDS HTML', () => download(`${path}/eds`, 'campaign.plain.html'));
    }
    if (manager && campaign.status === 'draft') action(row, 'Delete', async () => { if (window.confirm('Delete this draft?')) { await api(path, 'DELETE'); await refresh(); } });
  });
  if (!campaigns.length) item($('campaign-list'), 'No campaigns yet.');
}
async function signIn(register) {
  const form = $('login'); if (!form.reportValidity()) return;
  const data = values(form);
  if (register) await api('/auth/register', 'POST', data);
  let result;
  try {
    result = await api('/auth/login', 'POST', data);
  } catch (error) {
    form.elements.password.value = '';
    if (error.message === 'Email verification required') {
      $('help').open = true;
      $('request-code').elements.email.value = data.email;
    }
    throw error;
  }
  $('help').open = false;
  $('auth').querySelectorAll('form').forEach((el) => el.reset());
  token = result.access_token || 'cookie'; form.reset();
  $('auth').hidden = true; $('workspace').hidden = false; $('logout').hidden = false; $('revoke-all').hidden = false;
  await organizations();
  $('workspace').setAttribute('tabindex', '-1');
  $('workspace').focus();
}
function identityForm(id, path, message) {
  $(id).addEventListener('submit', (event) => {
    event.preventDefault();
    const route = path || (event.submitter?.value === 'recovery' ? 'recovery/request' : 'verification/request');
    const data = values(event.target);
    run(async () => {
      event.target.reset();
      await api(`/auth/${route}`, 'POST', data);
      notice(message);
      $('notice').focus();
    });
  });
}
identityForm('request-code', '', 'Request accepted. Eligible accounts receive a code in the configured test outbox.');
identityForm('verify', 'verification/confirm', 'Email verified. Sign in to continue.');
identityForm('recover', 'recovery/confirm', 'Password reset. Sign in with your new password.');
$('login').addEventListener('submit', (e) => { e.preventDefault(); run(() => signIn(false)); });
$('register').addEventListener('click', () => run(() => signIn(true)));
$('logout').addEventListener('click', () => run(async () => { if (dirty() && !window.confirm('Discard unsaved changes?')) return; try { await api('/auth/logout', 'POST'); } finally { reset(); } }));
$('org').addEventListener('change', () => run(selectOrg));
$('organization').addEventListener('submit', (e) => { e.preventDefault(); run(async () => { const result = await api('/organizations', 'POST', values(e.target)); org = String(result.id); e.target.reset(); await organizations(); }); });
$('brand').addEventListener('submit', (e) => { e.preventDefault(); run(async () => { await api(`${base()}/brands`, 'POST', values(e.target)); e.target.reset(); await refresh(); }); });
$('campaign').addEventListener('submit', (e) => { e.preventDefault(); run(async () => { const data = values(e.target); data.brand_id = Number(data.brand_id); await api(`${base()}/campaigns`, 'POST', data); e.target.reset(); await refresh(); }); });

let contentPath = '';
let version = 0;
let blocks = [];
let saved = '[]';
function dirty() { return JSON.stringify(blocks) !== saved; }
function closeBuilder() {
  discardCopy();
  $('copy-index').replaceChildren();
  contentPath = ''; version = 0; blocks = []; saved = '[]';
  ['builder-title', 'findings', 'history'].forEach((id) => $(id).replaceChildren());
  $('builder').hidden = true; document.querySelectorAll('#workspace aside, #brands, #campaigns, #leads, #media, #security, #analytics').forEach((el) => { el.inert = false; }); $('blocks').replaceChildren(); $('preview').replaceChildren();
}
async function openBuilder(path, title) {
  const data = await api(`${path}/content`);
  contentPath = `${path}/content`; version = data.version; blocks = data.blocks; saved = JSON.stringify(blocks); await loadHistory();
  $('builder-title').textContent = title; $('builder').hidden = false; document.querySelectorAll('#workspace aside, #brands, #campaigns, #leads, #media, #security, #analytics').forEach((el) => { el.inert = true; }); renderBlocks();
}
function preview() {
  $('preview').replaceChildren();
  blocks.forEach((block) => {
    if (block.type === 'image' && imageUrls.has(block.asset_id)) {
      $('preview').append(mediaImage(block.asset_id, block.text)); return;
    }
    const node = document.createElement(({ hero: 'h1', heading: 'h2' }[block.type] || 'p'));
    node.textContent = block.text;
    if (block.type === 'cta') node.className = 'preview-cta';
    $('preview').append(node);
  });
}
function renderBlocks() {
  discardCopy();
  $('copy-index').replaceChildren(...blocks.map((b, i) => option(i, `${i + 1} · ${b.type}`)));
  $('blocks').replaceChildren();
  blocks.forEach((block, i) => {
    const row = document.createElement('article');
    const label = document.createElement('label');
    label.textContent = block.type;
    const input = document.createElement('textarea');
    input.value = block.text; input.maxLength = 2000;
    input.addEventListener('input', () => { block.text = input.value; preview(); });
    label.append(input); row.append(label);
    if (block.type === 'image') {
      const select = document.createElement('select');
      select.setAttribute('aria-label', 'Image asset');
      select.append(option('', 'Choose image'));
      assets.forEach((a) => select.append(option(a.id, a.name)));
      select.value = block.asset_id || '';
      select.addEventListener('change', () => { block.asset_id = Number(select.value) || null; preview(); });
      row.append(select);
    }
    if (block.type === 'cta') {
      const url = document.createElement('input'); url.type = 'url'; url.value = block.url; url.setAttribute('aria-label', 'CTA HTTPS URL');
      url.addEventListener('input', () => { block.url = url.value; }); row.append(url);
    }
    action(row, 'Remove', async () => { blocks.splice(i, 1); renderBlocks(); });
    if (i > 0) action(row, 'Move up', async () => { [blocks[i - 1], blocks[i]] = [blocks[i], blocks[i - 1]]; renderBlocks(); });
    $('blocks').append(row);
  });
  preview();
}
$('add-block').addEventListener('click', () => run(async () => {
  if (blocks.length >= 40) throw new Error('Maximum 40 blocks');
  blocks.push({ type: $('block-type').value, text: '', url: '' }); renderBlocks();
}));
$('save-content').addEventListener('click', () => run(async () => {
  const data = await api(contentPath, 'PUT', { version, blocks }); version = data.version; saved = JSON.stringify(blocks); await loadHistory();
}));
$('close-builder').addEventListener('click', () => {
  if (!dirty() || window.confirm('Discard unsaved changes?')) closeBuilder();
});
window.addEventListener('beforeunload', (e) => { if (dirty()) { e.preventDefault(); } });
async function loadHistory() {
  const rows = await api(`${contentPath}/history`);
  $('history').replaceChildren(...rows.map((v) => option(v, `Version ${v}`)));
  $('findings').replaceChildren();
}
$('quality-report').addEventListener('click', () => run(async () => {
  const result = await api(`${contentPath}/quality`);
  $('findings').replaceChildren();
  item($('findings'), `Saved version ${result.version}: ${result.valid ? 'Ready for review' : 'Blocked'}`);
  result.findings.forEach((f) => item($('findings'), `${f.severity}: ${f.message}`));
}));
$('restore-content').addEventListener('click', () => run(async () => {
  if (!window.confirm('Restore selected revision as a new draft?')) return;
  const data = await api(`${contentPath}/restore`, 'POST', { version, source: Number($('history').value) });
  version = data.version; blocks = data.blocks; saved = JSON.stringify(blocks);
  renderBlocks(); await loadHistory();
}));

async function loadLeads() {
  const rows = await api(`${base()}/leads`);
  $('lead-list').replaceChildren();
  if (!rows.length) item($('lead-list'), 'No enquiries yet.');
  rows.forEach((lead) => {
    const row = item($('lead-list'), `${lead.name} · ${lead.email} · ${lead.message} · ${lead.status}`);
    const select = document.createElement('select');
    select.setAttribute('aria-label', 'Lead status');
    ['new', 'contacted', 'qualified', 'closed'].forEach((status) => select.append(option(status, status)));
    select.value = lead.status; row.append(select);
    action(row, 'Update lead', async () => { await api(`${base()}/leads/${lead.id}`, 'PUT', { status: select.value }); await loadLeads(); });
    action(row, 'Delete lead', async () => { if (window.confirm('Permanently delete this enquiry?')) { await api(`${base()}/leads/${lead.id}`, 'DELETE'); await loadLeads(); } });
  });
}
async function download(path, filename) {
  const headers = token === 'cookie' ? {} : { Authorization: `Bearer ${token}` };
  const response = await fetch(`/api/v1${path}`, { headers });
  if (response.status === 401) reset();
  if (!response.ok) throw new Error('Export failed');
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}
$('export-leads').addEventListener('click', () => run(() => download(`${base()}/leads.csv`, 'leads.csv')));

async function loadMedia() {
  assets = await api(`${base()}/assets`);
  clearImages();
  await Promise.all(assets.map(async (a) => {
    const response = await fetch(`/api/v1${base()}/assets/${a.id}`, { headers: { ...(token !== 'cookie' ? { Authorization: `Bearer ${token}` } : {}), 'X-CF-CSRF': '1' } });
    if (response.ok) imageUrls.set(a.id, URL.createObjectURL(await response.blob()));
  }));
  $('media-list').replaceChildren();
  assets.forEach((a) => {
    const row = item($('media-list'), a.name);
    if (imageUrls.has(a.id)) row.append(mediaImage(a.id, a.name));
    if (['owner', 'admin'].includes(role)) {
      action(row, 'Delete asset', async () => {
        if (window.confirm('Delete this asset?')) { await api(`${base()}/assets/${a.id}`, 'DELETE'); await loadMedia(); }
      });
    }
  });
}
$('upload-media').addEventListener('click', () => run(async () => {
  const file = $('media-file').files[0];
  if (!file) throw new Error('Choose an image');
  const response = await fetch(`/api/v1${base()}/assets?name=${encodeURIComponent(file.name)}`, { method: 'POST', headers: { ...(token !== 'cookie' ? { Authorization: `Bearer ${token}` } : {}), 'X-CF-CSRF': '1' }, body: file });
  if (!response.ok) throw new Error('Image upload rejected');
  $('media-file').value = ''; await loadMedia();
}));

function mediaImage(id, alt) {
  const img = document.createElement('img');
  img.src = imageUrls.get(id); img.alt = alt; img.className = 'asset-preview';
  return img;
}
function renderAnalytics() {
  const selected = $('analytics-filter').value;
  const rows = metrics.filter((m) => !selected || String(m.id) === selected);
  const views = rows.reduce((sum, m) => sum + m.views, 0);
  const enquiries = rows.reduce((sum, m) => sum + m.enquiries, 0);
  $('analytics-report').textContent = `Page views: ${views} · Enquiries: ${enquiries} · Enquiries per 100 views: ${views ? ((100 * enquiries) / views).toFixed(1) : 'N/A'}`;
}
async function loadAnalytics() {
  metrics = await api(`${base()}/analytics`);
  $('analytics-filter').replaceChildren(option('', 'All campaigns'), ...metrics.map((m) => option(m.id, m.title)));
  renderAnalytics();
}
$('analytics-filter').addEventListener('change', renderAnalytics);

async function loadSecurity() {
  $('member-list').replaceChildren(); $('audit-list').replaceChildren();
  const members = await api(`${base()}/members`);
  members.forEach((m) => {
    const row = item($('member-list'), `${m.email} · ${m.role}`);
    if (m.role !== 'owner') {
      action(row, 'Remove member', async () => {
        if (window.confirm('Remove access?')) { await api(`${base()}/members/${m.user_id}`, 'DELETE'); await loadSecurity(); }
      });
    }
  });
  const events = await api(`${base()}/audit`);
  events.forEach((e) => item($('audit-list'), `${e.action} · ${new Date(e.created * 1000).toLocaleString()}`));
}
$('member-form').addEventListener('submit', (event) => {
  event.preventDefault();
  run(async () => {
    await api(`${base()}/members`, 'PUT', Object.fromEntries(new FormData(event.target)));
    event.target.reset(); await loadSecurity();
  });
});
$('revoke-all').addEventListener('click', () => run(async () => {
  if (window.confirm('Sign out every session and discard unsaved edits?')) {
    await api('/auth/revoke-all', 'POST'); reset();
  }
}));
$('purge-leads').addEventListener('click', () => run(async () => {
  if (window.confirm('Permanently delete older enquiries?')) {
    await api(`${base()}/leads/retention/purge?days=${encodeURIComponent($('retention-days').value)}`, 'DELETE');
    await refresh();
  }
}));

let pendingCopy;
function discardCopy() {
  pendingCopy = null;
  $('suggestion').textContent = '';
  $('use-copy').hidden = true;
}
$('suggest').addEventListener('click', () => run(async () => {
  discardCopy();
  const block = blocks[Number($('copy-index').value)];
  if (!block || !block.text.trim()) throw new Error('Choose a block containing text.');
  const original = block.text;
  const result = await api(contentPath.replace(/\/content$/, '/assist'), 'POST', {
    task: $('copy-task').value, tone: $('copy-tone').value, text: original,
  });
  pendingCopy = { block, original, suggestion: result.suggestion };
  $('suggestion').textContent = result.suggestion;
  $('use-copy').hidden = false;
}));
$('use-copy').addEventListener('click', () => run(async () => {
  if (!pendingCopy || !blocks.includes(pendingCopy.block)
      || pendingCopy.block.text !== pendingCopy.original) throw new Error('Text changed. Request a new suggestion.');
  pendingCopy.block.text = pendingCopy.suggestion;
  discardCopy();
  renderBlocks();
  notice('Draft updated. Review it before saving.');
}));
$('discard-copy').addEventListener('click', discardCopy);
