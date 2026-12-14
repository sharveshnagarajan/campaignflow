/* eslint no-use-before-define: ["error", { "functions": false }] */
/* eslint-disable no-alert -- Explicit confirmation for destructive actions. */
const $ = (id) => document.getElementById(id);
let token = '';
let org = '';
let role = '';
let busy = false;
const notice = (message) => { $('notice').textContent = message; };
async function api(path, method = 'GET', data = undefined) {
  const response = await fetch(`/api/v1${path}`, {
    method,
    headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    ...(data ? { body: JSON.stringify(data) } : {}),
  });
  if (response.status === 401 && token) reset();
  if (!response.ok) {
    const result = await response.json().catch(() => ({}));
    throw new Error(typeof result.detail === 'string' ? result.detail : `Request failed (${response.status})`);
  }
  return response.status === 204 ? null : response.json();
}
function reset() {
  token = ''; org = ''; role = '';
  $('auth').hidden = false; $('workspace').hidden = true; $('logout').hidden = true;
  $('org').replaceChildren(); $('brand-list').replaceChildren(); $('campaign-list').replaceChildren();
}
async function run(task) {
  if (busy) return;
  busy = true; notice('Loading…');
  const buttons = [...document.querySelectorAll('button')];
  buttons.forEach((b) => { b.disabled = true; });
  $('org').disabled = true;
  try { await task(); notice('Ready'); } catch (error) { notice(error.message); } finally { busy = false; $('org').disabled = false; buttons.forEach((b) => { b.disabled = false; }); }
}
const values = (form) => Object.fromEntries(new FormData(form));
function option(value, label) { const el = document.createElement('option'); el.value = value; el.textContent = label; return el; }
function item(list, label) { const el = document.createElement('li'); el.textContent = label; list.append(el); return el; }
function action(parent, label, handler) { const button = document.createElement('button'); button.textContent = label; button.type = 'button'; button.addEventListener('click', () => run(handler)); parent.append(button); }
const base = () => `/organizations/${org}`;
async function organizations() {
  const rows = await api('/organizations');
  $('org').replaceChildren(option('', 'Select organization'));
  rows.forEach((row) => { const el = option(row.id, row.name); el.dataset.role = row.role; $('org').append(el); });
  $('org').value = rows.some((row) => String(row.id) === org) ? org : String(rows[0]?.id || '');
  await selectOrg();
}
async function selectOrg() {
  org = $('org').value; role = $('org').selectedOptions[0]?.dataset.role || '';
  await refresh();
}
async function refresh() {
  $('brand-list').replaceChildren(); $('campaign-list').replaceChildren();
  $('brand-count').textContent = '0'; $('campaign-count').textContent = '0';
  const select = $('campaign').elements.brand_id; select.replaceChildren();
  const manager = ['owner', 'admin'].includes(role);
  const editor = manager || role === 'author';
  $('brand').hidden = !org || !manager; $('campaign').hidden = !org || !editor;
  if (!org) { item($('brand-list'), 'Create an organization to begin.'); return; }
  const [brands, campaigns] = await Promise.all([api(`${base()}/brands`), api(`${base()}/campaigns`)]);
  $('brand-count').textContent = brands.length; $('campaign-count').textContent = campaigns.length;
  brands.forEach((brand) => {
    select.append(option(brand.id, brand.name));
    const row = item($('brand-list'), brand.name);
    if (manager) {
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
    if (manager && campaign.status === 'in_review') action(row, 'Return to draft', async () => { await api(`${path}/transition`, 'POST', { status: 'draft' }); await refresh(); });
    if (manager && campaign.status === 'draft') action(row, 'Delete', async () => { if (window.confirm('Delete this draft?')) { await api(path, 'DELETE'); await refresh(); } });
  });
  if (!campaigns.length) item($('campaign-list'), 'No campaigns yet.');
}
async function signIn(register) {
  const form = $('login'); if (!form.reportValidity()) return;
  const data = values(form);
  if (register) await api('/auth/register', 'POST', data);
  const result = await api('/auth/login', 'POST', data);
  token = result.access_token; form.reset();
  $('auth').hidden = true; $('workspace').hidden = false; $('logout').hidden = false;
  await organizations();
}
$('login').addEventListener('submit', (e) => { e.preventDefault(); run(() => signIn(false)); });
$('register').addEventListener('click', () => run(() => signIn(true)));
$('logout').addEventListener('click', () => run(async () => { try { await api('/auth/logout', 'POST'); } finally { reset(); } }));
$('org').addEventListener('change', () => run(selectOrg));
$('organization').addEventListener('submit', (e) => { e.preventDefault(); run(async () => { const result = await api('/organizations', 'POST', values(e.target)); org = String(result.id); e.target.reset(); await organizations(); }); });
$('brand').addEventListener('submit', (e) => { e.preventDefault(); run(async () => { await api(`${base()}/brands`, 'POST', values(e.target)); e.target.reset(); await refresh(); }); });
$('campaign').addEventListener('submit', (e) => { e.preventDefault(); run(async () => { const data = values(e.target); data.brand_id = Number(data.brand_id); await api(`${base()}/campaigns`, 'POST', data); e.target.reset(); await refresh(); }); });
