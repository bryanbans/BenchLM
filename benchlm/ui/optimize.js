const tuning = (() => {
  const el = id => document.getElementById('opt' + id);
  const note = text => el('Note').textContent = text;
  const request = (action, args = {}) => localRequest('/api/optimize', {action,task:el('Task').value,...args});
  let timer, result, choice, recommendation, busy = false, generation = 0, needsEngine = false;
  const fmt = n => n == null ? 'Unavailable' : n.toLocaleString(undefined,{maximumFractionDigits:1});
  const settings = s => fmt(s.context_length) + ' tokens · ' + s.kv_quant + ' · ' + s._threads + ' threads';
  function describe() {
    const hasModel = el('Models').options.length > 1;
    el('Run').textContent = busy ? 'Stop comparison' : needsEngine ? 'Set up engine' :
      hasModel ? 'Run comparison' : 'Browse models';
    el('Hint').textContent = busy ? 'Keep BenchLM open. Stopping leaves your last saved presets intact.' :
      needsEngine ? 'Download the local engine before measuring performance.' :
      !hasModel ? 'Install a local model for this workload to begin.' :
      (el('Models').value ? 'Tests one model.' : 'Tests up to two models selected by hardware fit.') +
      ' This stops the active model and may take several minutes. No downloads or uploads.';
    const preview = el('Preview');
    preview.hidden = busy || !!result?.winners || !!recommendation?.measurement || !recommendation || !!el('Models').value;
    if (!preview.hidden) {
      const rec = recommendation;
      const label = rec.installed ? 'Installed pick' : 'Suggested download';
      preview.innerHTML = '<p>' + label + ' · Estimated fit</p><strong>' + escapeHtml(rec.model.name) +
        '</strong><p>' + escapeHtml(rec.plan.fit_label) + ' · ' + fmt(rec.plan.recommended_context) +
        ' tokens · ' + fmt(rec.model.size_gb) + ' GiB weights</p>';
      if (!rec.installed) {
        const browse = document.createElement('button');
        browse.className = 'btn';
        browse.textContent = 'View in Models';
        browse.onclick = () => {
          byId('modelQuery').value = rec.model.id;
          byId('modelTask').value = '';
          switchView('models');
        };
        preview.append(browse);
      }
    }
  }
  async function launch(options) {
    const st = await request('apply',options);
    if (st.lifecycle === 'error') throw new Error(st.last_error);
    setRoutingMode('manual');
    selectedModelId = autoTuningModel = st.active_model.id;
    demoModelId = null;
    renderModelSelectors();
    updateStatusUI(st);
    switchView('chat');
  }
  function render() {
    const rows = result.rows || [];
    const root = el('Result');
    root.replaceChildren();
    if (result.previous) {
      const restore = document.createElement('button');
      restore.className = 'btn';
      restore.textContent = 'Show previous presets';
      restore.onclick = async () => {
        try {show(await request('previous'));} catch(e) {note(e.message);}
      };
      root.append(restore);
    }
    const winners = result.winners || {};
    if (winners[choice] !== undefined) {
      const shared = Object.keys(winners).filter(key => winners[key] === winners[choice]);
      const tabs = document.createElement('div');
      tabs.className = 'optChoices';
      for (const key of Object.keys(winners)) {
        const b = document.createElement('button');
        b.className = 'btn';
        b.textContent = key;
        b.setAttribute('aria-pressed',String(key === choice));
        b.onclick = () => {choice = key; render(); root.querySelector('[aria-pressed=true]').focus();};
        tabs.append(b);
      }
      root.append(tabs);
      const r = rows[winners[choice]];
      const card = document.createElement('div');
      card.className = 'optWinner';
      const copy = {Fastest:'Highest measured decode speed',Balanced:'Quick replies with room for context','Best Quality':'Favors context and precision'};
      card.innerHTML = '<div><strong>' + escapeHtml(r.name) + '</strong><p>' + copy[choice] +
        ' · ' + fmt(r.speed) + ' tok/s</p><p>' + escapeHtml(settings(r.settings)) + '</p></div>';
      const start = document.createElement('button');
      start.className = 'btn primary';
      start.textContent = 'Start ' + choice;
      start.onclick = async () => {
        start.disabled = true;
        try {
          const measured = recommendation?.measurement;
          if (measured?.preset === choice && measured.timestamp === result.timestamp) {
            await launch({choice, recommendation:measured, model_id:r.settings.model_id, reserve_gb:reserveValue()});
          } else {
            await launch({choice});
          }
        } catch(e) { note(e.message); }
        finally { start.disabled = false; }
      };
      if (recommendation?.measurement?.preset === choice && recommendation.measurement.timestamp === result.timestamp) {
        const matched = document.createElement('p');
        matched.textContent = 'Matches your current performance profile and available memory.';
        card.firstElementChild.append(matched);
      }
      if (shared.length > 1) {
        const same = document.createElement('p');
        same.textContent = shared.length === 3 ? 'One setup won all three presets.' :
          'Also selected for ' + shared.find(key => key !== choice) + '.';
        card.firstElementChild.append(same);
      }
      card.append(start);
      root.append(card);
    }
    if (!rows.length) return;
    const max = Math.max(1,...rows.map(r => r.speed || 0));
    const title = document.createElement('strong');
    title.textContent = 'Trial results · ' + rows.length;
    root.append(title);
    const help = document.createElement('p');
    help.textContent = 'Open a row for startup, placement and peak system memory.';
    root.append(help);
    rows.forEach(r => {
      const d = document.createElement('details');
      d.className = 'optTrial';
      const s = document.createElement('summary');
      s.innerHTML = '<span><b>' + escapeHtml(r.name) + '</b><small>' + escapeHtml(settings(r.settings)) +
        '</small></span>' + (r.failure ? '<span>Failed</span>' :
        '<span><b>' + fmt(r.speed) + ' tok/s</b><i class="optBar" style="width:' + (100*r.speed/max) +
        '%"></i></span><span>' + fmt(r.first_ms) + ' ms to first token<small>' + r.checks + ' of 2 checks passed</small></span>');
      const p = document.createElement('p');
      p.textContent = r.failure || [r.quant,fmt(r.load_s)+' s startup',r.layers+' GPU layers',
        r.experts ? 'Hybrid experts' : r.tier.replaceAll('_',' '),
        fmt(r.ram)+' GiB system RAM',r.vram == null ? 'VRAM unavailable' : fmt(r.vram)+' GiB VRAM',
        fmt(r.settings.reserve_gb)+' GiB reserved',
        'Decode samples ' + r.samples.map(pair => fmt(pair[1])).join(', ') + ' tok/s'].join(' · ');
      if (r.outcomes) {
        const checks = document.createElement('p');
        checks.textContent = Object.entries(r.outcomes)
          .map(([label, passed]) => label + (passed ? ' passed' : ' missed the expected answer')).join(' · ');
        d.append(s,checks,p);
      } else {
        d.append(s,p);
      }
      root.append(d);
    });
  }
  function show(data) {
    result = data;
    busy = !!data.running;
    el('Task').disabled = el('Models').disabled = busy;
    el('Run').disabled = false;
    el('Progress').hidden = !busy;
    if (busy) {
      if (el('Task').value !== data.task) {
        el('Task').value = data.task;
        el('Models').replaceChildren(new Option('Comparison in progress',''));
        recommendation = null;
      }
      el('Progress').max = data.total || 1;
      if (data.rows.length) el('Progress').value = data.rows.length;
      else el('Progress').removeAttribute('value');
      note(data.index ? 'Trial ' + data.index + ' of ' + data.total + ' · ' + data.phase + ' · ' + settings(data.settings) : data.phase);
      timer = setTimeout(poll,1200);
    } else {
      const matched = recommendation?.measurement;
      choice = matched && matched.timestamp === data.timestamp && data.winners?.[matched.preset] !== undefined
        ? matched.preset : 'Balanced';
      if (data.task === 'chat' && data.winners) refreshSetupRecommendation();
      note(data.message || (data.winners ? Object.keys(data.winners).length ?
        'Saved on this PC · ' + new Date(data.timestamp*1000).toLocaleString() :
        'No trial passed both checks. Open the rows for details or try another model. Previous presets are unchanged.' : ''));
    }
    describe();
    render();
  }
  async function poll() {
    const id = generation;
    try {
      const data = await request('status');
      if (id !== generation) return;
      if (!data.running && busy && el('Models').options[0]?.text === 'Comparison in progress') return open();
      show(data);
    } catch(e) { if (id === generation) {note(e.message); el('Run').disabled = false;} }
  }
  async function open() {
    clearTimeout(timer);
    const id = ++generation;
    busy = false;
    el('Run').disabled = true;
    el('Result').replaceChildren();
    el('Preview').hidden = true;
    note('Checking this PC…');
    try {
      const [hw,rec] = await Promise.all([localRequest('/api/hardware'),
        localRequest('/api/recommend?workload='+el('Task').value+'&reserve_gb='+reserveValue()).catch(() => null)]);
      if (id !== generation) return;
      needsEngine = !hw.llama_server_path;
      recommendation = rec?.can_start ? rec : null;
      el('Machine').textContent = [hw.cpu_name,fmt(hw.ram_total_gb)+' GiB RAM',hw.gpu_name,
        hw.gpu_vram_gb ? fmt(hw.gpu_vram_gb)+' GiB GPU memory' : 'CPU only'].join(' · ');
      const models = allModels.map(r => r.model).filter(m => m.local_path && m.capabilities.includes(el('Task').value)
        && (!m.mmproj_filename || m.local_mmproj_path));
      el('Models').replaceChildren(new Option(models.length ? 'Automatic selection' : 'None installed',''),
        ...models.map(m => new Option(m.name,m.id)));
      await poll();
    } catch(e) {note(e.message);el('Run').disabled = false;}
  }
  async function run() {
    if (!busy && needsEngine) {
      el('Run').disabled = true;
      note('Setting up the local engine…');
      await setupEngine();
      return open();
    }
    if (!busy && el('Models').options.length < 2) return switchView('models');
    clearTimeout(timer);
    generation++;
    el('Task').disabled = el('Models').disabled = el('Run').disabled = true;
    try {
      const mid = el('Models').value;
      const stopping = busy;
      show(await request(stopping ? 'cancel' : 'start',{models:mid ? [mid] : [],reserve_gb:reserveValue()}));
      if (stopping && busy) note('Stopping after the current request…');
    } catch(e) {
      note(e.message);
      el('Run').disabled = false;
      el('Task').disabled = el('Models').disabled = busy;
      if (busy) timer = setTimeout(poll,1200);
    }
  }
  return {open,run,describe,launch};
})();
