// Scheduled reports are local drafts. Neither model output nor document text becomes executable HTML.
const workflows = (() => {
  const modal = document.createElement('dialog');
  modal.id = 'flows';
  modal.setAttribute('aria-labelledby','wfTitle');
  modal.innerHTML = `
    <style>
    #flows{margin:auto;width:min(1020px,96vw);height:min(805px,94dvh);border:1px solid var(--border);border-radius:20px;
      background:var(--bg-card);color:var(--text);padding:0;font:14px/1.5 system-ui;box-shadow:0 20px 80px #07132740}
    #flows[open]{display:flex;flex-direction:column}
    #flows::backdrop{background:#07132770;backdrop-filter:blur(3px)}
    #workflowBadge[hidden]{display:none}
    #flows .wfGuide{padding:10px 6px}
    #flows .wfGuide div{padding-left:12px;border-left:2px solid var(--accent-border)}
    #flows .wfGuide div strong{font-size:13px;color:var(--accent-text)}
    #flows .wfHead,#flows .wfActions,#flows .wfRow{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
    #flows .wfHead{padding:16px 22px;border-bottom:1px solid var(--border)}
    #flows .wfActions{padding:12px 20px;border-top:1px solid var(--border)}
    #flows h2,#flows h3,#flows p{margin:0}
    #flows h2{font-size:20px;letter-spacing:-.5px}
    #flows h3{font-size:16px;letter-spacing:-.2px}
    #flows .wfBody{flex:1;min-height:0;display:grid;grid-template-columns:244px minmax(0,1fr)}
    #flows .wfSide{background:var(--bg-subtle);border-right:1px solid var(--border);overflow:auto;padding:16px 12px}
    #flows .wfSide button{display:block;width:100%;margin:0 0 8px;text-align:left;padding:12px;border-radius:12px;
      cursor:pointer;color:inherit;background:transparent;border:1px solid transparent;font:inherit;overflow-wrap:anywhere}
    #flows .wfSide button:hover,#flows .wfSide button[aria-current=true]{background:var(--bg-card);border-color:var(--accent-border)}
    #flows .wfSide small{display:block;margin-top:4px}
    #flows .wfPane{padding:22px;overflow:auto;overflow-wrap:anywhere}
    #flows .wfStack{display:grid;gap:16px;grid-template-columns:minmax(0,1fr)}
    #flows .wfGrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
    #flows .wfBox{border:1px solid var(--border);border-radius:14px;padding:15px}
    #flows .wfTint{background:var(--accent-soft);border-color:var(--accent-border)}
    #flows .wfTag{border-radius:20px;color:var(--accent-text);background:var(--accent-soft);font-size:12px;font-weight:650;padding:4px 9px}
    #flows .wfMuted,#flows small{color:var(--muted-2);font-size:12.5px;font-weight:400}
    #flows .wfGrow{flex:1;min-width:90px}
    #flows .wfDanger,#flows [role=alert]{color:var(--danger)}
    #flows [role=alert]:not(:empty){padding:10px 20px;border-top:1px solid var(--border)}
    #flows label{font-weight:600;font-size:13px;display:block}
    #flows input:not([type=checkbox]),#flows select,#flows textarea{display:block;font:400 14px/1.5 system-ui;
      border:1px solid var(--border-strong);background:var(--bg-card);color:inherit;border-radius:9px;padding:8px 10px;margin-top:5px;width:100%;min-width:0}
    #flows textarea{resize:vertical;min-height:98px}
    #flows input[type=checkbox]{accent-color:var(--accent);vertical-align:middle;margin-right:6px}
    #flows .btn{font-size:13px;min-height:34px;justify-content:center}
    #flows :focus-visible{outline:2px solid var(--accent);outline-offset:2px}
    #flows summary{cursor:pointer;font-weight:600}
    #flows .wfReport{white-space:pre-wrap;line-height:1.7;overflow-wrap:anywhere}
    #flows .wfRule{border-top:1px solid var(--border);padding:12px 0}
    #flows [hidden]{display:none}
    @media(max-width:740px){
      #flows .wfBody{display:flex;flex-direction:column}
      #flows .wfSide:has(.wfGuide){display:none}
      #flows .wfSide{display:flex;gap:6px;flex:none;padding:6px;border:0;max-height:110px}
      #flows .wfSide button{margin:0;flex:0 0 190px;padding:7px 10px}
      #flows .wfPane{padding:14px;flex:1}
      #flows .wfGrid{grid-template-columns:minmax(0,1fr)}
      #flows .wfHead,#flows .wfActions{padding:10px;gap:7px}
      #flows .wfHead small,#flows .wfActions small{display:none}
      #flows h2{font-size:17px}
    }
    </style>
    <div class="wfHead"><h2 id="wfTitle" class="wfGrow">Workflows</h2>
      <small>Local drafts · No external actions</small>
      <button class="btn primary" id="wfNew">+ New workflow</button><button class="btn" id="wfClose">Close</button></div>
    <div class="wfBody"><div class="wfSide" aria-label="Saved workflows"></div>
      <div class="wfPane"><div id="wfMain" class="wfStack"></div></div></div>
    <div role="alert"></div><div class="wfActions"></div>`;
  document.body.append(modal);
  const $ = selector => modal.querySelector(selector);
  const main = $('#wfMain'), side = $('.wfSide'), footer = $('.wfActions'), alert = $('[role=alert]');
  const call = (action, fields={}) => localRequest('/api/workflows',{action,...fields});
  const templates = [
    ['Friday executive review','Write an executive summary of progress. List every outstanding commitment, including new ones, with its owner, due date and blocker. Compare with the supplied baseline. Flag anything that needs verification.', 'weekly'],
    ['Daily risk briefing','Identify new risks, deadlines and unresolved dependencies. Rank the top three by impact. Quote evidence and list a practical next step for each.', 'weekdays'],
    ['Decision digest','Summarize decisions, their rationale and any open questions. Flag conflicting versions and identify who needs to resolve them.', 'weekly'],
    ['Custom report','', 'manual']
  ];
  const days = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'];
  const date = n => n ? new Date(n*1000).toLocaleString([], {month:'short',day:'numeric',year:'numeric',hour:'numeric',minute:'2-digit'}) : 'On demand';
  const schedule = s => s.schedule==='manual' ? 'On demand' :
    (s.schedule==='weekly' ? days[s.day] : s.schedule==='daily' ? 'Daily' : 'Weekdays') + ' · ' + s.time;
  let data = {flows:[],runs:[]}, selected, screen, spaces = [], timer, busy = false, version = 0;
  const flow = () => data.flows.find(x => x.id===selected);
  const history = () => data.runs.filter(x => x.flow===selected);
  const pending = id => data.runs.find(r => r.flow===id && !r.finished);
  function node(tag, text, cls) {
    const item = document.createElement(tag);
    if (text != null) item.textContent = text;
    if (cls) item.className = cls;
    return item;
  }
  function button(text, fn, cls='') {
    const b = node('button',text,'btn '+cls);
    b.type = 'button';
    b.onclick = () => attempt(fn);
    return b;
  }
  async function attempt(fn) {
    if (busy) return;
    busy = true;
    alert.textContent = '';
    try { await fn(); }
    catch (e) { alert.textContent = e.message; }
    finally { busy = false; }
  }
  function badge(waiting,running) {
    const b = byId('workflowBadge');
    b.hidden = !waiting && !running;
    b.textContent = waiting ? waiting+' review' : running ? 'Running' : '';
  }
  function list() {
    side.replaceChildren();
    const waiting = data.runs.filter(r=>r.status==='Review').length;
    badge(waiting,data.runs.some(r=>r.status==='Running'));
    if (!data.flows.length) {
      const guide = node('div',null,'wfStack');
      guide.append(node('strong','Your first workflow'));
      for (const [title,description] of [['1  ·  Select sources','Choose one Space. Add its linked folder if needed.'],['2  ·  Preview evidence','Dry run shows the passages without starting a model.'],['3  ·  Review drafts','Check the report against its sources before sharing.']]) {
        const step = node('div');
        step.append(node('strong',title),node('small',description));
        guide.append(step);
      }
      guide.classList.add('wfGuide');
      side.append(guide);
    }
    for (const f of data.flows) {
      const b = node('button');
      const active = pending(f.id);
      b.setAttribute('aria-current',String(selected===f.id));
      b.append(node('strong',f.spec.name),node('small',schedule(f.spec)),
        node('small',active?.status==='Review'?'Needs approval':active?.status || (f.paused?'Paused':f.spec.policy==='review'?'Review first':'Automatic')));
      b.onclick = () => { if (!busy) { selected=f.id; overview(); } };
      side.append(b);
    }
  }
  function reset(view) {
    screen = view;
    version++;
    main.replaceChildren();
    footer.replaceChildren();
    alert.textContent = data.warning || '';
    $('.wfPane').scrollTop = 0;
    list();
  }
  function context() {
    return {id:selected, revision:flow()?.revision};
  }
  async function change(action, fields={}) {
    const result = await call(action,{...context(),...fields});
    if (!modal.open) return;
    data = result;
    selected = flow() ? selected : result.selected;
    if (!flow()) selected = data.flows[0]?.id;
    if (flow()) overview(); else editor();
  }
  function summary(details) {
    const box = node('div',null,'wfBox wfTint');
    const c = details.changes;
    box.append(node('strong',details.sources.length+' of '+details.files+' indexed documents sampled'),
      node('p', c ? 'Compared with '+details.comparison+' · '+date(details.baseline)+' · '+c.added+' added · '+c.updated+' updated · '+c.removed+' removed' :
        'No previous report supplied. This run stands on its own.','wfMuted'));
    return box;
  }
  function sourceList(details,excerpts,run) {
    const box = node('div',null,'wfBox');
    box.append(node('h3',excerpts?'Passages for this dry run':'Source references'));
    details.sources.forEach((item,i) => {
      const row = node(excerpts?'details':'div',null,excerpts?'wfRule':'wfRule wfRow');
      row.append(node(excerpts?'summary':'div','['+(i+1)+'] '+item.name+' · p. '+item.page+' · '+item.change,'wfGrow'));
      if (excerpts) row.append(node('p',excerpts[i],'wfReport'));
      else {
        const passage = node('p',null,'wfReport');
        passage.hidden = true;
        passage.style.flexBasis = '100%';
        const open = button('Inspect',async()=>{
          if (passage.hidden) passage.textContent = (await call('inspect',{run,index:i})).text;
          passage.hidden = !passage.hidden;
          open.textContent = passage.hidden ? 'Inspect' : 'Hide';
        });
        row.append(open,passage);
      }
      box.append(row);
    });
    return box;
  }
  async function detail(run) {
    const r = await call('detail',{run:run.id});
    reset('detail');
    main.append(node('h2',r.details.name || flow().spec.name),node('p',r.status+' · '+r.trigger+' · '+date(r.created),'wfMuted'));
    if (r.note) main.append(node('p',r.note));
    if (r.report) main.append(node('small','AI draft · Check owners, dates and missing actions against the passages below.'));
    if (r.details.sources) main.append(summary(r.details));
    if (r.details.truncated) main.append(node('p','The output limit cut this report short. Increase the token budget.','wfDanger'));
    if (r.report) {
      const report = node('div',null,'wfReport wfBox');
      for (const phrase of r.report.split(/(\*\*[^*\n]+\*\*|\[\d+\])/g)) {
        const index = /^\[(\d+)\]$/.exec(phrase);
        if (index && r.details.sources[Number(index[1])-1]) {
          const link = button(phrase,async()=>{
            const ref = main.querySelectorAll('.wfRule')[Number(index[1])-1];
            const passage = ref.querySelector('p');
            passage.textContent = (await call('inspect',{run:r.id,index:Number(index[1])-1})).text;
            passage.hidden = false;
            ref.querySelector('button').textContent = 'Hide';
            ref.scrollIntoView({block:'nearest'});
          });
          link.className = 'source-link';
          report.append(link);
        } else if (phrase.startsWith('**') && phrase.endsWith('**')) report.append(node('strong',phrase.slice(2,-2)));
        else report.append(phrase);
      }
      main.append(report);
      footer.append(button('Copy report',async () => {
        await navigator.clipboard.writeText(r.report);
        alert.textContent='Copied to clipboard.';
      }),button('Save Markdown',() => {
        const refs = r.details.sources.map((s,i)=>'['+(i+1)+'] '+s.name+' · p. '+s.page).join('\n');
        const url = URL.createObjectURL(new Blob(['# '+(r.details.name || flow().spec.name)+'\n\n'+date(r.created)+'\n\n'+r.report+'\n\n## Sources\n\n'+refs],{type:'text/markdown'}));
        const link = node('a');
        link.href = url;
        link.download = 'report-'+r.id.slice(0,8)+'.md';
        link.click();
        setTimeout(()=>URL.revokeObjectURL(url),5000);
      }));
    }
    if (r.details.sources && r.report) main.append(sourceList(r.details,null,r.id));
    if (r.started) main.append(node('p',[r.details.model,Math.ceil((r.finished-r.started))+' seconds',
      r.details.usage?.completion_tokens ? r.details.usage.completion_tokens+' output tokens' : ''].filter(Boolean).join(' · '),'wfMuted'));
    footer.prepend(button('← Back',overview));
  }
  async function preview(spec, back, run) {
    const result = await call('preview',{...context(),spec});
    reset('preview');
    main.append(node('h2',run?'Review run':'Dry run'),node('p','No model was started. This preview does not save a report.','wfMuted'),
      summary(result.details),node('div',spec.instructions,'wfReport'),sourceList(result.details,result.excerpts),
      node('small',(run?'If these passages change, the run will stop. ':'Uses the latest indexed documents. ')+'Up to '+spec.tokens+' output tokens · '+spec.seconds+' seconds.'));
    footer.append(button('← Back',back));
    if (run) footer.append(button('Approve and run',()=>change('approve',{run:run.id,signature:result.signature}),'primary'));
  }
  function overview() {
    const f = flow();
    if (!f) return editor();
    reset('overview');
    const s = f.spec, active = pending(f.id);
    const intro = node('div',null,'wfStack');
    const head = node('div',null,'wfRow');
    head.append(node('h2',s.name,'wfGrow'),node('span',f.paused?'Paused':schedule(s),'wfTag'));
    intro.append(head,node('p',s.instructions,'wfReport'));
    const source = spaces.find(x=>x.id===s.space)?.name || 'Space unavailable';
    const limits = node('div',null,'wfBox wfStack');
    limits.append(node('strong',source+(s.folder?' · '+s.root:' · Attached documents')),
      node('p',(f.paused?'Schedule paused':f.due?'Next · '+date(f.due):'On demand')+' · '+
        (s.policy==='review'?'Approval required':'Automatic')+' · '+(s.compare?(s.schedule==='weekly'?'Compare with last week or latest success':'Compare with last success'):'Independent reports')),
      node('small',(s.model==='@ready'?'Loaded model only':s.model)+' · '+s.passages+' passages · '+s.tokens+' tokens · '+s.seconds+' seconds · Keep '+s.keep+' runs'));
    main.append(intro,limits);
    if (active) {
      const box = node('div',null,'wfBox wfTint wfStack');
      box.append(node('strong',(active.status==='Review'?'Approval required':active.status)+' · '+active.trigger+' · '+date(active.due)));
      const row = node('div',null,'wfRow');
      if (active.note) box.append(node('small',active.note));
      if (active.status==='Review') {
        row.append(button('Review sources',()=>preview(s,overview,active),'primary'),
          button('Reject',()=>change('reject',{run:active.id}),'wfDanger'));
      } else {
        row.append(node('small',active.status==='Queued'?'Waiting for the local engine.':'Generating a local draft.','wfGrow'),
          button('Cancel run',()=>change('cancel',{run:active.id}),'wfDanger'));
      }
      box.append(row);
      main.append(box);
    }
    const controls = node('div',null,'wfRow');
    controls.append(button('Dry run',()=>preview(s,overview)),button('Edit',()=>editor(s)),button(f.paused?'Resume':'Pause',
      ()=>change(f.paused?'resume':'pause')));
    if (active) for (const b of controls.children) b.disabled=true;
    main.append(controls);
    const h = node('div',null,'wfRow');
    h.append(node('h3','Execution history','wfGrow'));
    const runs = history().filter(r=>r.finished);
    if (runs.length && !active) h.append(button('Clear history',()=>{
      if (confirm('Delete all reports and reset the comparison baseline?')) return change('clear');
    }));
    main.append(h);
    const log = node('div');
    if (!runs.length) log.append(node('p','Your first report will appear here. Reports stay on this computer.','wfMuted'));
    for (const r of runs) {
      const row = node('div',null,'wfRule wfRow');
      const label = node('div',null,'wfGrow');
      label.append(node('strong',r.status),node('p',r.trigger+' · '+date(r.created),'wfMuted'));
      if (r.note) label.append(node('small',r.note));
      row.append(label,button(r.status==='Completed'?'Read report':'Details',()=>detail(r)));
      log.append(row);
    }
    main.append(log);
    footer.append(button('Delete',()=>{
      if (confirm('Delete this workflow, its schedule and all local run history?')) return change('delete');
    },'wfDanger'),node('small','Studio must be running. Missed schedules return for review.','wfGrow'));
    if (!f.paused && !active) footer.append(button('Run now',()=>{
      if (confirm('Read the selected documents and generate a local draft now?')) return change('run',{consent:true});
    },'primary'));
  }
  function editor(existing) {
    reset('editor');
    main.innerHTML = `
      <div class="wfRow"><h2 class="wfGrow"></h2><select aria-label="Workflow template" id="wfPreset" style="width:auto;margin:0"></select></div>
      <form id="wfForm" class="wfStack">
        <div class="wfGrid"><label>Workflow name<input required maxlength="80" name="name"></label>
        <label>Private Space<select name="space" required></select></label></div>
        <label id="wfFolder"><input type="checkbox" name="folder">Include the linked folder <small></small></label>
        <label>Report instructions<textarea name="instructions" required maxlength="2000" rows="4" placeholder="What should the report cover?"></textarea></label>
        <label><input type="checkbox" name="compare">Compare reports <small id="wfCompare"></small></label>
        <div class="wfBox wfStack">
          <div class="wfRow"><label class="wfGrow">Repeat<select name="schedule"><option value="weekly">Weekly</option><option value="weekdays">Weekdays</option><option value="daily">Daily</option><option value="manual">On demand</option></select></label>
          <label class="wfGrow">Day<select name="day"></select></label>
          <label class="wfGrow">Local time<input type="time" name="time" required></label></div>
          <div class="wfGrid">
          <label>Approval<select name="policy"><option value="review">Review each run</option><option value="automatic">Run automatically</option></select></label>
          <label>Local model<select name="model"></select></label></div>
          <small>Studio checks schedules while open. Missed runs need review. A selected model can start when idle. Workflows never switch a loaded model.</small>
        </div>
        <details class="wfBox" id="wfLimits"><summary>Resource limits</summary>
          <div class="wfGrid" style="margin-top:10px">
            <label>Passages · 1–24<input type="number" name="passages" required min="1" max="24"></label>
            <label>Output tokens · 128–2,048<input type="number" name="tokens" required min="128" max="2048"></label>
            <label>Time limit · 15–600 seconds<input type="number" name="seconds" required min="15" max="600"></label>
            <label>Keep latest runs · 2–50<input type="number" name="keep" required min="2" max="50"></label>
          </div>
        </details>
        <label><input type="checkbox" name="consent">Allow local reads from this Space and save reports in unencrypted history.</label>
        <label id="wfAuto" hidden><input type="checkbox" name="automatic">Allow scheduled runs without asking each time.</label>
      </form>`;
    main.querySelector('h2').textContent = flow() ? 'Edit workflow' : 'Create workflow';
    const form = $('#wfForm'), fields = form.elements, preset = $('#wfPreset');
    templates.forEach(([name],i)=>preset.add(new Option(name,i)));
    preset.hidden = !!flow();
    days.forEach((day,i)=>fields.day.add(new Option(day,i)));
    spaces.forEach(sp=>fields.space.add(new Option(sp.name,sp.id)));
    fields.model.add(new Option('Use loaded model only','@ready'));
    for (const {model} of allModels) if (model.local_path) fields.model.add(new Option(model.name,model.id));
    const defaults = {name:templates[0][0],instructions:templates[0][1],space:activeSpace?.id || spaces[0]?.id || '',
      compare:true,folder:false,model:allModels.find(x=>x.model.local_path && x.model.id===latestStatus?.active_model?.id)?.model.id || fields.model.options[1]?.value || '@ready',schedule:'weekly',day:4,time:'09:00',
      policy:'review',passages:6,tokens:768,seconds:180,keep:12};
    const initial = existing || defaults;
    for (const key of Object.keys(defaults)) {
      if (fields[key].type==='checkbox') fields[key].checked=initial[key];
      else fields[key].value=initial[key];
    }
    if (!fields.model.value) fields.model.value='@ready';
    if (!spaces.length) {
      form.hidden = true;
      preset.hidden = true;
      main.append(node('div','Create a Private Space and add project documents to start. You can attach individual files or link a folder.','wfBox wfTint'));
      footer.append(button('Create Space',()=>{modal.close(); openCreateSpaceDialog();},'primary'));
      return;
    }
    function scheduleFields() {
      $('#wfCompare').textContent = fields.schedule.value==='weekly' ? 'Prefer last calendar week, otherwise use the latest success.' : 'Use the last successful report.';
      fields.day.parentElement.hidden = fields.schedule.value!=='weekly';
      fields.time.parentElement.hidden = fields.schedule.value==='manual';
      $('#wfAuto').hidden = fields.policy.value!=='automatic';
    }
    fields.schedule.onchange = fields.policy.onchange = scheduleFields;
    scheduleFields();
    async function folder() {
      const id = fields.space.value;
      if (!id) return;
      const s = await localRequest('/api/knowledge',{action:'status',space_id:id});
      if (id !== fields.space.value || !form.isConnected) return;
      $('#wfFolder').hidden = !s.linked;
      $('#wfFolder small').textContent = s.linked ? s.root : '';
      if (!s.linked) fields.folder.checked=false;
    }
    folder().catch(e=>alert.textContent=e.message);
    fields.space.onchange = () => { fields.folder.checked=false; fields.consent.checked=false; attempt(folder); };
    fields.folder.onchange = () => {fields.consent.checked=false;};
    preset.onchange = () => {
      const [name,instructions,schedule] = templates[preset.value];
      fields.name.value = instructions ? name : '';
      fields.instructions.value = instructions;
      fields.schedule.value = schedule;
      scheduleFields();
    };
    const limit = $('#wfLimits');
    limit.open = document.documentElement.dataset.workspace==='advanced';
    function limitLabel() {
      limit.querySelector('summary').textContent = 'Resource limits · '+fields.passages.value+' passages · '+fields.tokens.value+' tokens · '+fields.seconds.value+'s · '+fields.keep.value+' runs';
    }
    limitLabel();
    limit.oninput = limitLabel;
    function spec() {
      if (!form.checkValidity()) {
        limit.open=true;
        form.reportValidity();
        throw Error('Check the highlighted fields.');
      }
      return Object.fromEntries(Object.keys(defaults).map(key=>[key,typeof defaults[key]==='boolean' ? fields[key].checked :
        typeof defaults[key]==='number' ? Number(fields[key].value) : fields[key].value]));
    }
    form.onsubmit = ev => ev.preventDefault();
    if (flow()) footer.append(button('Cancel',overview));
    footer.append(node('small','Dry run previews local passages without using a model.','wfGrow'),
      button('Dry run',()=>{ const s=spec(); return preview(s,()=>editor(s)); }),
      button('Save workflow',()=>{
        const s = spec();
        if (!fields.consent.checked) throw Error('Confirm local access and storage before saving.');
        if (s.policy==='automatic' && !fields.automatic.checked) throw Error('Confirm automatic runs before saving.');
        if (flow() && !confirm('Save changes and start a new comparison baseline? Existing reports remain in history within the retention limit.')) return;
        return change('save',{spec:s,consent:true,automatic:fields.automatic.checked});
      },'primary'));
  }
  async function refresh() {
    if (busy || !modal.open || screen!=='overview') return;
    const ticket = version;
    try {
      const next = await call('state');
      if (!modal.open || busy || ticket!==version || JSON.stringify(next)===JSON.stringify(data)) return;
      data = next;
      if (!flow()) selected = data.flows[0]?.id;
      overview();
    } catch (e) { alert.textContent = e.message; }
  }
  $('#wfNew').onclick = () => { if (!busy) {selected=null;editor();} };
  $('#wfClose').onclick = () => modal.close();
  modal.onclose = () => {
    clearInterval(timer);
    main.replaceChildren(); side.replaceChildren(); footer.replaceChildren();
    selected = null; data={flows:[],runs:[]}; spaces=[]; version++;
  };
  let poll = 0;
  return {
    privacy(snap) {
      const off = snap.ephemeral_mode || !snap.loopback_only;
      if (off) { modal.close(); badge(0,0); return; }
      if (!modal.open && Date.now()-poll>14000) {
        poll=Date.now();
        call('badge').then(s=>badge(s.waiting,s.running)).catch(()=>{});
      }
    },
    open() {
      if (airlockState.ephemeral_mode || !airlockState.loopback_only) {
        showActionBanner('Open Workflows locally outside Private Session.','Privacy settings',()=>toggleBenchMenu('airlockPopover'));
        return;
      }
      if (narrowScreen.matches) fitSidebar();
      modal.showModal();
      reset('loading');
      main.textContent = 'Loading local workflows…';
      attempt(async()=>{
        const [state, list] = await Promise.all([call('state'),localRequest('/api/spaces')]);
        if (!modal.open) return;
        data=state; spaces=list.spaces;
        selected=data.runs.find(r=>r.status==='Review')?.flow || data.flows[0]?.id;
        overview();
        timer=setInterval(refresh,1800);
      });
    }
  };
})();
