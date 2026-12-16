
function renderDRKG(p) {
  const E = value => String(value ?? '').replace(
    /[&<>"']/g,
    c => '&#' + c.charCodeAt(0) + ';'
  );

  const labels = {
    shared_enzymes: 'Shared enzymes',
    shared_targets: 'Shared targets',
    shared_carriers: 'Shared carriers',
    shared_genes: 'Shared genes',
    shared_pathways: 'Biological pathways',
    shared_side_effects: 'Shared side effects'
  };

  const statuses = {
    available: 'All relation categories comparable',
    partial: 'Partial graph coverage',
    unavailable: 'Insufficient graph coverage'
  };

  const relations = Array.isArray(p.explanation)
    ? p.explanation : [];

  const ddi = p.known_ddi_record || {};

  const ddiText = ddi.found === true
    ? 'Known DDI record found in DRKG'
    : ddi.status === 'record_not_found_in_subset'
      ? 'No DDI record found in the available subset'
      : 'DDI record availability not determined';

  const content = relations.map(r => {
    const items = Array.isArray(r.items) ? r.items : [];
    const insufficient = r.status === 'insufficient_data';

    const count = insufficient
      ? 'N/A'
      : Number.isInteger(r.shared_count)
        ? r.shared_count : 'N/A';

    const statusText = insufficient
      ? 'Insufficient data for comparison'
      : r.status === 'shared_relations_found'
        ? 'Shared associations found'
        : r.status === 'no_shared_relation_in_graph'
          ? 'No shared association in this graph'
          : 'Relation status unknown';

    return `
      <details>
        <summary>
          ${E(labels[r.type] || r.type || 'Relation')}
          (${E(count)})
        </summary>

        <p class="nt">${E(statusText)}</p>

        ${items.length ? `
          <ul class="ls">
            ${items.map(item => `
              <li>
                ${E(item.name || item.id || 'Unknown')}
                ${item.name && item.id && item.name !== item.id
                  ? `<span class="nt">${E(item.id)}</span>`
                  : ''}
              </li>
            `).join('')}
          </ul>
          <p class="nt">
            Showing ${items.length} of ${E(count)} records.
          </p>
        ` : '<p class="nt">No records to display.</p>'}
      </details>`;
  }).join('');

  return `
    <section>
      <h4>Biological associations - DRKG</h4>

      <p class="nt">
        ${E(statuses[p.explanation_status] ||
          'Graph coverage not determined')}
      </p>

      <p><b>${E(ddiText)}</b></p>

      ${ddi.source
        ? `<p class="nt">Source: ${E(ddi.source)}</p>`
        : ''}

      ${content ||
        '<p class="nt">No biological details available.</p>'}

      <p class="nt">
        These are graph associations, not proof of a
        causal interaction or the model's internal reasoning.
        Missing records do not establish safety.
        For research use only.
      </p>
    </section>`;
}

(() => {
const P = document.body.dataset.page, AUTH = document.body.dataset.auth == '1';
const $ = s => document.querySelector(s);
const E = s => String(s).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');

const USER_ID = AUTH
  ? document.body.dataset.userId
  : 'guest';

const SESSION_SCOPE = AUTH
  ? 'ddi:user:' + USER_ID
  : 'ddi:guest';

const storageKey = k => SESSION_SCOPE + ':' + k;

function clearTemporaryData() {
  const keys = [];

  for (let i = 0; i < sessionStorage.length; i++) {
    const key = sessionStorage.key(i);

    if (key && (
      key.startsWith('ddi:user:') ||
      key.startsWith('ddi:guest:') ||
      key === 'sel' ||
      key === 'last'
    )) {
      keys.push(key);
    }
  }

  keys.forEach(key => sessionStorage.removeItem(key));
}

const previousScope = sessionStorage.getItem(
  'ddi:active_scope'
);

if (previousScope !== SESSION_SCOPE) {
  clearTemporaryData();

  sessionStorage.setItem(
    'ddi:active_scope',
    SESSION_SCOPE
  );
}

sessionStorage.removeItem('sel');
sessionStorage.removeItem('last');

const J = (k, d) => {
  try {
    return JSON.parse(
      sessionStorage.getItem(storageKey(k))
    ) ?? d;
  } catch {
    return d;
  }
};

const saveSession = (k, value) => {
  sessionStorage.setItem(
    storageKey(k),
    JSON.stringify(value)
  );
};

document.addEventListener('submit', event => {
  const form = event.target;

  if (form.matches('form[action="/accounts/logout/"]')) {
    clearTemporaryData();
    sessionStorage.removeItem('ddi:active_scope');
  }
});

const csrf = () => (document.cookie.match(/csrftoken=([^;]+)/) || [])[1] || '';
async function api(u, o = {}) {
  const r = await fetch(u, {credentials:'same-origin', ...o, headers:{'Content-Type':'application/json', 'X-CSRFToken':csrf()}});
  let j = null; try { j = await r.json(); } catch {}
  return {ok:r.ok, status:r.status, j};
}
const NM = {}, nm = id => NM[id] || id;

const mapD = x => {
  NM[x.drug_id] = x.name;
  return {
    id: x.drug_id,
    n: x.name,
    mapping_status: x.mapping_status || 'provisional'
  };
};

const drugs = async q => {
  const v = String(q || '').trim();
  if (v.length < 2) return [];

  const r = await api(
    '/api/drugs/?q=' + encodeURIComponent(v)
  );

  if (!r.ok || !Array.isArray(r.j?.results)) {
    throw r.j?.error || {code:'MODEL_UNAVAILABLE'};
  }

  return r.j.results.map(mapD);
};

const sel = () => J('sel', []);
const setSel = v => { saveSession('sel', v); if (window.onSel) onSel(); };


const isMulti = r =>
  r?.analysis_type ===
    'joint_graph_with_pairwise_sumgnn_summary';

const validResult = r =>
  r && typeof r.model_version === 'string' &&
  r.model_version !== 'mock' &&
  (
    Array.isArray(r.pairs) ||
    (
      isMulti(r) &&
      Array.isArray(r.drug_ids) &&
      Array.isArray(r.all_side_effects) &&
      r.biological_graph &&
      r.prediction_coverage
    )
  );

const analysisBadge = r => {
  const ok = isMulti(r)
    ? r.prediction_coverage.successful_pairs
    : r.pairs.filter(p => p.status === 'ok').length;

  const total = isMulti(r)
    ? r.prediction_coverage.total_pairs
    : r.pairs.length;

  return `<span class="rk u">${ok}/${total} predictions completed</span>`;
};

const EM = {ANALYSIS_FAILED:'An unexpected error occurred. Please try again.', MODEL_UNAVAILABLE:'The model is not available right now. Please try again later.', UNKNOWN_DRUG:'One of the selected drugs was not found in the database.'};
const when = r => new Date(r.t || r.created_at).toLocaleString('en-GB');

const namesOf = r => {
  const ids = isMulti(r)
    ? r.drug_ids
    : [...new Set(r.pairs.flatMap(
        p => [p.drug_a, p.drug_b]
      ))];

  return ids.map(
    i => E((r.names || NM)[i] || i)
  ).join(', ');
};


function add(id, n) {
  const s = sel();
  if (s.some(x => x.id == id)) return 'This drug is already selected.';
  if (s.length >= 10) return 'You can select at most 10 drugs.';
  s.push({id, n}); setSel(s); return n + ' added to your analysis.';
}

function suggest(q, sg) {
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
      '<li class="nt">No drugs found.</li>';

    } catch (err) {
      if (version !== searchVersion) return;

      sg.innerHTML =
        '<li class="nt">Drug search service unavailable.</li>';
    }
  };

  document.addEventListener('click', e => {
    if (e.target.closest('[data-add]')) {
      ++searchVersion;
      q.value = '';
      sg.innerHTML = '';
    }
  });
}


function multiGraph(r) {
  const g = r.biological_graph;
  const nodes = g.nodes || [];
  const edges = g.edges || [];

  const drugs = nodes.filter(n => n.type === 'drug');
  const genes = nodes.filter(n => n.type === 'gene');
  const pathways = nodes.filter(n => n.type === 'pathway');

  const nodeMap = new Map(nodes.map(n => [n.id, n]));
  const drugSet = new Set(drugs.map(n => n.id));

  const connectedDrugs = id => new Set(
    edges.filter(e =>
      (e.source === id && drugSet.has(e.target)) ||
      (e.target === id && drugSet.has(e.source))
    ).map(e => e.source === id ? e.target : e.source)
  ).size;

  const selectedGenes = genes
    .map(n => ({...n, degree: connectedDrugs(n.id)}))
    .filter(n => n.degree > 0)
    .sort((a,b) => b.degree - a.degree)
    .slice(0, 6);

  const geneSet = new Set(selectedGenes.map(n => n.id));

  const selectedPathways = pathways.filter(n =>
    edges.some(e =>
      (e.source === n.id && geneSet.has(e.target)) ||
      (e.target === n.id && geneSet.has(e.source))
    )
  ).slice(0, 4);

  const positions = new Map();

  const width = 960;
  const height = 450;

  const place = (items, y) => items.forEach((n,i) => {
    positions.set(n.id, {
      x: width * (i + 1) / (items.length + 1),
      y
    });
  });

  place(drugs, 50);
  place(selectedGenes, 225);
  place(selectedPathways, 395);

  const visibleEdges = edges.filter(e =>
    positions.has(e.source) &&
    positions.has(e.target)
  );

  const lines = visibleEdges.map(e => {
    const a = positions.get(e.source);
    const b = positions.get(e.target);

    const label = String(
      e.semantic || e.relation || 'association'
    ).replaceAll('_', ' ');

    const color = /inhibit|antagon|block/i.test(label)
      ? '#b91c1c'
      : /activat|agonis|upregulat/i.test(label)
      ? '#15803d'
      : '#64748b';

    return `<line
      x1="${a.x}" y1="${a.y}"
      x2="${b.x}" y2="${b.y}"
      stroke="${color}"
      stroke-width="1.6">
      <title>${E(nodeMap.get(e.source)?.name || e.source)}
      | ${E(label)} |
      ${E(nodeMap.get(e.target)?.name || e.target)}
      | ${E(e.relation || '')}</title>
    </line>`;
  }).join('');

  const boxes = [
    ...drugs,
    ...selectedGenes,
    ...selectedPathways
  ].map(n => {
    const p = positions.get(n.id);
    const name = String(n.name || n.id);

    const color = n.type === 'drug'
      ? '#dbeafe'
      : n.type === 'gene'
      ? '#dcfce7'
      : '#f3e8ff';

    const w = n.type === 'drug'
      ? Math.min(150, 800 / Math.max(drugs.length, 1))
      : 125;

    return `<g>
      <title>${E(name)} (${E(n.id)})</title>
      <rect x="${p.x-w/2}" y="${p.y-20}"
        width="${w}" height="40" rx="7"
        fill="${color}" stroke="#64748b"/>
      <text x="${p.x}" y="${p.y+4}"
        text-anchor="middle" font-size="14" font-weight="600"
        fill="#172033">
        ${E(name.length > 19 ? name.slice(0,17)+'...' : name)}
      </text>
    </g>`;
  }).join('');

  const nodeName = id =>
    nodeMap.get(id)?.name || id;

  return `
    <h4>Joint biological association graph</h4>

    <div style="overflow-x:auto">
      <svg viewBox="0 0 ${width} ${height}"
        width="100%" style="min-width:850px;display:block" role="img"
        aria-label="Joint biological association graph">
        ${lines}${boxes}
      </svg>
    </div>

    <p class="nt">
      Blue: drugs | Green: genes |
      Purple: pathways.
      Red links: inhibition-related associations.
      Green links: activation-related associations.
      Grey links: other biological associations.
      Hover over a link to see the connected entities
      and the original relation type.
      Hover over a node to see its full name.
    </p>

    <p class="nt">
      Overview: ${positions.size} of ${nodes.length} nodes,
      ${visibleEdges.length} of ${edges.length} links.
      The overview displays a selected subset of
      the biological graph. All links are available below.
      Connections do not establish causal direction,
      clinical effects or explanations of individual
      predicted side-effect scores.
    </p>

    <details>
      <summary>All ${edges.length} biological links</summary>
      <ul>
        ${edges.map(e => `<li>
          ${E(nodeName(e.source))}
          &mdash; ${E(String(e.semantic || e.relation || 'association').replaceAll('_', ' '))}
          &mdash; ${E(nodeName(e.target))}
          <small>(${E(e.relation || '')})</small>
        </li>`).join('')}
      </ul>
    </details>`;
}


function multiMechanisms(r) {
  const g = r.biological_graph;
  const mechanisms = g.mechanisms || [];

  const nodes = new Map(
    (g.nodes || []).map(n => [n.id, n])
  );

  const name = id => {
    const key = String(id || '');
    const clean = key.replace('Compound::', '');

    return nodes.get(key)?.name ||
      r.names?.[clean] || key;
  };

  const human = value =>
    String(value || 'association').replaceAll('_', ' ');

  const relationColor = role =>
    /inhibit|antagon|block/i.test(role)
      ? '#b91c1c'
      : /activat|agonis|upregulat/i.test(role)
      ? '#15803d'
      : '#475569';

  const relationLabel = role => ({
    inhibition: 'Inhibitor association',
    activation: 'Activator association',
    agonism: 'Agonist association',
    antagonism: 'Antagonist association',
    binding: 'Binding association',
    metabolism_association: 'Metabolism association',
    target_association: 'Target association',
    carrier_association: 'Carrier association',
    upregulation: 'Upregulation',
    downregulation: 'Downregulation'
  }[role] || human(role));

  const diagram = (drugRoles, mediator) => `
    <div style="
      display:flex;
      flex-direction:column;
      align-items:center;
      gap:10px;
      padding:18px 0;
    ">
      <div style="
        display:flex;
        justify-content:center;
        flex-wrap:wrap;
        gap:16px;
        width:100%;
      ">
        ${drugRoles.map(d => `
          <div style="
            flex:1 1 160px;
            max-width:260px;
            text-align:center;
          ">
            <div style="
              padding:12px;
              background:#e7effa;
              border:1px solid #9bb4d0;
              border-radius:8px;
              color:#173554;
              font-weight:600;
            ">
              ${E(name(d.id))}
            </div>

            <div style="padding:10px 0">
              ${d.roles.map(role => `
                <div style="
                  color:${relationColor(role)};
                  font-size:13px;
                  font-weight:600;
                ">
                  ${E(relationLabel(role))}
                </div>
              `).join('')}

              <div style="
                font-size:24px;
                color:#64748b;
              ">&#8595;</div>
            </div>
          </div>
        `).join('')}
      </div>

      <div style="
        background:#e1f3e7;
        color:#24543a;
        border:1px solid #82b698;
        border-radius:8px;
        padding:12px 25px;
        font-weight:700;
        text-align:center;
      ">
        ${E(mediator)}
      </div>

      <p class="nt">
        Knowledge graph associations.
        Diagram arrows indicate displayed relationship
        roles, not proven causal effects.
      </p>
    </div>`;

  const shared = mechanisms.filter(
    m => m.type === 'shared_biological_mediator'
  );

  const metabolic = mechanisms.filter(
    m => m.type === 'potential_metabolic_interaction'
  );

  const sharedCard = m => {
    const mediator = m.mediator_name ||
      name(m.mediator);

    const drugRoles = Object.entries(
      m.roles || {}
    ).map(([id, roles]) => ({
      id,
      roles: Array.isArray(roles) ? roles : [roles]
    }));

    return `
      <article class="cd">
        <div class="rw">
          <h4>${E(mediator)}</h4>
          <span class="rk u">
            ${drugRoles.length}/${r.drug_count} drugs
          </span>
        </div>

        ${diagram(drugRoles, mediator)}

        <h4>Biological explanation</h4>

        ${drugRoles.map(d => `
          <p>
            <b>${E(name(d.id))}</b>
            has ${E(d.roles.map(human).join(' and '))}
            associations with
            <b>${E(mediator)}</b>
            in the knowledge graph.
          </p>
        `).join('')}

        <p class="nt">
          ${m.all_selected_drugs
            ? 'This mediator is shared by all selected drugs.'
            : 'This mediator connects a subset of the selected drugs.'}
        </p>

        <details>
          <summary>Evidence details</summary>
          <p>Source: DRKG</p>
          <p>Mediator identifier: ${E(m.mediator)}</p>
          <p>Clinical effect: Not established</p>
        </details>
      </article>`;
  };

  const metabolicCard = m => {
    const actor = name(m.actor);
    const affected = name(m.affected);
    const mediator = m.mediator_name ||
      name(m.mediator);

    const chain = Array.isArray(m.chain)
      ? m.chain.map(item => {
          let value = String(item);

          for (const [id, node] of nodes) {
            if (value.includes(id)) {
              value = value.split(id).join(
                node.name || id
              );
            }
          }

          return value;
        })
      : [];

    return `
      <article class="cd">
        <h4>Potential metabolic interaction</h4>

        <div style="
          display:flex;
          flex-wrap:wrap;
          align-items:center;
          justify-content:center;
          gap:10px;
          padding:20px 0;
        ">
          ${chain.map((step,i) => `
            ${i ? '<span style="font-size:22px;color:#64748b">&rarr;</span>' : ''}
            <div style="
              border:1px solid #9bb4d0;
              border-radius:8px;
              background:#e7effa;
              color:#173554;
              padding:12px;
              text-align:center;
            ">
              ${E(step)}
            </div>
          `).join('')}
        </div>

        <h4>Biological explanation</h4>

        <p>
          The knowledge graph identifies a possible
          metabolism-related connection involving
          ${E(mediator)}.
        </p>

        ${m.actor && m.affected ? `
          <p>
            Drugs involved:
            <b>${E(actor)}</b> and
            <b>${E(affected)}</b>.
          </p>
        ` : ''}

        <p class="nt">
          The direction and magnitude of the clinical
          effect cannot be determined from these
          associations alone.
        </p>

        <details>
          <summary>Evidence details</summary>
          <p>Source: DRKG</p>
          <p>Mediator: ${E(mediator)}</p>
          <p>Clinical effect: Not established</p>
        </details>
      </article>`;
  };

  return `
    <h4>Potential biological mechanism candidates</h4>

    <p>
      ${mechanisms.length} biological mechanism
      records identified.
    </p>

    ${metabolic.length ? `
      <details>
        <summary>
          Potential metabolic interactions
          (${metabolic.length})
        </summary>
        ${metabolic.map(metabolicCard).join('')}
      </details>
    ` : ''}

    ${shared.length ? `
      <details>
        <summary>
          Shared biological mediators
          (${shared.length})
        </summary>
        ${shared.map(sharedCard).join('')}
      </details>
    ` : ''}

    ${!mechanisms.length
      ? '<p>No mechanism candidate found.</p>'
      : ''}

    <p class="nt">
      These records describe biological evidence,
      not confirmed clinical interactions.
    </p>`;
}

function multiPathways(r) {
  const g = r.biological_graph;
  const items = g.shared_pathways || [];

  const nodes = new Map(
    (g.nodes || []).map(n => [n.id, n])
  );

  return `
    <h4>Biological pathways</h4>
    <details>
      <summary>Show all ${items.length} shared pathways</summary>
      <ul>
        ${items.map(p => {
          const id = typeof p === 'string'
            ? p : p.id || p.pathway_id;

          const name = typeof p === 'object'
            ? p.name || p.pathway_name
            : null;

          return `<li>${E(
            name || nodes.get(id)?.name ||
            id || JSON.stringify(p)
          )}</li>`;
        }).join('')}
      </ul>
    </details>
    <p class="nt">
      Shared pathways alone do not prove drug interactions.
    </p>`;
}

function multiEffectTable(r, rows) {
  return `
    <div style="overflow-x:auto">
      <table style="width:100%;text-align:left">
        <thead>
          <tr>
            <th>Side effect</th>
            <th>Model score</th>
            <th>Highest-scoring pair</th>
          </tr>
        </thead>
        <tbody>
          ${rows.map(e => `
            <tr>
              <td>${E(e.name)}</td>

<td style="min-width:130px;padding:8px">
  <div style="
    display:flex;
    align-items:center;
    gap:8px;
  ">
    <div style="
      width:85px;
      height:8px;
      background:#e2e8f0;
      border-radius:5px;
      overflow:hidden;
    ">
      <div style="
        width:${Math.max(0,Math.min(100,Number(e.score)*100))}%;
        height:100%;
        background:${scoreColor(e.score_level || modelScoreLevel(e.score))};
        border-radius:5px;
      "></div>
    </div>
    <b style="color:${scoreColor(
      e.score_level || modelScoreLevel(e.score)
    )}">${displayScore(e.score)}</b>
  </div>
</td>

              <td>${(e.highest_score_pair || []).map(
                id => E(r.names?.[id] || id)
              ).join(' + ')}</td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    </div>`;
}


// FINAL_OVERALL_SCORE_V1

function scoreColor(level) {

  return ({
    low: '#15803d',
    medium: '#b45309',
    high: '#dc2626',
    no_data: '#64748b'
  })[level] || '#64748b';
}

function displayScore(value) {

  return typeof value === 'number' &&
    Number.isFinite(value) &&
    value >= 0 && value <= 1
      ? value.toFixed(4)
      : 'N/A';
}

function modelScoreLevel(value) {

  if (displayScore(value) === 'N/A') {
    return 'no_data';
  }

  return value < 0.4
    ? 'low'
    : value < 0.7
      ? 'medium'
      : 'high';
}

function overallLevelBadge(level) {

  const color = scoreColor(level);

  const label = ({
    low: 'LOW MODEL ALERT',
    medium: 'MODERATE MODEL ALERT',
    high: 'HIGH MODEL ALERT',
    no_data: 'INSUFFICIENT DATA'
  })[level] || 'UNAVAILABLE';

  return `<span style="
    display:inline-block;
    padding:6px 12px;
    border-radius:6px;
    background:${color}12;
    color:${color};
    font-weight:700;
    border:1px solid ${color}35;
    white-space:nowrap
  ">${label}</span>`;
}

function overallScorePanel(r) {

  if (!Object.prototype.hasOwnProperty.call(
    r, 'overall_score'
  )) {

    return `<p class="nt">
      Overall score unavailable for this older analysis.
      Run a new analysis to obtain the updated score.
    </p>`;
  }

  const score = r.overall_score;
  const level = r.overall_level;
  const color = scoreColor(level);

  const c = r.overall_score_coverage ||
    r.prediction_coverage;

  const coverage = (
    c.total_pairs > 0
      ? c.successful_pairs / c.total_pairs * 100
      : 0
  ).toFixed(2);

  const hasScore = displayScore(score) !== 'N/A';

  const alertMessage = ({
    low: 'Low overall model score. This does not establish that the selected drugs are safe.',
    medium: 'Moderate overall model score. Potential side-effect associations warrant further review.',
    high: 'High overall model score. High-scoring potential side-effect associations detected. Further clinical review recommended.',
    no_data: 'Insufficient model predictions. No safety or clinical risk conclusion can be made.'
  })[level] || 'Model alert unavailable.';

  return `
    <section style="
      border:1px solid #e2e8f0;
      border-radius:12px;
      padding:20px;
      margin:16px 0;
    ">

      <p class="nt" style="font-weight:700">
        MODEL-BASED INTERACTION ALERT
      </p>

      <div class="rw" style="
        justify-content:space-between;
        align-items:center;
        flex-wrap:wrap
      ">

        <strong style="
          font-size:36px;
          color:${color}
        ">${displayScore(score)}</strong>

        ${overallLevelBadge(level)}

      </div>

      <div style="
        margin:16px 0;
        padding:12px;
        border:1px solid ${color}55;
        border-left:4px solid ${color};
        border-radius:8px;
        color:#334155
      " role="status">
        <strong style="color:${color}">
          Model-based assessment
        </strong>
        <p style="margin:6px 0 0">
          ${E(alertMessage)}
        </p>
      </div>

      ${hasScore ? `
        <div style="
          position:relative;
          padding-top:16px;
          margin:12px 0
        ">

          <div style="
            position:absolute;
            left:${Math.max(0, Math.min(100, score*100))}%;
            top:0;
            transform:translateX(-50%);
            color:#334155;
            font-size:14px
          ">&#9660;</div>

          <div style="
            display:flex;
            height:10px;
            border-radius:6px;
            overflow:hidden
          ">
            <div style="width:40%;background:#16a34a"></div>
            <div style="width:30%;background:#eab308"></div>
            <div style="width:30%;background:#dc2626"></div>
          </div>

          <div style="
            display:flex;
            justify-content:space-between;
            font-size:12px;
            font-weight:600;
            margin-top:6px
          ">
            <span style="color:#15803d">LOW</span>
            <span style="color:#b45309">MEDIUM</span>
            <span style="color:#dc2626">HIGH</span>
          </div>

        </div>
      ` : ''}

      <div style="
        display:grid;
        grid-template-columns:
          repeat(auto-fit,minmax(130px,1fr));
        gap:12px;
        margin-top:20px
      ">

        ${[
          [
            'Highest Model Score',
            displayScore(r.highest_score),
            scoreColor(r.highest_score_level)
          ],
          [
            'Prediction Coverage',
            coverage + '%',
            '#334155'
          ],
          [
            'Selected Drugs',
            E(r.drug_count),
            '#334155'
          ],
          [
            'Side Effect Labels',
            E(r.side_effect_count),
            '#334155'
          ]
        ].map(([label,value,col]) => `
          <div style="
            padding:12px;
            border:1px solid #e2e8f0;
            border-radius:8px
          ">
            <div class="nt">${label}</div>
            <strong style="
              font-size:21px;
              color:${col}
            ">${value}</strong>
          </div>
        `).join('')}

      </div>

      <p class="nt" style="margin-top:14px">
        ${E(c.successful_pairs)} /
        ${E(c.total_pairs)} pairs evaluated.
      </p>

      ${r.overall_score_partial ? `
        <p class="warn">
          Incomplete prediction coverage.
          Unavailable pairs are excluded from the average.
          Missing predictions do not establish safety.
        </p>
      ` : ''}

      ${level === 'no_data' ? `
        <p class="warn">
          No model predictions available.
          An overall score cannot be calculated.
        </p>
      ` : ''}

      ${level !== 'high' &&
        r.highest_score_level === 'high' ? `
        <p class="warn">
          At least one evaluated pair has a high model
          score despite the lower overall average.
        </p>
      ` : ''}

      <p class="nt">
        Overall score is the mean of available pair
        maximum side-effect scores. Alert levels describe
        model outputs, not clinical risk, severity or
        patient-specific probability.
      </p>

    </section>`;
}

function detailedPairScores(r) {

  if (!Array.isArray(r.pair_score_details)) {
    return '';
  }

  return `
    <details style="margin:16px 0">
      <summary style="cursor:pointer;font-weight:600">
        Detailed Pair Analysis
        (${r.pair_score_details.length})
      </summary>

      <div style="overflow-x:auto;margin-top:12px">

        <table style="width:100%;text-align:left">
          <thead>
            <tr>
              <th>Drug pair</th>
              <th>Maximum score</th>
              <th>Score level</th>
            </tr>
          </thead>

          <tbody>
            ${r.pair_score_details.map(p => `
              <tr>
                <td style="padding:10px">
                  ${(p.drug_ids || []).map((id,i) =>
                    E(p.drug_names?.[i] ||
                      r.names?.[id] || id)
                  ).join(' + ')}

                  ${p.status !== 'ok' ? `
                    <div class="nt">
                      ${E(p.reason || p.status)}
                    </div>
                  ` : ''}
                </td>

                <td>${displayScore(p.score)}</td>

                <td>
                  ${overallLevelBadge(p.score_level)}
                </td>
              </tr>
            `).join('')}
          </tbody>
        </table>

      </div>
    </details>`;
}



// V2.1 expanded pairwise biological evidence

function pairBiologicalEvidence(r) {

  const pairs = r.pair_biological_evidence;

  if (!Array.isArray(pairs)) {
    return `<p class="nt">
      Expanded pair evidence is unavailable
      for this older analysis.
    </p>`;
  }

  const summary = r.biological_evidence_summary || {};

  return `
    <h4>Pairwise Biological Evidence</h4>

    <p>
      ${E(summary.pairs_with_paths ?? 0)} /
      ${pairs.length} pairs with biological paths
    </p>

    <p>
      Total biological paths:
      <b>${E(summary.total_biological_paths ?? 0)}</b>
    </p>

    <p>
      Known DDI records:
      <b>${E(summary.known_ddi_pairs ?? 0)}</b>
    </p>

    <p class="nt">
      Full DRKG post-hoc associations.
      These records are independent of model scores
      and do not establish clinical causality.
    </p>

    <details>
      <summary>
        Explore biological evidence (${pairs.length} pairs)
      </summary>

      ${pairs.map((p,i) => `
        <details
          data-pair-evidence="${i}"
          style="margin:12px 0">

          <summary>
            ${p.drug_ids.map((id,j) =>
              E(p.drug_names?.[j] ||
                r.names?.[id] || id)
            ).join(' + ')}

            | ${E(p.biological_path_count ?? 0)} paths
          </summary>

          <div data-evidence-content></div>
        </details>
      `).join('')}

    </details>`;
}

function pairEvidenceContent(p) {

  const paths = p.biological_paths || [];
  const categories = p.shared_biological_evidence || [];
  const known = p.known_ddi_record || {};

  const ddiText = known.found === true
    ? 'Record found in DRKG / DrugBank'
    : known.found === false
      ? 'Record not found in indexed graph'
      : 'Insufficient data';

  const categoryNames = {
    shared_enzymes: 'Shared enzymes',
    shared_targets: 'Shared targets',
    shared_carriers: 'Shared carriers',
    shared_genes: 'Shared genes',
    shared_pathways: 'Shared pathways',
    shared_side_effects: 'Shared side effects'
  };

  return `
    <article class="cd">

      <p>
        <b>Prediction status:</b>
        ${E(p.prediction_status)}
      </p>

      <p>
        <b>Explanation status:</b>
        ${E(p.explanation_status)}
      </p>

      <p>
        <b>Known DDI Record:</b>
        ${E(ddiText)}
      </p>

      <p class="nt">
        Source: ${E(known.source || 'Unavailable')}
      </p>

      <h4>Biological relationship paths</h4>

      ${paths.length ? paths.map(path => `
        <article class="cd">

          <p>
            <b>${E(
              String(path.evidence || 'association')
                .replaceAll('_',' ')
            )}</b>
          </p>

          <div style="
            display:flex;
            align-items:center;
            justify-content:center;
            flex-wrap:nowrap;
            overflow-x:auto;
            justify-content:flex-start;
            gap:12px;
            padding:16px 0">

            ${(path.path || []).map((node,i) => `

              ${i ? `
                <div style="text-align:center">
                  <small>${E(
                    path.relations?.[i-1] || 'association'
                  )}</small>
                  <div style="font-size:22px">
                    &#8212;
                  </div>
                </div>
              ` : ''}

              <div style="
                padding:12px;
                border:1px solid #9bb4d0;
                border-radius:8px;
                background:${node.type === 'drug'
                  ? '#e7effa' : '#e1f3e7'};
                color:#173554;
                text-align:center">

                <b>${E(node.name || node.id)}</b>
                <div>${E(node.type)}</div>

              </div>

            `).join('')}

          </div>

          <p class="nt">
            Source: ${E(path.source || 'DRKG')}
          </p>

          <p class="nt">
            Explanation graph:
            ${E(path.graph_version || 'Unavailable')}
          </p>

        </article>
      `).join('') : `
        <p>No precomputed biological path available.</p>
      `}

      <h4>Shared biological relationships</h4>

      ${categories.map(item => `
        <details style="margin:8px 0">
          <summary>
            ${E(categoryNames[item.type] || item.type)}
            (${E(item.shared_count ?? 0)})
          </summary>

          <p>
            ${E(String(item.status || '')
              .replaceAll('_',' '))}
          </p>

          <p class="nt">
            Source: ${E(item.source || 'Unavailable')}
          </p>

          ${(item.items || []).length ? `
            <ul>
              ${item.items.map(x => `
                <li>${E(x.name || x.id)}</li>
              `).join('')}
            </ul>
          ` : '<p>No shared records available.</p>'}

        </details>
      `).join('')}

      <p class="nt">
        Shared DRKG side effects use UMLS terminology
        and are not directly aligned with predicted
        MedDRA labels.
      </p>

      <p class="nt">
        Missing graph records do not establish safety.
        Biological paths do not establish causal direction.
      </p>

    </article>`;
}

function bindPairBiologicalEvidence(r, container) {

  container.querySelectorAll(
    '[data-pair-evidence]'
  ).forEach(el => {

    el.addEventListener('toggle', () => {

      if (!el.open || el.dataset.loaded === '1') return;

      const index = Number(el.dataset.pairEvidence);
      const pair = r.pair_biological_evidence?.[index];
      const target = el.querySelector(
        '[data-evidence-content]'
      );

      if (!pair || !target) return;

      target.innerHTML = pairEvidenceContent(pair);
      el.dataset.loaded = '1';

    });

  });
}

function saveAnalysisForResults(result, historyId) {

  const size = new Blob([
    JSON.stringify(result)
  ]).size;

  const id = historyId || result.history_id;

  // Large saved results are loaded from server history.
  if (size > 2000000 && id &&
      result.history_saved !== false) {

    saveSession('last', {
      history_reference: id
    });

  } else {

    saveSession('last', result);

  }
}

async function loadAnalysisForResults() {

  const stored = J('last', null);

  if (!stored?.history_reference) {
    return stored;
  }

  const response = await api('/api/history/');

  if (!response.ok) {
    throw new Error('History unavailable');
  }

  const item = response.j.results.find(
    a => String(a.id) ===
      String(stored.history_reference)
  );

  if (!item) {
    throw new Error('Saved analysis unavailable');
  }

  return item.result;
}


function renderMulti(r) {
  const c = r.prediction_coverage;

  return `
    <div class="okb">
      Analysis completed: ${r.drug_count} drugs selected.
    </div>

    <h1>${namesOf(r)}</h1>
    <p class="nt">${when(r)}</p>

    <article class="cd">
      <div class="rw">
        <h3>Multi-drug interaction analysis</h3>
        ${analysisBadge(r)}
      </div>

      ${overallScorePanel(r)}

       <p>Prediction status: ${E(r.prediction_status)}</p>
      <p>Clinical risk assessment: Not assessed</p>
      <p class="nt">Model: ${E(r.model_version)}</p>

      ${multiGraph(r)}
      ${multiMechanisms(r)}
      ${multiPathways(r)}
      ${pairBiologicalEvidence(r)}

      <h4>Top 10 side effect scores</h4>

      ${r.side_effect_count
        ? multiEffectTable(r, r.top_10_side_effects)
        : '<p>No model predictions available.</p>'}

      <details>
        <summary>Show all ${r.side_effect_count} side effect scores</summary>
        ${multiEffectTable(r, r.all_side_effects)}
      </details>

      ${detailedPairScores(r)}

       <h4>Prediction coverage</h4>

      <p>
        ${c.successful_pairs} / ${c.total_pairs}
        available pair predictions
      </p>

      ${c.missing_pairs.length ? `
        <details>
          <summary>
            ${c.missing_pairs.length} unavailable predictions
          </summary>
          <ul>
            ${c.missing_pairs.map(p => `<li>
              ${p.drug_ids.map(id =>
                E(r.names?.[id] || id)
              ).join(' + ')}
              : ${E(p.status)}
            </li>`).join('')}
          </ul>
        </details>
      ` : ''}

      <p class="nt">${E(r.note || '')}</p>
    </article>

    ${r.history_saved === false
      ? '<p class="warn">History could not be saved.</p>'
      : ''}

    <p class="warn">
      Research prototype only.
      Scores are not clinical probabilities.
      Higher-order interactions are not directly modeled.
      DrugBank mappings are provisional.
    </p>

    <div class="rw">
      <a class="bt" href="/analysis/">New analysis</a>
      <a class="bt b2" href="/history/">History</a>
    </div>`;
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
      '<p>Clinical risk assessment: Not assessed</p>' +
      '<p class="nt">Missing predictions do not establish safety.</p>' +
      '<p class="nt">DRKG information below is independent of the model prediction.</p>' +
      renderDRKG(p) +
      '</article>';
  }

  if (p.status !== 'ok') {
    return heading +
      '<p>Prediction could not be completed. Clinical risk assessment: Not assessed.</p></article>';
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

    <p>Clinical risk assessment: Not assessed</p>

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




const histCard = (a, i) => {
  const r = a.result;

  if (isMulti(r)) {
    return `<article class="cd">
      <div class="rw">
        <b>${when(a)}</b>
        ${analysisBadge(r)}
      </div>
      <p>${namesOf(r)}</p>

      ${Object.prototype.hasOwnProperty.call(
        r, 'overall_score'
      ) ? `
        <div class="rw" style="flex-wrap:wrap">
          <b>
            Overall score:
            ${displayScore(r.overall_score)}
          </b>
          ${overallLevelBadge(r.overall_level)}
        </div>

        <p class="nt">
          Coverage:
          ${E(r.prediction_coverage.successful_pairs)}
          /
          ${E(r.prediction_coverage.total_pairs)}
        </p>
      ` : `
        <p class="nt">
          Overall score unavailable for older analysis.
        </p>
      `}
      <p class="nt">
        ${r.drug_count} drugs |
        ${E(r.prediction_status)}
      </p>
      <p class="nt">Clinical risk assessment: Not assessed</p>
      <div class="rw">
        <button class="bt b2 sm" data-view="${i}">
          View details
        </button>
        <button class="x" data-del="${E(a.id)}">
          Delete
        </button>
      </div>
    </article>`;
  }

  const ok = r.pairs.filter(
    p => p.status === 'ok'
  ).length;

  const nd = r.pairs.filter(
    p => p.status === 'no_data'
  ).length;

  const errors = r.pairs.filter(
    p => p.status === 'error'
  ).length;

  return `<article class="cd">
    <div class="rw">
      <b>${when(a)}</b>
      ${analysisBadge(r)}
    </div>
    <p>${namesOf(r)}</p>
    <p class="nt">
      Successful: ${ok} |
      No data: ${nd} |
      Errors: ${errors}
    </p>
    <p class="nt">Clinical risk assessment: Not assessed</p>
    <div class="rw">
      <button class="bt b2 sm" data-view="${i}">
        View details
      </button>
      <button class="x" data-del="${E(a.id)}">
        Delete
      </button>
    </div>
  </article>`;
};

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
    suggest($('#q'), $('#sg'));

    try {
      const health = await api('/api/health/');
      const count = health.j?.sumgnn?.available_drugs;

      $('#st-drugs').textContent =
        health.ok && health.j?.model_available === true &&
        Number.isInteger(count) ? count : 'Unavailable';

    } catch {
      $('#st-drugs').textContent = 'Unavailable';
    }

    if (!AUTH) {
      $('#st-an').textContent = '-';
      $('#recent').innerHTML = loginCard;
      return;
    }

    try {
      const h = await api('/api/history/');

      if (!h.ok) throw new Error('History unavailable');

      const list = h.j.results.filter(
        a => validResult(a.result)
      );

      $('#st-an').textContent = list.length;

      $('#recent').innerHTML = list.slice(0, 3)
        .map(a => `<div class="cd">
          <div class="rw">
            <b>${when(a)}</b>
            ${analysisBadge(a.result)}
          </div>
          <p>${namesOf(a.result)}</p>
        </div>`).join('') ||
        '<div class="cd"><p>No real analyses yet.</p></div>';

    } catch {
      $('#st-an').textContent = '-';
      $('#recent').innerHTML =
        '<p>Analysis history unavailable.</p>';
    }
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
                 href="/drugs/${encodeURIComponent(d.id)}/">
                Details
              </a>
              <button class="bt"
                data-add="${E(d.id)}"
                data-n="${E(d.n)}">
                Add to analysis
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
            Add to analysis
          </button>
          <a class="bt b2" href="/analysis/">
            Go to analysis
          </a>
        </div>`;

    } catch (err) {
      out.innerHTML =
        '<p>Drug information service unavailable.</p>';
    }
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
        const r = await api('/api/multidrug/', {method:'POST', body:JSON.stringify({drugs:s.map(x => x.id)}), signal:ctl.signal});
        if (!r.ok) throw (r.j && r.j.error) || {code:'ANALYSIS_FAILED'};
        const res = r.j;

        if (!validResult(res)) {
          throw {code:'ANALYSIS_FAILED'};
        }

        saveAnalysisForResults(res);

        location.href = '/results/';
      } catch (err) {
        if (err.name == 'AbortError') show('fm');
        else { $('#errm').textContent = EM[err.code] || EM.ANALYSIS_FAILED; show('er'); }
      } finally { clearTimeout(t); }
    };
    onSel();
  },

  async results() {
    if (!AUTH) {
      location.replace('/accounts/login/');
      return;
    }

    const o = $('#out');
    let r;

    try {
      r = await loadAnalysisForResults();
    } catch (err) {
      o.innerHTML = `<div class="cd">
        <h2>Saved analysis unavailable</h2>
        <p>Open your history or run a new analysis.</p>
        <a class="bt" href="/history/">History</a>
      </div>`;
      return;
    }

    if (!validResult(r)) {
      o.innerHTML = `<div class="cd">
        <h2>No real analysis yet</h2>
        <p>Run a new analysis to see model results.</p>
        <a class="bt" href="/analysis/">New analysis</a>
      </div>`;
      return;
    }

    Object.assign(NM, r.names || {});

    if (isMulti(r)) {
      o.innerHTML = renderMulti(r);
      bindPairBiologicalEvidence(r, o);
      return;
    }

    const ok = r.pairs.filter(
      p => p.status === 'ok'
    ).length;

    const nd = r.pairs.filter(
      p => p.status === 'no_data'
    ).length;

    const errors = r.pairs.filter(
      p => p.status === 'error'
    ).length;

    o.innerHTML = `
      <div class="okb">
        Analysis complete: ${r.pairs.length} pairs evaluated.
      </div>

      <h1>${namesOf(r)}</h1>
      <p class="nt">${when(r)}</p>

      <div class="cd">
        <p>Successful predictions: ${ok}</p>
        <p>No indexed prediction: ${nd}</p>
        <p>Errors: ${errors}</p>
        <p><b>Clinical risk assessment: Not assessed</b></p>
        <p class="nt">Model: ${E(r.model_version)}</p>
        <p class="nt">Graph: ${E(r.graph_version || 'Unavailable')}</p>
      </div>

      ${r.history_saved === false
        ? '<p class="warn">Analysis completed, but history could not be saved.</p>'
        : ''}

      <p class="nt">${E(r.note || '')}</p>

      ${r.pairs.map(card).join('')}

      <p class="warn">
        Research prototype only.
        Model scores are not calibrated clinical probabilities.
        Biological associations do not establish clinical causality.
      </p>

      <div class="rw">
        <a class="bt" href="/analysis/">New analysis</a>
        <a class="bt b2" href="/history/">History</a>
      </div>`;
  },

  async history() {
    const o = $('#out'); let list = [];
    const draw = () => { o.innerHTML = list.map(histCard).join('') || '<div class="cd"><p>No saved analyses yet.</p><div class="rw"><a class="bt" href="/analysis/">New analysis</a></div></div>'; };
    o.innerHTML = '<p class="nt" role="status">Loading…</p>';
    const h = await api('/api/history/');
    if (!h.ok) { o.innerHTML = '<div class="cd er" role="alert"><p>Your history could not be loaded.</p></div>'; return; }
    list = h.j.results.filter(a => validResult(a.result)); draw();
    o.onclick = async e => {
      const v = e.target.closest('[data-view]'), d = e.target.closest('[data-del]');
      if (v) { saveAnalysisForResults(
        list[v.dataset.view].result,
        list[v.dataset.view].id
      ); location.href = '/results/'; }
      if (d) { const r = await api('/api/history/' + d.dataset.del + '/', {method:'DELETE'}); if (r.ok) { list = list.filter(a => a.id != d.dataset.del); draw(); } }
    };
  }
};
if (pages[P]) pages[P]();
})();


// Reload restored pages to recheck the server session.
window.addEventListener('pageshow', event => {
  if (event.persisted) {
    location.reload();
  }
});
