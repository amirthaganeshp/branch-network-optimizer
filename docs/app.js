const SEG_COLORS = ['#38bdf8', '#34d399', '#fbbf24', '#f472b6', '#a78bfa', '#fb7185'];

const themeToggle = document.getElementById('themeToggle');
if (themeToggle) {
  themeToggle.addEventListener('click', () => {
    const cur = document.documentElement.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', cur);
    try { localStorage.setItem('theme', cur); } catch (e) {}
  });
}

function money(val) {
  return `$${Math.round(val).toLocaleString()}`;
}

function renderKPIs(data, sol) {
  const totalDemand = data.customers.reduce((acc, c) => acc + c.demand, 0);
  const cards = [
    { val: data.customers.length, lbl: `Customer Nodes (${data.best_k} K-Means Clusters)` },
    { val: totalDemand.toLocaleString(), lbl: 'Total Regional Demand' },
    { val: money(sol.total_cost), lbl: `Optimal Total Cost (${sol.opened_branches.length} Open)` },
    { val: `${sol.avg_distance.toFixed(2)} mi`, lbl: 'Mean Service Distance' },
  ];
  document.getElementById('kpiGrid').innerHTML = cards
    .map((c) => `<div class="kpi-card"><div class="kpi-val">${c.val}</div><div class="kpi-lbl">${c.lbl}</div></div>`)
    .join('');
}

function renderMap(data, sol, selectedBranch, showLines, onSelectBranch) {
  const w = 520;
  const h = 380;
  const pad = 28;
  const sx = (v) => pad + (v / 100) * (w - pad * 2);
  const sy = (v) => h - pad - (v / 100) * (h - pad * 2);

  const custById = Object.fromEntries(data.customers.map((c) => [c.customer_id, c]));
  const branchById = Object.fromEntries(data.branches.map((b) => [b.branch_id, b]));
  const openSet = new Set(sol.opened_branches);

  const linesSvg = showLines
    ? sol.assignments
        .map((a) => {
          const c = custById[a.customer_id];
          const b = branchById[a.branch_id];
          const highlighted = !selectedBranch || selectedBranch === a.branch_id;
          return `<line x1="${sx(c.x).toFixed(1)}" y1="${sy(c.y).toFixed(1)}" x2="${sx(b.x).toFixed(1)}" y2="${sy(b.y).toFixed(1)}" stroke="${SEG_COLORS[c.segment % SEG_COLORS.length]}" stroke-width="${highlighted ? 1.2 : 0.5}" opacity="${highlighted ? 0.48 : 0.12}" />`;
        })
        .join('')
    : '';

  const custSvg = data.customers
    .map((c) => {
      const assign = sol.assignments.find((a) => a.customer_id === c.customer_id);
      const dimmed = selectedBranch && assign && assign.branch_id !== selectedBranch;
      const r = 3 + (c.demand / 48) * 3.5;
      return `<circle cx="${sx(c.x).toFixed(1)}" cy="${sy(c.y).toFixed(1)}" r="${r.toFixed(1)}" fill="${SEG_COLORS[c.segment % SEG_COLORS.length]}" opacity="${dimmed ? 0.2 : 0.9}" />`;
    })
    .join('');

  const branchSvg = data.branches
    .map((b) => {
      const x = sx(b.x);
      const y = sy(b.y);
      const isOpen = openSet.has(b.branch_id);
      const isSel = selectedBranch === b.branch_id;
      const fill = isOpen ? '#34d399' : '#64748b';
      const stroke = isSel ? '#ffffff' : '#0b1020';
      const pts = `${x},${y - 9} ${x - 8},${y + 6} ${x + 8},${y + 6}`;
      return `
        <g class="branch-marker" data-id="${b.branch_id}" style="cursor:pointer">
          <polygon points="${pts}" fill="${fill}" stroke="${stroke}" stroke-width="${isSel ? 2.5 : 1.4}" />
          <text x="${x}" y="${y + 18}" text-anchor="middle" fill="currentColor" font-size="10" font-weight="700">${b.branch_id}</text>
        </g>
      `;
    })
    .join('');

  const container = document.getElementById('networkMap');
  container.innerHTML = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Branch network map">${linesSvg}${custSvg}${branchSvg}</svg>`;
  container.querySelectorAll('.branch-marker').forEach((el) => {
    el.addEventListener('click', () => {
      const id = el.dataset.id;
      onSelectBranch(selectedBranch === id ? null : id);
    });
  });
}

function renderInspector(sol, selectedBranch) {
  const box = document.getElementById('branchInspector');
  if (!selectedBranch) {
    box.innerHTML = `
      <h3>Optimal Network (${sol.opened_branches.length} Branches)</h3>
      <p class="muted">Click any branch triangle or table row to isolate its catchment area.</p>
      <div class="stat-list">
        <div class="stat-item"><span>Opened Sites</span><strong>${sol.opened_branches.join(', ')}</strong></div>
        <div class="stat-item"><span>Fixed Opening Cost</span><strong>${money(sol.fixed_cost)}</strong></div>
        <div class="stat-item"><span>Transport Cost</span><strong>${money(sol.transport_cost)}</strong></div>
        <div class="stat-item"><span>Total Optimal Cost</span><strong>${money(sol.total_cost)}</strong></div>
      </div>
    `;
    return;
  }

  const row = sol.branch_utilization.find((b) => b.branch_id === selectedBranch);
  const served = sol.assignments.filter((a) => a.branch_id === selectedBranch);
  const avgD = served.length
    ? (served.reduce((s, a) => s + a.distance, 0) / served.length).toFixed(2)
    : '0.00';

  box.innerHTML = `
    <h3>${row.branch_id} · ${row.name}</h3>
    <p class="muted">${row.opened ? 'Opened in optimal MILP solution' : 'Not opened under this budget'}</p>
    <div class="stat-list">
      <div class="stat-item"><span>Assigned Customers</span><strong>${served.length}</strong></div>
      <div class="stat-item"><span>Demand / Capacity</span><strong>${row.assigned_demand} / ${row.capacity} (${row.utilization_pct}%)</strong></div>
      <div class="stat-item"><span>Fixed Opening Cost</span><strong>${money(row.fixed_cost)}</strong></div>
      <div class="stat-item"><span>Avg Customer Distance</span><strong>${avgD} mi</strong></div>
    </div>
  `;
}

function renderElbowChart(diag) {
  const w = 440;
  const h = 230;
  const pad = 36;
  const maxI = Math.max(...diag.map((d) => d.inertia));
  const minI = Math.min(...diag.map((d) => d.inertia));
  const x = (i) => pad + (i / (diag.length - 1)) * (w - pad * 2);
  const yIn = (v) => h - pad - ((v - minI) / (maxI - minI || 1)) * (h - pad * 2);
  const ySil = (v) => h - pad - v * (h - pad * 2);

  const inertiaPath = diag
    .map((d, i) => `${i === 0 ? 'M' : 'L'}${x(i).toFixed(1)},${yIn(d.inertia).toFixed(1)}`)
    .join(' ');
  const silPath = diag
    .map((d, i) => `${i === 0 ? 'M' : 'L'}${x(i).toFixed(1)},${ySil(d.silhouette).toFixed(1)}`)
    .join(' ');

  const labels = diag
    .map((d, i) => `<text x="${x(i).toFixed(1)}" y="${h - 10}" text-anchor="middle" fill="#94a3b8" font-size="11">k=${d.k}</text>`)
    .join('');

  document.getElementById('elbowChart').innerHTML = `
    <svg viewBox="0 0 ${w} ${h}">
      <rect x="${pad}" y="${pad}" width="${w - pad * 2}" height="${h - pad * 2}" fill="none" stroke="rgba(148,163,184,0.25)" />
      <path d="${inertiaPath}" fill="none" stroke="#38bdf8" stroke-width="2.5" />
      <path d="${silPath}" fill="none" stroke="#34d399" stroke-width="2.5" stroke-dasharray="5 3" />
      ${labels}
    </svg>
    <div class="muted" style="font-size:12px;margin-top:6px;">
      Blue solid: Inertia (Elbow) · Green dashed: Silhouette Score
    </div>
  `;
}

function renderCostBars(scenarios) {
  const entries = Object.values(scenarios);
  const maxCost = Math.max(...entries.map((s) => s.total_cost));
  document.getElementById('costBars').innerHTML = entries
    .map((s) => {
      const fW = (s.fixed_cost / maxCost) * 100;
      const tW = (s.transport_cost / maxCost) * 100;
      return `
        <div>
          <div class="bar-top">
            <span><strong>${s.max_branches} Branches</strong> (avg ${s.avg_distance.toFixed(1)} mi)</span>
            <span>${money(s.total_cost)}</span>
          </div>
          <div class="bar-track">
            <div class="bar-fixed" style="width:${fW.toFixed(1)}%" title="Fixed ${money(s.fixed_cost)}"></div>
            <div class="bar-trans" style="width:${tW.toFixed(1)}%" title="Transport ${money(s.transport_cost)}"></div>
          </div>
        </div>
      `;
    })
    .join('');
}

function renderTable(sol, selectedBranch, onSelectBranch) {
  const body = document.getElementById('branchTableBody');
  body.innerHTML = sol.branch_utilization
    .map((b) => `
      <tr class="${selectedBranch === b.branch_id ? 'selected' : ''}" data-id="${b.branch_id}">
        <td><strong>${b.branch_id}</strong></td>
        <td>${b.name}</td>
        <td><span class="pill ${b.opened ? 'open' : 'closed'}">${b.opened ? 'OPEN' : 'CLOSED'}</span></td>
        <td class="num">${money(b.fixed_cost)}</td>
        <td class="num">${b.assigned_demand.toLocaleString()}</td>
        <td class="num">${b.capacity.toLocaleString()}</td>
        <td class="num">${b.utilization_pct}%</td>
      </tr>
    `)
    .join('');

  body.querySelectorAll('tr').forEach((tr) => {
    tr.addEventListener('click', () => {
      const id = tr.dataset.id;
      onSelectBranch(selectedBranch === id ? null : id);
    });
  });
}

async function boot() {
  const resp = await fetch('data/dashboard.json');
  const data = await resp.json();

  let activeBudget = '4';
  let selectedBranch = null;
  let showLines = true;

  const budgetWrap = document.getElementById('budgetButtons');
  budgetWrap.innerHTML = Object.keys(data.scenarios)
    .map((k) => `<button type="button" class="seg-btn" data-k="${k}">${k} Branches</button>`)
    .join('');

  const update = () => {
    const sol = data.scenarios[activeBudget];
    budgetWrap.querySelectorAll('.seg-btn').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.k === activeBudget);
    });
    renderKPIs(data, sol);
    renderMap(data, sol, selectedBranch, showLines, (id) => {
      selectedBranch = id;
      update();
    });
    renderInspector(sol, selectedBranch);
    renderTable(sol, selectedBranch, (id) => {
      selectedBranch = id;
      update();
    });
  };

  budgetWrap.querySelectorAll('.seg-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      activeBudget = btn.dataset.k;
      selectedBranch = null;
      update();
    });
  });

  document.getElementById('toggleLines').addEventListener('change', (e) => {
    showLines = e.target.checked;
    update();
  });

  renderElbowChart(data.k_diagnostics);
  renderCostBars(data.scenarios);
  update();
}

boot();
