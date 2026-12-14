const tuning = (() => {
  const el = id => document.getElementById('opt' + id);
  const note = text => el('Note').textContent = text;
  const request = (action, args = {}) => localRequest('/api/optimize', {action,task:el('Task').value,...args});
  let timer, result, choice, recommendation, busy = false, generation = 0, needsEngine = false;
  const fmt = n => n == null ? 'Unavailable' : n.toLocaleString(undefined,{maximumFractionDigits:1});
  const settings = s => fmt(s.context_length) + ' tokens · ' + s.kv_quant + ' · ' + s._threads + ' threads';
  let target = null;
  function forModel(model, task) {
    target = model.id;
    el('Task').value = ['chat','coding'].includes(task) && model.capabilities.includes(task)
      ? task : model.capabilities.includes('coding') ? 'coding' : 'chat';
    switchView('optimize');
  }
  function machine(root, hw) {
    root.replaceChildren();
    const shared = hw.gpus?.some(g => g.shared_memory);
    for (const [name, total, available, label] of [
      [hw.cpu_name, hw.ram_total_gb, hw.ram_available_gb, 'RAM'],
      [hw.gpu_name, hw.gpu_vram_gb, hw.gpu_vram_free_gb, shared ? 'shared graphics memory' : 'VRAM']
    ]) {
      const part = document.createElement('section');
      const title = document.createElement('strong');
      title.textContent = name;
      part.append(title);
      const text = document.createElement('small');
      if (total > 0 && (hw.gpu_backend !== 'cpu' || label === 'RAM')) {
        const track = document.createElement('span');
        track.className = 'optTrack';
        const bar = document.createElement('i');
        bar.style.width = Math.max(0,Math.min(100,100*available/total)) + '%';
        track.append(bar);
        part.append(track);
        text.textContent = fmt(available) + ' of ' + fmt(total) + ' GiB ' + label + ' available';
      } else {
        text.textContent = label === 'RAM' ? 'Memory information unavailable' : 'CPU inference uses system RAM.';
      }
      part.append(text);
      root.append(part);
    }
  }
  function metrics(items) {
    const box = document.createElement('div');
    box.className = 'optMetrics';
    for (const [key,value] of items) {
      const field = document.createElement('span');
      const number = document.createElement('b');
      number.textContent = value;
      field.append(key,number);
      box.append(field);
    }
    return box;
  }
  function selection() {
    describe();
    render();
  }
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
    const selected = allModels.find(row => row.model.id === el('Models').value);
    const hasResult = result?.rows?.some(row => row.settings.model_id === selected?.model.id);
    preview.hidden = busy || hasResult || (!selected && (!!result?.winners || !recommendation || !!recommendation.measurement));
    if (!preview.hidden && selected) {
      const p = selected.plan;
      preview.innerHTML = '<strong>Estimated fit · ' + escapeHtml(p.fit_label) + '</strong>';
      preview.append(metrics([['Weights',fmt(selected.model.size_gb)+' GiB'],['GPU allocation',fmt(p.vram_allocated_gb)+' GiB'],
        ['System RAM',fmt(p.ram_allocated_gb)+' GiB'],['Context',fmt(p.recommended_context)+' tokens']]));
      return;
    }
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
    const expanded = new Set(Array.from(root.querySelectorAll('details[open]'),d => d.dataset.index));
    root.replaceChildren();
    const selected = el('Models').value;
    if (!busy && selected && rows.length && rows.some(row => row.settings.model_id !== selected)) {
      root.textContent = 'The last comparison used a different selection. Choose Automatic selection to review the entire run.';
      return;
    }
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
      const heading = document.createElement('div');
      heading.className = 'optSection';
      heading.innerHTML = '<h3>Saved presets</h3>';
      const tabs = document.createElement('div');
      tabs.setAttribute('role','group');
      tabs.setAttribute('aria-label','Choose a performance goal');
      tabs.className = 'optChoices';
      for (const key of Object.keys(winners)) {
        const b = document.createElement('button');
        b.className = 'btn';
        b.textContent = key;
        b.setAttribute('aria-pressed',String(key === choice));
        b.onclick = () => {choice = key; render(); root.querySelector('[aria-pressed=true]').focus();};
        tabs.append(b);
      }
      heading.append(tabs);
      root.append(heading);
      const r = rows[winners[choice]];
      const card = document.createElement('div');
      card.className = 'optWinner';
      const copy = {Fastest:'Highest measured decode speed',Balanced:'Quick replies with room for context','Best Quality':'Favors context and precision'};
      card.innerHTML = '<div><strong>' + escapeHtml(r.name) + '</strong><p>' + copy[choice] +
        '</p><p>' + escapeHtml(settings(r.settings)) + '</p></div>';
      card.firstElementChild.append(metrics([['Generation',fmt(r.speed)+' tok/s'],['First token',fmt(r.first_ms)+' ms'],
        ['Startup',fmt(r.load_s)+' s'],['Checks',r.checks+' of 2']]));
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
    const title = document.createElement('h3');
    title.textContent = 'Trial results · ' + rows.length;
    root.append(title);
    const help = document.createElement('p');
    help.textContent = 'Open a row for startup, placement and peak system memory.';
    root.append(help);
    rows.forEach((r,index) => {
      const d = document.createElement('details');
      d.className = 'optTrial';
      d.dataset.index = String(index);
      d.open = expanded.has(String(index));
      if (winners[choice] === index) d.dataset.picked = '';
      if (r.checks !== 2) d.dataset.missed = '';
      const s = document.createElement('summary');
      s.innerHTML = '<span><b>' + (winners[choice] === index ? 'Selected · ' : '') + escapeHtml(r.name) + '</b><small>' + escapeHtml(settings(r.settings)) +
        '</small></span>' + (r.failure ? '<span>Failed</span>' :
        '<span><b>' + fmt(r.speed) + ' tok/s</b><i class="optBar" style="width:' + (100*r.speed/max) +
        '%"></i></span><span>' + fmt(r.first_ms) + ' ms to first token<small class="optCheck">' + r.checks + ' of 2 checks passed</small></span>');
      const p = document.createElement('p');
      d.append(s);
      if (!r.failure) {
        const unit = n => n == null ? 'Unavailable' : fmt(n) + ' GiB';
        d.append(metrics([['Startup',fmt(r.load_s)+' s'],['Peak system RAM',unit(r.ram)],
          ['Peak GPU usage',unit(r.vram)],['GPU layers',r.layers],['Reserved',unit(r.settings.reserve_gb)]]));
      }
      p.textContent = r.failure || [r.quant, r.experts ? 'Hybrid experts' : r.tier.replaceAll('_',' '),
        'Decode samples ' + r.samples.map(pair => fmt(pair[1])).join(', ') + ' tok/s'].join(' · ');
      if (r.outcomes) {
        const checks = document.createElement('p');
        checks.textContent = Object.entries(r.outcomes)
          .map(([label, passed]) => label + (passed ? ' passed' : ' missed the expected answer')).join(' · ');
        d.append(checks,p);
      } else {
        d.append(p);
      }
      root.append(d);
    });
  }
  function show(data) {
    result = data;
    busy = !!data.running;
    el('Busy').hidden = !busy;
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
      machine(el('Machine'), hw);
      const models = allModels.map(r => r.model).filter(m => m.local_path && m.capabilities.includes(el('Task').value)
        && (!m.mmproj_filename || m.local_mmproj_path));
      el('Models').replaceChildren(new Option(models.length ? 'Automatic selection' : 'None installed',''),
        ...models.map(m => new Option(m.name,m.id)));
      if (target && models.some(m => m.id === target)) el('Models').value = target;
      target = null;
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
    if (!busy && el('Models').options.length < 2) {
      byId('modelQuery').value = '';
      byId('modelTask').value = el('Task').value;
      return switchView('models');
    }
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
  return {open,run,selection,launch,forModel,machine};
})();
