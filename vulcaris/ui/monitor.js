/* Live resource and inference monitor. All values are readings from this PC; missing sensors say so. */
const monitorState = {samples: [], seq: 0, busy: false, latest: null, sensors: {}, interval: 2, hover: {}};
const MONITOR_WINDOW_S = 600;
const SVG_NS = 'http://www.w3.org/2000/svg';

function fmtNum(value, digits = 1) {
  return value == null || !Number.isFinite(value) ? '—' : value.toLocaleString(undefined, {maximumFractionDigits: digits, minimumFractionDigits: digits});
}

function svgEl(tag, attrs = {}) {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
  return el;
}

async function pollMonitor() {
  if (document.hidden || monitorState.busy) return;
  monitorState.busy = true;
  try {
    const data = await fetch('/api/monitor?since=' + monitorState.seq).then(r => r.json());
    if (data.sequence < monitorState.seq) monitorState.samples = [];  // server restarted
    monitorState.seq = data.sequence;
    monitorState.interval = data.interval_s || 2;
    monitorState.sensors = data.sensors || {};
    monitorState.samples.push(...(data.samples || []).filter(s => !s.error));
    const cutoff = Date.now() / 1000 - MONITOR_WINDOW_S;
    monitorState.samples = monitorState.samples.filter(s => s.time >= cutoff);
    monitorState.latest = monitorState.samples[monitorState.samples.length - 1] || null;
    renderHeadroom(monitorState.latest);
    if (typeof currentView !== 'undefined' && currentView === 'monitor') {
      renderMonitor(data);
      pollRequests();
    }
  } catch {
    if (byId('monitorSampling')) byId('monitorSampling').textContent = 'Monitor unavailable';
  } finally {
    monitorState.busy = false;
  }
}

function primaryGpu(sample) {
  const gpus = sample?.gpus || [];
  return gpus.find(g => g.dedicated_total_gib) || gpus[0] || null;
}

/* Sidebar and top bar use the cheap live sample instead of a full hardware scan. */
function renderHeadroom(sample) {
  const memory = sample?.memory;
  const gpu = primaryGpu(sample);
  if (!memory) return;
  const total = gpu?.dedicated_total_gib, used = gpu?.dedicated_used_gib;
  const pill = byId('topbarVramPill'), side = byId('sidebarHeadroomVal');
  if (total && used != null) {
    pill.textContent = `VRAM ${used.toFixed(1)}/${total.toFixed(1)}G · RAM ${memory.ram_available_gib.toFixed(0)}G free`;
    side.textContent = `${(total - used).toFixed(1)} GB VRAM free ›`;
  } else {
    pill.textContent = `RAM ${memory.ram_available_gib.toFixed(1)}/${memory.ram_total_gib.toFixed(1)}G free`;
    side.textContent = `${memory.ram_available_gib.toFixed(1)} GB RAM free ›`;
  }
}

function tile(label, value, note, pct, side, neutral = false) {
  const card = document.createElement('div');
  card.className = 'stat-card';
  const head = document.createElement('div');
  head.className = 'stat-label';
  const name = document.createElement('span');
  name.textContent = label;
  const extra = document.createElement('span');
  extra.textContent = side || '';
  head.append(name, extra);
  const big = document.createElement('div');
  big.className = 'stat-value';
  big.textContent = value;
  card.append(head, big);
  if (pct != null) {
    const meter = document.createElement('div');
    meter.className = 'stat-meter';
    meter.setAttribute('role', 'meter');
    meter.setAttribute('aria-label', label);
    meter.setAttribute('aria-valuemin', '0');
    meter.setAttribute('aria-valuemax', '100');
    meter.setAttribute('aria-valuenow', String(Math.round(pct)));
    const fill = document.createElement('div');
    fill.className = 'stat-meter-fill';
    fill.style.width = Math.max(0, Math.min(100, pct)) + '%';
    fill.dataset.level = neutral ? 'ok' : pct >= 95 ? 'critical' : pct >= 85 ? 'warning' : 'ok';
    meter.append(fill);
    card.append(meter);
  }
  const small = document.createElement('div');
  small.className = 'monitor-note';
  small.textContent = note;
  card.append(small);
  return card;
}

function unavailable(reason) {
  return 'Unavailable · ' + reason;
}

function renderTiles(sample) {
  const tiles = [];
  const engine = sample.engine || {};
  const loaded = engine.pid != null;
  tiles.push(tile('CPU', sample.cpu_pct == null ? '—' : fmtNum(sample.cpu_pct, 0) + '%',
    sample.cpu_pct == null ? unavailable('Windows performance counters are not readable')
      : loaded && engine.cpu_pct != null ? `Engine ${fmtNum(engine.cpu_pct, 0)}% of all cores` : 'All processes',
    sample.cpu_pct, 'Load'));
  for (const gpu of sample.gpus || []) {
    const name = gpu.name || 'Graphics adapter';
    const used = gpu.dedicated_used_gib, total = gpu.dedicated_total_gib;
    const value = used == null ? '—' : total ? `${fmtNum(used)} / ${fmtNum(total)} GiB` : `${fmtNum(used)} GiB`;
    const parts = [name];
    parts.push(gpu.shared_used_gib == null ? 'Shared memory unavailable' : `${fmtNum(gpu.shared_used_gib, 2)} GiB shared`);
    tiles.push(tile('GPU memory', value, parts.join(' · '), total && used != null ? used / total * 100 : null,
      gpu.utilization_pct == null ? 'Load unavailable' : fmtNum(gpu.utilization_pct, 0) + '% load'));
    const sensors = [];
    sensors.push(gpu.temperature_c == null ? 'Temperature unavailable' : fmtNum(gpu.temperature_c, 0) + ' °C');
    sensors.push(gpu.power_w == null ? 'Power unavailable'
      : `${fmtNum(gpu.power_w, 0)} W` + (gpu.power_limit_w ? ` of ${fmtNum(gpu.power_limit_w, 0)} W` : ''));
    tiles.push(tile('GPU sensors', sensors.join(' · '),
      gpu.source === 'nvml' ? name + ' · NVIDIA driver' : name + ' · this driver does not report temperature or power to Vulcaris',
      gpu.power_w != null && gpu.power_limit_w ? gpu.power_w / gpu.power_limit_w * 100 : null, 'Power', true));
  }
  if (!(sample.gpus || []).length) {
    tiles.push(tile('GPU', '—', unavailable('no GPU sensor was found'), null, ''));
  }
  const memory = sample.memory;
  if (memory) {
    const engineMem = engine.working_set_gib != null ? ` · Engine ${fmtNum(engine.working_set_gib)} GiB` : '';
    tiles.push(tile('System memory', `${fmtNum(memory.ram_used_gib)} / ${fmtNum(memory.ram_total_gib)} GiB`,
      `${fmtNum(memory.ram_available_gib)} GiB available · Committed ${fmtNum(memory.commit_used_gib)} of ${fmtNum(memory.commit_limit_gib)} GiB${engineMem}`,
      memory.ram_used_gib / memory.ram_total_gib * 100, 'RAM'));
  } else {
    tiles.push(tile('System memory', '—', unavailable('memory status is not readable'), null, 'RAM'));
  }
  const ctx = sample.context;
  if (ctx && ctx.context_limit) {
    const slots = ctx.slots || [];
    const slot = slots.find(s => s.id === ctx.context_slot) || slots[0] || {};
    let phase = slot.phase === 'prompt'
      ? `Reading prompt · ${(slot.prompt_tokens_processed ?? 0).toLocaleString()} processed`
      : slot.phase === 'generating' ? `Generating · ${(slot.decoded_tokens ?? 0).toLocaleString()} tokens so far` : 'Idle · cached for the next turn';
    if (slots.length > 1) phase = `Fullest of ${slots.length} slots · ${ctx.processing || 0} busy`;
    tiles.push(tile('Context & KV cache', `${(ctx.context_tokens ?? 0).toLocaleString()} / ${ctx.context_limit.toLocaleString()}`,
      phase, (ctx.context_tokens ?? 0) / ctx.context_limit * 100, 'Tokens'));
  } else {
    tiles.push(tile('Context & KV cache', '—', loaded ? 'Waiting for the engine to report its slots' : 'Load a model to see context use', null, 'Tokens'));
  }
  const queue = sample.queue || {};
  tiles.push(tile('Requests', `${queue.processing || 0} running · ${queue.waiting || 0} waiting`,
    loaded ? `Engine ${engine.lifecycle} · ${(queue.slots || 1) > 1 ? `serves ${queue.slots} requests at once` : 'serves one request at a time'}`
      : `Engine ${engine.lifecycle || 'idle'}`, null, 'Queue'));
  byId('monitorTiles').replaceChildren(...tiles);
}

function renderWarnings(warnings) {
  const box = byId('monitorWarnings');
  const signature = JSON.stringify(warnings);
  if (box.dataset.signature === signature) return;
  box.dataset.signature = signature;
  box.replaceChildren(...warnings.map(w => {
    const row = document.createElement('div');
    row.className = 'monitor-warning';
    row.dataset.severity = w.severity;
    const badge = document.createElement('strong');
    badge.textContent = {critical: '⛔ Critical', warning: '⚠ Warning', info: 'ℹ Note'}[w.severity] || w.severity;
    const title = document.createElement('span');
    title.textContent = w.title + '. ';
    const action = document.createElement('span');
    action.className = 'monitor-note';
    action.textContent = w.action;
    row.append(badge, title, action);
    return row;
  }));
}

/* ---------- Line charts: one measure per chart, two series at most ---------- */
function lineChart(key, {title, unit, digits = 1, max, series, empty}) {
  const card = document.createElement('figure');
  card.className = 'stat-card monitor-chart';
  const caption = document.createElement('figcaption');
  caption.className = 'stat-label';
  const name = document.createElement('span');
  name.textContent = title;
  caption.append(name);
  card.append(caption);
  const live = series.filter(s => s.points.some(p => p[1] != null));
  if (!live.length) {
    const note = document.createElement('p');
    note.className = 'monitor-note';
    note.textContent = empty;
    card.append(note);
    return card;
  }
  if (live.length > 1) {
    const legend = document.createElement('span');
    legend.className = 'monitor-legend';
    for (const s of live) {
      const item = document.createElement('span');
      const swatch = document.createElement('i');
      swatch.style.background = `var(${s.color})`;
      if (s.dash) swatch.classList.add(s.discrete ? 'square' : 'dashed');
      else if (s.discrete) swatch.classList.add('round');
      item.append(swatch, document.createTextNode(s.name));
      legend.append(item);
    }
    caption.append(legend);
  }
  const W = 360, H = 132, L = 34, R = 74, T = 8, B = 18;
  const now = Date.now() / 1000, x0 = now - MONITOR_WINDOW_S;
  const values = live.flatMap(s => s.points.map(p => p[1]).filter(v => v != null));
  const top = max ?? Math.max(1, ...values) * 1.15;
  const xs = t => L + (t - x0) / MONITOR_WINDOW_S * (W - L - R);
  const ys = v => T + (1 - Math.min(v, top) / top) * (H - T - B);
  const svg = svgEl('svg', {viewBox: `0 0 ${W} ${H}`, role: 'img', tabindex: '0', class: 'monitor-svg', 'data-chart': key});
  const latest = live.map(s => {
    const vals = s.points.filter(p => p[1] != null).map(p => p[1]);
    return `${s.name} ${fmtNum(vals[vals.length - 1], digits)} ${unit}, range ${fmtNum(Math.min(...vals), digits)} to ${fmtNum(Math.max(...vals), digits)}`;
  });
  svg.setAttribute('aria-label', `${title}, last ${Math.round(MONITOR_WINDOW_S / 60)} minutes. ${latest.join('. ')}. Use left and right arrow keys to read values.`);
  for (const frac of [0, 0.5, 1]) {
    const y = ys(top * frac);
    svg.append(svgEl('line', {x1: L, x2: W - R, y1: y, y2: y, class: 'monitor-grid'}));
    const label = svgEl('text', {x: L - 4, y: y + 3, 'text-anchor': 'end', class: 'monitor-axis'});
    label.textContent = fmtNum(top * frac, top >= 10 ? 0 : 1);
    svg.append(label);
  }
  for (const [t, text] of [[x0, '−10 min'], [now, 'now']]) {
    const label = svgEl('text', {x: xs(t), y: H - 4, 'text-anchor': t === now ? 'end' : 'start', class: 'monitor-axis'});
    label.textContent = text;
    svg.append(label);
  }
  const labelY = [];
  for (const s of live) {
    let d = '', pen = false;
    const gapLimit = monitorState.interval * 3;
    let prevT = null;
    for (const [t, v] of s.points) {
      if (v == null || (prevT != null && t - prevT > gapLimit && !s.discrete)) pen = false;
      if (v != null) {
        d += `${pen ? 'L' : 'M'}${xs(t).toFixed(1)},${ys(v).toFixed(1)}`;
        pen = true;
      }
      prevT = t;
    }
    if (s.discrete) {
      // One mark per completed request; requests are separate events, not a continuous signal.
      for (const [t, v] of s.points) if (v != null) {
        const mark = s.dash
          ? svgEl('rect', {x: xs(t) - 4, y: ys(v) - 4, width: 8, height: 8, rx: 1.5})
          : svgEl('circle', {cx: xs(t), cy: ys(v), r: 4});
        mark.setAttribute('class', 'monitor-dot');
        mark.setAttribute('style', `fill:var(${s.color})`);
        svg.append(mark);
      }
    } else {
      const path = svgEl('path', {d, class: 'monitor-line', style: `stroke:var(${s.color})`});
      if (s.dash) path.setAttribute('stroke-dasharray', '5 3');
      svg.append(path);
    }
    const last = s.points.filter(p => p[1] != null).pop();
    let y = ys(last[1]) + 3;
    for (const other of labelY) if (Math.abs(other - y) < 11) y = other + (y >= other ? 11 : -11);
    labelY.push(y);
    const end = svgEl('text', {x: W - R + 4, y: Math.max(T + 6, Math.min(H - B, y)), class: 'monitor-end'});
    end.textContent = `${fmtNum(last[1], digits)} ${unit}`;
    svg.append(end);
  }
  // Crosshair and tooltip: snap to the nearest recorded time across every series.
  const times = [...new Set(live.flatMap(s => s.points.filter(p => p[1] != null).map(p => p[0])))].sort((a, b) => a - b);
  const cross = svgEl('line', {y1: T, y2: H - B, class: 'monitor-cross', visibility: 'hidden'});
  const hit = svgEl('rect', {x: L, y: T, width: W - L - R, height: H - T - B, fill: 'transparent'});
  svg.append(cross, hit);
  const tip = document.createElement('div');
  tip.className = 'monitor-tip';
  tip.hidden = true;
  const show = index => {
    if (index == null || !times.length) {
      cross.setAttribute('visibility', 'hidden');
      tip.hidden = true;
      delete monitorState.hover[key];
      return;
    }
    index = Math.max(0, Math.min(times.length - 1, index));
    monitorState.hover[key] = times[index];
    const t = times[index];
    cross.setAttribute('x1', xs(t));
    cross.setAttribute('x2', xs(t));
    cross.setAttribute('visibility', 'visible');
    const lines = [new Date(t * 1000).toLocaleTimeString()];
    for (const s of live) {
      const point = s.points.find(p => p[0] === t);
      lines.push(`${s.name}: ${point?.[1] == null ? '—' : fmtNum(point[1], digits) + ' ' + unit}`);
    }
    tip.textContent = lines.join('\n');
    tip.style.left = Math.min(70, Math.max(0, (xs(t) / W) * 100 - 15)) + '%';
    tip.hidden = false;
  };
  const nearest = t => times.reduce((best, v, i) => Math.abs(v - t) < Math.abs(times[best] - t) ? i : best, 0);
  hit.addEventListener('pointermove', e => {
    const box = svg.getBoundingClientRect();
    const t = x0 + ((e.clientX - box.left) / box.width * W - L) / (W - L - R) * MONITOR_WINDOW_S;
    show(nearest(t));
  });
  hit.addEventListener('pointerleave', () => show(null));
  svg.addEventListener('keydown', e => {
    const at = monitorState.hover[key] == null ? times.length : times.indexOf(monitorState.hover[key]);
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      e.preventDefault();
      show(at + (e.key === 'ArrowLeft' ? -1 : 1));
    } else if (e.key === 'Home' || e.key === 'End') {
      e.preventDefault();
      show(e.key === 'Home' ? 0 : times.length - 1);
    } else if (e.key === 'Escape') show(null);
  });
  svg.addEventListener('blur', () => { if (!monitorState.rendering) show(null); });
  const plot = document.createElement('div');
  plot.className = 'monitor-plot';
  plot.append(svg, tip);
  card.append(plot);
  if (monitorState.hover[key] != null) {
    const i = times.indexOf(monitorState.hover[key]);
    if (i >= 0) show(i); else delete monitorState.hover[key];
  }
  // Table view for screen readers, keyboard users and the light-mode contrast relief.
  const details = document.createElement('details');
  details.className = 'monitor-table';
  details.open = !!monitorState.tablesOpen?.[key];
  const summary = document.createElement('summary');
  summary.textContent = 'Data table';
  details.append(summary);
  const fill = () => {
    const table = document.createElement('table');
    const head = table.createTHead().insertRow();
    for (const h of ['Time', ...live.map(s => `${s.name} (${unit})`)]) {
      const th = document.createElement('th');
      th.scope = 'col';
      th.textContent = h;
      head.append(th);
    }
    const body = table.createTBody();
    for (const t of times.slice(-30).reverse()) {
      const row = body.insertRow();
      row.insertCell().textContent = new Date(t * 1000).toLocaleTimeString();
      for (const s of live) row.insertCell().textContent = fmtNum(s.points.find(p => p[0] === t)?.[1], digits);
    }
    details.replaceChildren(summary, table);
  };
  details.addEventListener('toggle', () => {
    monitorState.tablesOpen = {...monitorState.tablesOpen, [key]: details.open};
    if (details.open) fill();
  });
  if (details.open) fill();
  card.append(details);
  return card;
}

function renderCharts() {
  const samples = monitorState.samples;
  const pts = f => samples.map(s => [s.time, f(s) ?? null]);
  const gpu = s => primaryGpu(s);
  const gpuName = primaryGpu(monitorState.latest)?.name || 'GPU';
  const rows = (window.latestActivityRows || []).filter(r => r.outcome === 'ok').slice().reverse()
    .map(r => [Date.parse(r.timestamp) / 1000, r]).filter(([t]) => t >= Date.now() / 1000 - MONITOR_WINDOW_S);
  if (!monitorState.chartsBound) {
    monitorState.chartsBound = true;
    const clear = e => {
      if (e.type === 'pointermove' && e.target.closest('.monitor-plot')) return;
      for (const svg of byId('monitorCharts').querySelectorAll('.monitor-svg')) {
        if (svg === document.activeElement) continue;
        delete monitorState.hover[svg.dataset.chart];
        svg.querySelector('.monitor-cross')?.setAttribute('visibility', 'hidden');
        svg.parentElement.querySelector('.monitor-tip').hidden = true;
      }
    };
    byId('monitorCharts').addEventListener('pointerleave', clear);
    byId('monitorCharts').addEventListener('pointermove', clear);
  }
  const charts = [
    lineChart('load', {title: 'Load', unit: '%', digits: 0, max: 100, empty: 'CPU and GPU load are unavailable on this PC.', series: [
      {name: 'CPU', color: '--series-1', points: pts(s => s.cpu_pct)},
      {name: gpuName.replace(/^NVIDIA GeForce /, ''), color: '--series-2', dash: true, points: pts(s => gpu(s)?.utilization_pct)}]}),
    lineChart('vram', {title: 'GPU memory', unit: 'GiB', max: gpu(monitorState.latest)?.dedicated_total_gib || undefined,
      empty: 'GPU memory readings are unavailable on this PC.', series: [
      {name: 'Dedicated', color: '--series-1', points: pts(s => gpu(s)?.dedicated_used_gib)},
      {name: 'Shared', color: '--series-2', dash: true, points: pts(s => gpu(s)?.shared_used_gib)}]}),
    lineChart('ram', {title: 'System memory', unit: 'GiB', max: monitorState.latest?.memory?.ram_total_gib,
      empty: 'System memory readings are unavailable.', series: [
      {name: 'In use', color: '--series-1', points: pts(s => s.memory?.ram_used_gib)}]}),
    lineChart('temp', {title: 'GPU temperature', unit: '°C', digits: 0, max: 100,
      empty: 'This GPU does not report temperature to Vulcaris.', series: [
      {name: 'Temperature', color: '--series-1', points: pts(s => gpu(s)?.temperature_c)}]}),
    lineChart('power', {title: 'GPU power', unit: 'W', digits: 0, max: gpu(monitorState.latest)?.power_limit_w || undefined,
      empty: 'This GPU does not report power draw to Vulcaris.', series: [
      {name: 'Power', color: '--series-1', points: pts(s => gpu(s)?.power_w)}]}),
    lineChart('context', {title: 'Context in use', unit: '%', digits: 0, max: 100,
      empty: 'Load a model to record context use.', series: [
      {name: 'Context', color: '--series-1', points: pts(s => s.context?.context_limit ? s.context.context_tokens / s.context.context_limit * 100 : null)}]}),
    lineChart('speed', {title: 'Request speed', unit: 'tok/s', digits: 0,
      empty: 'Completed requests with engine timings appear here.', series: [
      {name: 'Prompt', color: '--series-1', discrete: true, points: rows.map(([t, r]) => [t, r.prompt_tok_s])},
      {name: 'Generation', color: '--series-2', dash: true, discrete: true, points: rows.map(([t, r]) => [t, r.generation_estimated ? null : r.generation_tok_s])}]}),
  ];
  const box = byId('monitorCharts');
  const focused = box.contains(document.activeElement) ? document.activeElement.dataset.chart : null;
  monitorState.rendering = true;
  try {
    box.replaceChildren(...charts);
    // Keep keyboard focus on the same chart across refreshes.
    if (focused) box.querySelector(`[data-chart="${focused}"]`)?.focus({preventScroll: true});
  } finally {
    monitorState.rendering = false;
  }
}

function renderMonitor(data) {
  const sample = monitorState.latest;
  const sensors = monitorState.sensors;
  const cost = data.sampler?.sample_ms_median;
  byId('monitorSampling').textContent = sample
    ? `Sampling every ${monitorState.interval} s` + (cost != null ? ` · ${fmtNum(cost, 1)} ms per sample` : '')
    : 'Starting sensors…';
  if (!sample) return;
  renderWarnings(data.warnings || []);
  renderTiles(sample);
  renderCharts();
  const notes = Object.entries(sensors).filter(([, v]) => !v.available || v.detail)
    .map(([k, v]) => `${{windows_counters: 'Windows counters', nvidia: 'NVIDIA sensors'}[k] || k}: ${v.detail || 'unavailable'}`);
  byId('monitorSensors').textContent = (notes.length ? notes.join(' · ') + '. ' : '') +
    'Readings are measured on this PC. Shared GPU memory is system memory the graphics driver has mapped. With Model loading set to Copied into RAM, those experts count as shared memory too. Request speeds come from the engine’s own timings.';
}

/* ---------- Requests in progress (local administration) ---------- */
let requestsBusy = false;
let requestsNotice = {text: '', until: 0};

// The status line is announced. Change it only when its words change, and keep a notice briefly.
function setRequestsState(text, notice = false) {
  if (notice) requestsNotice = {text, until: Date.now() + 8000};
  else if (Date.now() < requestsNotice.until) text = requestsNotice.text;
  const node = byId('requestsState');
  if (node.textContent !== text) node.textContent = text;
}

async function pollRequests() {
  if (requestsBusy || !byId('requestRows')) return;
  requestsBusy = true;
  try {
    const response = await fetch('/api/requests');
    if (!response.ok) {
      setRequestsState(response.status === 401
        ? 'Requests are protected by the Vulcaris API key on this server.' : 'Could not read requests.');
      byId('requestRows').replaceChildren(); requestRows.clear();
      return;
    }
    renderRequests(await response.json());
  } catch {
    setRequestsState('Could not read requests.');
  } finally {
    requestsBusy = false;
  }
}

const requestRows = new Map();

// Rows are kept by request so a Cancel button stays in place while the list refreshes.
function requestRow(item) {
  let row = requestRows.get(item.id);
  if (row) {
    const label = requestLabel(item);
    if (row.firstChild.textContent !== label) row.firstChild.textContent = label;
    return row;
  }
  row = document.createElement('div');
  row.className = 'activity-row request-row';
  const text = document.createElement('span');
  text.textContent = requestLabel(item);
  const cancel = document.createElement('button');
  cancel.className = 'btn';
  cancel.type = 'button';
  cancel.textContent = 'Cancel';
  cancel.setAttribute('aria-label', `Cancel request from ${item.client}`);
  cancel.onclick = async () => {
    cancel.disabled = true;
    try {
      await localRequest(`/api/requests/${item.id}/cancel`, {});
    } catch (error) {
      setRequestsState(error.message, true);
    }
    pollRequests();
  };
  row.append(text, cancel);
  requestRows.set(item.id, row);
  return row;
}

function requestLabel(item) {
  const what = `${item.client} · ${item.path}${item.model ? ' · ' + item.model : ''}${item.streaming ? ' · streaming' : ''}`;
  return item.state === 'running'
    ? `Running ${fmtNum(item.running_s)} s · ${what}${item.waited_s >= 0.5 ? ` · waited ${fmtNum(item.waited_s)} s` : ''}`
    : `Waiting #${item.position} · ${fmtNum(item.waited_s)} s · ${what}`;
}

function renderRequests(data) {
  const running = data.running || [], waiting = data.waiting || [];
  const slots = data.slots;
  const capacity = slots == null ? 'No model is serving requests' : slots > 1
    ? `The engine runs up to ${slots} requests at once` : 'The engine runs one request at a time';
  const counts = running.length || waiting.length
    ? ` · ${running.length} running · ${waiting.length} waiting` : ' · Idle';
  const rejected = data.rejected ? ` · ${data.rejected} turned away while the queue was full` : '';
  setRequestsState(capacity + counts + rejected + (data.note ? `. ${data.note}` : '.'));
  const items = [...running, ...waiting];
  const ids = new Set(items.map(item => item.id));
  for (const [id, row] of requestRows) if (!ids.has(id)) { row.remove(); requestRows.delete(id); }
  const list = byId('requestRows');
  items.forEach((item, index) => {
    const row = requestRow(item);
    if (list.children[index] !== row) list.insertBefore(row, list.children[index] || null);
  });
  byId('clearCacheBtn').disabled = slots == null;
}

async function clearEngineCache() {
  const button = byId('clearCacheBtn');
  button.disabled = true;
  try {
    const result = await localRequest('/api/engine/cache/clear', {});
    setRequestsState(`Cleared the prompt cache of ${result.erased} idle slot${result.erased === 1 ? '' : 's'}` +
      (result.busy ? `. ${result.busy} busy slot${result.busy === 1 ? '' : 's'} kept theirs.` : '.'), true);
  } catch (error) {
    setRequestsState(error.message, true);
  } finally {
    button.disabled = false;
  }
}
