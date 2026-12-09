(() => {
const P = document.body.dataset.page, AUTH = document.body.dataset.auth == '1';
const $ = s => document.querySelector(s);
const E = s => String(s).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
const J = (k, d) => { try { return JSON.parse(sessionStorage.getItem(k)) || d; } catch { return d; } };
const csrf = () => (document.cookie.match(/csrftoken=([^;]+)/) || [])[1] || '';
async function api(u, o = {}) {
  const r = await fetch(u, {credentials:'same-origin', ...o, headers:{'Content-Type':'application/json', 'X-CSRFToken':csrf()}});
  let j = null; try { j = await r.json(); } catch {}
  return {ok:r.ok, status:r.status, j};
}
const NM = {}, nm = id => NM[id] || id;
const mapD = x => { NM[x.drug_id] = x.name; return {id:x.drug_id, n:x.name, c:x.drug_class, u:x.usage}; };
const drugs = async q => { const r = await api('/api/drugs/' + (q ? '?q=' + encodeURIComponent(q) : '')); return r.ok ? r.j.results.map(mapD) : []; };
const sel = () => J('sel', []);
const setSel = v => { sessionStorage.setItem('sel', JSON.stringify(v)); if (window.onSel) onSel(); };
const RK = {high:['HIGH RISK','h'], medium:['MEDIUM RISK','m'], low:['LOW RISK','l'], unknown:['NO RESULT','u']};
const ORD = {high:0, medium:1, low:2, unknown:3};
const badge = l => `<span class="rk ${(RK[l] || RK.unknown)[1]}">${(RK[l] || RK.unknown)[0]}</span>`;
const EM = {ANALYSIS_FAILED:'An unexpected error occurred. Please try again.', MODEL_UNAVAILABLE:'The model is not available right now. Please try again later.', UNKNOWN_DRUG:'One of the selected drugs was not found in the database.'};
const when = r => new Date(r.t || r.created_at).toLocaleString('en-GB');
const namesOf = r => [...new Set(r.pairs.flatMap(p => [p.drug_a, p.drug_b]))].map(i => E((r.names || NM)[i] || i)).join(', ');
const topRisk = r => r.pairs.map(p => p.risk_level).filter(Boolean).sort((a, b) => ORD[a] - ORD[b])[0];

function add(id, n) {
  const s = sel();
  if (s.some(x => x.id == id)) return 'This drug is already selected.';
  if (s.length >= 10) return 'You can select at most 10 drugs.';
  s.push({id, n}); setSel(s); return n + ' added to your analysis.';
}
function suggest(q, sg) {
  q.oninput = async () => {
    const v = q.value.trim(); if (v.length < 2) { sg.innerHTML = ''; return; }
    const s = sel(), r = (await drugs(v)).filter(d => !s.some(x => x.id == d.id)).slice(0, 6);
    sg.innerHTML = r.map(d => `<li><button type="button" class="sgb" data-add="${d.id}" data-n="${E(d.n)}">${E(d.n)} <span class="nt">(${d.id})</span></button></li>`).join('') || '<li class="nt">No drugs found.</li>';
  };
  document.addEventListener('click', e => { if (e.target.closest('[data-add]')) { q.value = ''; sg.innerHTML = ''; } });
}
const card = p => {
  const head = `<article class="cd"><div class="rw"><h3>${E(p.drug_a_name || nm(p.drug_a))} + ${E(p.drug_b_name || nm(p.drug_b))}</h3>${p.risk_level ? badge(p.risk_level) : ''}</div>`;
  if (p.status != 'ok') return head + '<p>No result for this pair: not enough data. This does not mean low risk.</p></article>';
  let h = head;
  if (p.probability != null) h += `<p>Model score: ${Math.round(p.probability * 100)}% <span class="nt">(not a calibrated clinical probability)</span></p>`;
  if (Array.isArray(p.side_effects) && p.side_effects.length) h += '<p><b>Top side-effect scores</b></p><ul class="ls">' + p.side_effects.slice().sort((x, y) => y.score - x.score).slice(0, 5).map(e => `<li>${E(e.name || e.predicted_label || '')} <span class="nt">${Number(e.score).toFixed(3)}</span></li>`).join('') + '</ul>';
  const e = (p.explanation || [])[0];
  return h + (e ? `<p><b>Possible biological link:</b> ${e.path.map(n => E(n.name)).join(' → ')}</p><span class="nt">Source: ${E(e.source)}</span>` : '<p class="nt">No biological explanation available.</p>') + '</article>';
};
const histCard = (a, i) => { const r = a.result, t = topRisk(r); return `<article class="cd"><div class="rw"><b>${when(a)}</b>${t ? badge(t) : ''}</div><p>${namesOf(r)}</p><p class="nt">${r.pairs.length} pairs · ${r.pairs.filter(p => p.status == 'ok').length} with results</p><div class="rw"><button class="bt b2 sm" data-view="${i}">View details</button><button class="x" data-del="${a.id}">Delete</button></div></article>`; };
const loginCard = '<div class="cd"><p>Log in to save and view your analyses.</p><div class="rw"><a class="bt sm" href="/accounts/login/">Log in</a></div></div>';

document.querySelectorAll('.sb nav a').forEach(a => {
  if (a.pathname == location.pathname || (a.pathname != '/' && location.pathname.startsWith(a.pathname))) a.setAttribute('aria-current', 'page');
});
document.addEventListener('click', e => {
  const b = e.target.closest('[data-add]'); if (!b) return;
  const m = add(b.dataset.add, b.dataset.n || nm(b.dataset.add)), o = $('#msg'); if (o) o.textContent = m;
});

const pages = {
  async home() {
    const d = await drugs(''); $('#st-drugs').textContent = d.length || '—';
    suggest($('#q'), $('#sg'));
    if (!AUTH) { $('#st-an').textContent = '—'; $('#recent').innerHTML = loginCard; return; }
    const h = await api('/api/history/'); const list = h.ok ? h.j.results : [];
    $('#st-an').textContent = h.ok ? list.length : '—';
    $('#recent').innerHTML = list.slice(0, 3).map((a, i) => `<div class="cd"><div class="rw"><b>${when(a)}</b></div><p>${namesOf(a.result)}</p></div>`).join('') || '<div class="cd"><p>No analyses yet.</p></div>';
  },
  async drugs() {
    const all = await drugs(''), q = $('#q'), draw = () => {
      const v = q.value.trim().toLowerCase(), r = all.filter(d => (d.n + d.id).toLowerCase().includes(v));
      $('#n').textContent = r.length + ' drugs found';
      $('#list').innerHTML = r.map(d => `<article class="cd"><h3>${E(d.n)}</h3><p class="nt">Active ingredient: ${E(d.n)} · ${d.id}</p><p>${E(d.c || '')}</p><div class="rw"><a class="bt b2 sm" href="/drugs/${d.id}/">Details</a><button class="bt sm" data-add="${d.id}" data-n="${E(d.n)}">Add to analysis</button></div></article>`).join('') || '<p>No drugs match your search.</p>';
    };
    q.oninput = draw; draw();
  },
  async detail() {
    const r = await api('/api/drugs/' + encodeURIComponent(document.body.dataset.drug) + '/');
    if (!r.ok) { $('#out').innerHTML = '<h2>Drug not found</h2><p>No drug has this ID.</p>'; return; }
    const d = mapD(r.j);
    $('#out').innerHTML = `<h2>${E(d.n)}</h2><dl class="kv"><dt>Active ingredient</dt><dd>${E(d.n)}</dd><dt>Drug class</dt><dd>${E(d.c || '—')}</dd><dt>Use</dt><dd>${E(d.u || '—')}</dd><dt>DrugBank ID</dt><dd>${d.id}</dd></dl><p class="nt">Sample data. Verified data will come from the project dataset.</p><div class="rw"><button class="bt sm" data-add="${d.id}" data-n="${E(d.n)}">Add to analysis</button><a class="bt b2 sm" href="/analysis/">Go to analysis</a></div>`;
  },
  analysis() {
    const q = $('#q'), go = $('#go'); let ctl;
    const show = k => { $('#fm').hidden = k != 'fm'; $('#ld').hidden = k != 'ld'; $('#er').hidden = k != 'er'; };
    window.onSel = () => {
      const s = sel(), n = s.length;
      $('#sel').innerHTML = s.map(x => `<li class="ch">${E(x.n)} <button class="x" data-rm="${x.id}" aria-label="Remove ${E(x.n)}">Remove</button></li>`).join('') || '<li class="nt">No drugs selected yet.</li>';
      $('#cnt').textContent = `Selected drugs (${n}/10)`;
      $('#hint').textContent = n < 2 ? 'Select at least 2 drugs to start.' : `${n} drugs selected: ${n * (n - 1) / 2} pairs will be evaluated.`;
      go.disabled = n < 2;
    };
    document.addEventListener('click', e => { const b = e.target.closest('[data-rm]'); if (b) setSel(sel().filter(x => x.id != b.dataset.rm)); });
    suggest(q, $('#sg'));
    $('#clr').onclick = () => setSel([]);
    $('#cn').onclick = () => ctl && ctl.abort();
    $('#rt').onclick = () => { show('fm'); go.click(); };
    go.onclick = async () => {
      const s = sel(); ctl = new AbortController(); show('ld'); $('#slow').hidden = true;
      const t = setTimeout(() => $('#slow').hidden = false, 5000);
      try {
        const r = await api('/api/predict/', {method:'POST', body:JSON.stringify({drugs:s.map(x => x.id)}), signal:ctl.signal});
        if (!r.ok) throw (r.j && r.j.error) || {code:'ANALYSIS_FAILED'};
        const res = r.j; res.names = Object.fromEntries(s.map(x => [x.id, x.n])); res.t = Date.now();
        sessionStorage.setItem('last', JSON.stringify(res));
        await api('/api/history/', {method:'POST', body:JSON.stringify(res)});
        location.href = '/results/';
      } catch (err) {
        if (err.name == 'AbortError') show('fm');
        else { $('#errm').textContent = EM[err.code] || EM.ANALYSIS_FAILED; show('er'); }
      } finally { clearTimeout(t); }
    };
    onSel();
  },
  results() {
    const r = J('last', null), o = $('#out');
    if (!r) { o.innerHTML = '<div class="cd"><h2>No analysis yet</h2><p>Run an analysis to see results here.</p><div class="rw"><a class="bt" href="/analysis/">New analysis</a></div></div>'; return; }
    Object.assign(NM, r.names || {});
    const ok = r.pairs.filter(p => p.status == 'ok').length;
    o.innerHTML = `<div class="okb">Analysis complete: ${r.pairs.length} pairs evaluated, ${ok} with results.</div><h1>${namesOf(r)}</h1><p class="nt">${when(r)}</p>` +
      (r.model_version == 'mock' ? '<p class="warn">Sample data: these results are not real clinical findings.</p>' : '') +
      `<p class="nt">${E(r.note || '')}</p>` + r.pairs.slice().sort((a, b) => (ORD[a.risk_level] ?? 4) - (ORD[b.risk_level] ?? 4)).map(card).join('') +
      '<p class="nt">A biological link does not prove a clinically established interaction. Results do not replace physician judgment.</p><div class="rw"><a class="bt" href="/analysis/">New analysis</a><a class="bt b2" href="/history/">History</a></div>';
  },
  async history() {
    const o = $('#out'); let list = [];
    const draw = () => { o.innerHTML = list.map(histCard).join('') || '<div class="cd"><p>No saved analyses yet.</p><div class="rw"><a class="bt" href="/analysis/">New analysis</a></div></div>'; };
    o.innerHTML = '<p class="nt" role="status">Loading…</p>';
    const h = await api('/api/history/');
    if (!h.ok) { o.innerHTML = '<div class="cd er" role="alert"><p>Your history could not be loaded.</p></div>'; return; }
    list = h.j.results; draw();
    o.onclick = async e => {
      const v = e.target.closest('[data-view]'), d = e.target.closest('[data-del]');
      if (v) { sessionStorage.setItem('last', JSON.stringify(list[v.dataset.view].result)); location.href = '/results/'; }
      if (d) { const r = await api('/api/history/' + d.dataset.del + '/', {method:'DELETE'}); if (r.ok) { list = list.filter(a => a.id != d.dataset.del); draw(); } }
    };
  }
};
if (pages[P]) pages[P]();
})();
