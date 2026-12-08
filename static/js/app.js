
function renderDRKG(p) {

  const E = value => String(value ?? '').replace(
    /[&<>"']/g,
    char => ({
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#39;'
    })[char]
  );

  const labels = {
    shared_enzymes: 'Shared enzymes',
    shared_targets: 'Shared targets',
    shared_carriers: 'Shared carriers',
    shared_genes: 'Shared genes',
    shared_pathways: 'Shared pathways',
    shared_side_effects: 'Shared side effects'
  };

  const statuses = {
    available: 'All relation categories comparable',
    partial: 'Partial graph coverage',
    unavailable: 'Insufficient graph coverage'
  };

  const status = p.explanation_status || 'unavailable';
  const ddi = p.known_ddi_record || {};
  const relations = Array.isArray(p.explanation)
    ? p.explanation : [];

  let ddiText = 'DDI record availability unknown';

  if (ddi.found === true) {
    ddiText = 'Known DDI record found in DRKG';
  } else if (ddi.status === 'record_not_found_in_subset') {
    ddiText = 'No DDI record found in the available subset';
  } else if (ddi.status === 'insufficient_data') {
    ddiText = 'Insufficient data to check DDI records';
  }

  const statusClass = ['available', 'partial', 'unavailable']
    .includes(status) ? status : 'unavailable';

  const cards = relations.map(e => {
    const label = labels[e.type] || e.type || 'Relation';

    const count = Number.isInteger(e.shared_count)
      ? e.shared_count : 0;

    const items = Array.isArray(e.items)
      ? e.items : [];

    const insufficient = e.status === 'insufficient_data';

    const displayCount = insufficient ? 'N/A' : count;

    let relationText = 'Relation status unknown';

    if (insufficient) {
      relationText = 'Insufficient data for comparison';
    } else if (e.status === 'shared_relations_found') {
      relationText = 'Shared associations found';
    } else if (e.status === 'no_shared_relation_in_graph') {
      relationText = 'No shared association in this graph';
    }

    const details = items.length ? `
      <details class="kg-details">
        <summary>View ${items.length} records</summary>
        <ul>
          ${items.map(item => `
            <li>
              ${E(String(item.name || item.id || 'Unknown'))}
              ${item.name && item.id && item.name !== item.id
                ? `<small>${E(String(item.id))}</small>`
                : ''}
            </li>
          `).join('')}
        </ul>
        ${count > items.length
          ? `<p class="nt">Showing ${items.length} of ${count} records.</p>`
          : ''}
      </details>` : '';

    return `
      <div class="kg-relation-card">
        <div class="kg-relation-label">${E(label)}</div>
        <div class="kg-relation-count">${displayCount}</div>
        <p class="kg-relation-status">${E(relationText)}</p>
        ${details}
      </div>`;
  }).join('');

  return `
    <section class="kg-panel">
      <div class="kg-panel-header">
        <h4>Biological associations - DRKG</h4>
        <span class="kg-status kg-${statusClass}">
          ${E(statuses[status] || status)}
        </span>
      </div>

      <div class="kg-ddi-record">
        <b>${E(ddiText)}</b>
        ${ddi.source
          ? `<p class="nt">Source: ${E(String(ddi.source))}</p>`
          : ''}
      </div>

      ${cards
        ? `<div class="kg-grid">${cards}</div>`
        : '<p class="nt">No biological association details available.</p>'}

      ${p.explanation_reason
        ? `<p class="nt">Status detail: ${E(String(p.explanation_reason))}</p>`
        : ''}

      <p class="kg-disclaimer">
        These are post-hoc graph associations, not an explanation
        of the model's internal reasoning. Shared associations
        do not establish a causal interaction mechanism.
        Missing graph records do not establish safety.
        For research use only.
      </p>
    </section>`;
}


// MOCK = true: sahte veriyle çalışır. Gerçek API hazır olunca false yapın (bkz. API_SPEC.md).
(() => {
const MOCK = false, P = document.body.dataset.page;
const D = [
 ['DB00515','Cisplatin','Platin bazlı antineoplastik','Kemoterapi'],
 ['DB00958','Carboplatin','Platin bazlı antineoplastik','Kemoterapi'],
 ['DB00531','Cyclophosphamide','Alkilleyici ajan','Kemoterapi'],
 ['DB00997','Doxorubicin','Antrasiklin','Kemoterapi'],
 ['DB01229','Paclitaxel','Taksan','Kemoterapi'],
 ['DB01248','Docetaxel','Taksan','Kemoterapi'],
 ['DB00563','Methotrexate','Antimetabolit','Kemoterapi'],
 ['DB00544','Fluorouracil','Antimetabolit','Kemoterapi'],
 ['DB00441','Gemcitabine','Antimetabolit','Kemoterapi'],
 ['DB00904','Ondansetron','5-HT3 reseptör antagonisti','Bulantı ve kusmanın önlenmesi (destekleyici)']
].map(([id,n,c,u]) => ({id,n,c,u}));
const NM = {}; D.forEach(d => NM[d.id] = d.n);
const nm = id => NM[id] || id;
const $ = s => document.querySelector(s);
const E = s => String(s).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
const J = (st, k, d) => { try { return JSON.parse(st.getItem(k)) || d; } catch { return d; } };
const sel = () => J(sessionStorage, 'sel', []);
const setSel = v => { sessionStorage.setItem('sel', JSON.stringify(v)); if (window.onSel) onSel(); };
const RK = {high:['YÜKSEK RİSK','h'], medium:['ORTA RİSK','m'], low:['DÜŞÜK RİSK','l'], unknown:['SONUÇ YOK','u']};
const ORD = {high:0, medium:1, low:2, unknown:3};
const badge = l => `<span class="rk ${RK[l][1]}">${RK[l][0]}</span>`;
const EM = {ANALYSIS_FAILED:'Beklenmeyen bir hata oluştu. Lütfen tekrar deneyin.', MODEL_UNAVAILABLE:'Model şu anda hazır değil. Biraz sonra tekrar deneyin.', UNKNOWN_DRUG:'Seçilen ilaçlardan biri veri tabanında bulunamadı.'};

function add(id, n) {
  const s = sel();
  if (s.some(x => x.id == id)) return 'Bu ilaç zaten seçili.';
  if (s.length >= 10) return 'En fazla 10 ilaç seçilebilir.';
  s.push({id, n}); setSel(s); return n + ' analize eklendi.';
}

async function drugs(q) {
  if (q.trim().length < 2) return [];

  const r = await fetch(
    '/api/drugs/?q=' + encodeURIComponent(q)
  );

  const data = await r.json();

  if (!r.ok) {
    throw data.error || {code:'MODEL_UNAVAILABLE'};
  }

  return data.results.map(x => {
    NM[x.drug_id] = x.name;

    return {
      id: x.drug_id,
      n: x.name,
      mapping_status: x.mapping_status
    };
  });
}

function mock(ids) {
  const pairs = [];
  for (let i = 0; i < ids.length; i++) for (let j = i + 1; j < ids.length; j++) {
    const a = ids[i], b = ids[j], h = [...a + b].reduce((x, c) => x + c.charCodeAt(0), 0), nd = h % 7 == 0;
    const ex = nd || h % 5 == 0 ? [] : [{path:[{id:a,type:'drug',name:nm(a)},{id:'ORNEK',type:'target',name:'Örnek hedef'},{id:b,type:'drug',name:nm(b)}], relations:['temsili','temsili'], source:'Örnek veri'}];
    pairs.push({drug_a:a, drug_b:b, status:nd?'no_data':'ok', probability:nd?null:+(0.55 + (h % 40) / 100).toFixed(2),
      risk_level:nd?'unknown':['high','medium','low'][h % 3], explanation:ex, explanation_status:ex.length?'found':'not_found'});
  }
  return {api_version:'v0.1', model_version:'mock', graph_version:'mock', note:'Sonuçlar ikili etkileşimlerden türetilmiştir; üç veya daha fazla ilacın ortak etkisini modellemez.', pairs};
}
async function predict(ids, sig) {
  if (!MOCK) {
    const r = await fetch('/api/predict/', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({drugs:ids}), signal:sig});
    const j = await r.json(); if (!r.ok) throw j.error || {code:'ANALYSIS_FAILED'}; return j;
  }
  await new Promise((ok, no) => { const t = setTimeout(ok, 1500); sig.addEventListener('abort', () => { clearTimeout(t); no(new DOMException('', 'AbortError')); }); });
  if (new URLSearchParams(location.search).get('mock') == 'error') throw {code:'ANALYSIS_FAILED'};
  return mock(ids);
}

const card = p => {
  const a = E(p.drug_a_name || nm(p.drug_a));
  const b = E(p.drug_b_name || nm(p.drug_b));

  const heading = `<article class="cd">
    <div class="rw"><h3>${a} + ${b}</h3></div>`;

  if (p.status === 'no_data') {
    return heading +
      '<p><b>Model prediction unavailable</b></p>' +
      '<p>No indexed model prediction exists for this drug pair.</p>' +
      '<p>Clinical risk: Not determined</p>' +
      '<p class="nt">Missing predictions do not establish safety.</p>' +
      '<p class="nt">DRKG information below is independent of the model prediction.</p>' +
      renderDRKG(p) +
      '</article>';
  }

  if (p.status !== 'ok') {
    return heading +
      '<p>Tahmin olusturulamadi.</p></article>';
  }

  const effects = Array.isArray(p.side_effects)
    ? p.side_effects.slice().sort((a,b) => b.score-a.score)
    : [];

  const effectTable = rows => `
    <div style="overflow-x:auto">
      <table style="width:100%;text-align:left">
        <thead>
          <tr>
            <th>Side effect</th>
            <th>Model score</th>
            <th>Predicted label</th>
          </tr>
        </thead>
        <tbody>
          ${rows.map(e => `
            <tr>
              <td>${E(e.name)}</td>
              <td>${Number(e.score).toFixed(4)}</td>
              <td>${E(e.predicted_label)}</td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    </div>`;

  const kg = renderDRKG(p);

  return heading + `
    <p><b>Prediction completed</b></p>

    <p>Maximum side effect score:
      <b>${Number.isFinite(p.max_side_effect_score)
        ? p.max_side_effect_score.toFixed(4)
        : 'N/A'}</b>
    </p>

    <p>Clinical risk: Not determined</p>

    <p class="nt">
      Model scores are not calibrated clinical probabilities.
    </p>

    <h4>Top 10 side effect scores</h4>

    ${effectTable(effects.slice(0,10))}

    <details>
      <summary>Show all ${effects.length} side effect scores</summary>
      ${effectTable(effects)}
    </details>


    ${kg}

    <p class="nt">
      DrugBank mappings are provisional.
      For research use only.
    </p>

  </article>`;
};


const realHistory = () =>
  J(localStorage, 'hist', [])
    .filter(r => r.model_version &&
                 r.model_version !== 'mock');

const analysisBadge = r => {
  const ok = r.pairs.filter(p => p.status === 'ok').length;

  return `<span class="rk u">
    ${ok}/${r.pairs.length} predictions completed
  </span>`;
};

const when = r => new Date(r.t).toLocaleString('tr-TR');
const names = r => [...new Set(r.pairs.flatMap(p => [p.drug_a, p.drug_b]))].map(i => E((r.names || NM)[i] || i)).join(', ');

function nav() {
  document.querySelectorAll('.hd nav a').forEach(a => {
    if (a.pathname == location.pathname || (a.pathname != '/' && location.pathname.startsWith(a.pathname))) a.setAttribute('aria-current', 'page');
  });
}
document.addEventListener('click', e => {
  const b = e.target.closest('[data-add]'); if (!b) return;
  const m = add(b.dataset.add, b.dataset.n || nm(b.dataset.add)), o = $('#msg'); if (o) o.textContent = m;
});

const pages = {
  home() {
    const h = realHistory().slice(0, 3);
    $('#recent').innerHTML = h.map(r => `<div class="cd"><div class="rw"><b>${when(r)}</b>${analysisBadge(r)}</div><p>${names(r)}</p></div>`).join('')
      || '<div class="cd"><p>Henüz analiz yapılmadı.</p></div>';
  },

  drugs() {
    const q = $('#q');
    let version = 0;

    const draw = async () => {
      const current = ++version;
      const v = q.value.trim();

      if (v.length < 2) {
        $('#n').textContent = '';
        $('#list').innerHTML =
          '<p>Enter at least 2 characters to search.</p>';
        return;
      }

      try {
        const r = await drugs(v);

        if (current !== version) return;

        $('#n').textContent = r.length + ' matching drugs';

        $('#list').innerHTML = r.map(d => `
          <article class="cd">
            <h3>${E(d.n)}</h3>
            <p class="nt">DrugBank ID: ${E(d.id)}</p>
            <p class="nt">Mapping: ${E(d.mapping_status)}</p>
            <div class="rw">
              <a class="bt b2"
                 href="/ilaclar/${encodeURIComponent(d.id)}/">
                Detay
              </a>
              <button class="bt"
                data-add="${E(d.id)}"
                data-n="${E(d.n)}">
                Analize ekle
              </button>
            </div>
          </article>
        `).join('') || '<p>No matching drugs.</p>';

      } catch (err) {
        if (current !== version) return;

        $('#n').textContent = '';
        $('#list').innerHTML =
          '<p>Drug search service unavailable.</p>';
      }
    };

    q.oninput = draw;
    draw();
  },

  async detail() {
    const id = document.body.dataset.drug;
    const out = $('#out');

    try {
      const r = await drugs(id);
      const d = r.find(x => x.id === id);

      if (!d) {
        out.innerHTML = '<h2>Drug not found</h2>';
        return;
      }

      out.innerHTML = `
        <h1>${E(d.n)}</h1>
        <dl class="kv">
          <dt>Drug name</dt>
          <dd>${E(d.n)}</dd>

          <dt>DrugBank ID</dt>
          <dd>${E(d.id)}</dd>

          <dt>Mapping status</dt>
          <dd>${E(d.mapping_status)}</dd>
        </dl>

        <p class="nt">
          This drug is supported by the model.
          DrugBank mapping is provisional.
        </p>

        <div class="rw">
          <button class="bt"
            data-add="${E(d.id)}"
            data-n="${E(d.n)}">
            Analize ekle
          </button>
          <a class="bt b2" href="/analiz/">
            Analize git
          </a>
        </div>`;

    } catch (err) {
      out.innerHTML =
        '<p>Drug information service unavailable.</p>';
    }
  },

  analysis() {
    const q = $('#q'), sg = $('#sg'), go = $('#go'); let ctl;
    const show = k => { $('#fm').hidden = k != 'fm'; $('#ld').hidden = k != 'ld'; $('#er').hidden = k != 'er'; };
    window.onSel = () => {
      const s = sel(), n = s.length;
      $('#sel').innerHTML = s.map(x => `<li class="ch">${E(x.n)} <button class="x" data-rm="${x.id}" aria-label="${E(x.n)} ilacını kaldır">Kaldır</button></li>`).join('') || '<li class="nt">Henüz ilaç seçilmedi.</li>';
      $('#cnt').textContent = `Seçilen ilaçlar (${n}/10)`;
      $('#hint').textContent = n < 2 ? 'Analiz için en az 2 ilaç seçin.' : `${n} ilaç seçildi: ${n * (n - 1) / 2} çift analiz edilecek.`;
      go.disabled = n < 2;
    };
    document.addEventListener('click', e => {
      const b = e.target.closest('[data-rm]'); if (b) setSel(sel().filter(x => x.id != b.dataset.rm));
      if (e.target.closest('[data-add]')) { q.value = ''; sg.innerHTML = ''; }
    });

    let searchVersion = 0;

    q.oninput = async () => {
      const version = ++searchVersion;
      const v = q.value.trim();

      if (v.length < 2) {
        sg.innerHTML = '';
        return;
      }

      try {
        const s = sel();

        const r = (await drugs(v))
          .filter(d => !s.some(x => x.id === d.id))
          .slice(0, 6);

        if (version !== searchVersion ||
            q.value.trim() !== v) return;

        sg.innerHTML = r.map(d =>
          `<li><button type="button" class="sgb"
            data-add="${E(d.id)}"
            data-n="${E(d.n)}">
            ${E(d.n)}
            <span class="nt">(${E(d.id)})</span>
          </button></li>`
        ).join('') ||
        '<li class="nt">Ilac bulunamadi.</li>';

      } catch (err) {
        if (version !== searchVersion) return;

        sg.innerHTML =
          '<li class="nt">Ilac arama servisine ulasilamadi.</li>';
      }
    };

    $('#clr').onclick = () => setSel([]);
    $('#cn').onclick = () => ctl && ctl.abort();
    $('#rt').onclick = () => { show('fm'); go.click(); };
    go.onclick = async () => {
      const s = sel(); ctl = new AbortController(); show('ld'); $('#slow').hidden = true;
      const t = setTimeout(() => $('#slow').hidden = false, 5000);
      try {
        const r = await predict(s.map(x => x.id), ctl.signal);
        r.names = Object.fromEntries(s.map(x => [x.id, x.n])); r.t = Date.now();
        sessionStorage.setItem('last', JSON.stringify(r));
        localStorage.setItem('hist', JSON.stringify([r, ...realHistory()].slice(0, 30)));
        location.href = '/sonuclar/';
      } catch (err) {
        if (err.name == 'AbortError') show('fm');
        else { $('#errm').textContent = EM[err.code] || EM.ANALYSIS_FAILED; show('er'); }
      } finally { clearTimeout(t); }
    };
    onSel();
  },
  results() {
    const r = J(sessionStorage, 'last', null), o = $('#out');
    if (!r || r.model_version === 'mock') { o.innerHTML = '<div class="cd"><h2>Henüz analiz yok</h2><p>Sonuç görmek için önce bir analiz başlatın.</p><div class="rw"><a class="bt" href="/analiz/">Analize git</a></div></div>'; return; }
    Object.assign(NM, r.names || {});
    o.innerHTML = `<h1>Analiz sonuçları</h1><p>${names(r)}</p><p class="nt">${r.pairs.length} çift · ${when(r)}</p>` +
      (r.model_version == 'mock' ? '<p class="warn">Temsili veri: bu sonuçlar gerçek klinik bulgu değildir; arayüz tasarımı içindir.</p>' : '') +
      `<p class="nt">${E(r.note)}</p>` + r.pairs.slice().sort((a, b) => ORD[a.risk_level] - ORD[b.risk_level]).map(card).join('') +
      '<p class="nt">Bir biyolojik bağlantının bulunması, klinik olarak kanıtlanmış bir etkileşim anlamına gelmez. Sonuçlar hekim değerlendirmesinin yerini almaz.</p><div class="rw"><a class="bt" href="/analiz/">Yeni analiz başlat</a><a class="bt b2" href="/gecmis/">Analiz geçmişi</a></div>';
  },
  history() {
    const o = $('#out'), draw = () => {
      const h = realHistory();

      o.innerHTML = h.map((r, i) => {
        const ok = r.pairs.filter(
          p => p.status === 'ok'
        ).length;

        const nd = r.pairs.filter(
          p => p.status === 'no_data'
        ).length;

        const err = r.pairs.filter(
          p => p.status === 'error'
        ).length;

        return `<article class="cd">
          <div class="rw">
            <b>${when(r)}</b>
            ${analysisBadge(r)}
          </div>

          <p>${names(r)}</p>

          <p class="nt">
            Successful: ${ok} |
            No data: ${nd} |
            Errors: ${err}
          </p>

          <p class="nt">
            Clinical risk: Not determined
          </p>

          <div class="rw">
            <button class="bt b2" data-view="${i}">
              Detay
            </button>
            <button class="x" data-del="${i}">
              Sil
            </button>
          </div>
        </article>`;
      }).join('') ||
      '<div class="cd"><p>No real analysis records.</p></div>';
    };

    o.onclick = e => {
      const v = e.target.closest('[data-view]'), d = e.target.closest('[data-del]'), h = realHistory();
      if (v) { sessionStorage.setItem('last', JSON.stringify(h[v.dataset.view])); location.href = '/sonuclar/'; }
      if (d) { h.splice(d.dataset.del, 1); localStorage.setItem('hist', JSON.stringify(h)); draw(); }
    };
    $('#clr').onclick = () => { localStorage.removeItem('hist'); draw(); };
    draw();
  }
};
nav();
if (pages[P]) pages[P]();
})();
