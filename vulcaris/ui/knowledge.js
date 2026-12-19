// Folder passages are fetched for one turn. History keeps only versioned references.
const knowledge = (() => {
  const dialog = document.createElement('dialog');
  dialog.id = 'knowledge';
  dialog.setAttribute('aria-labelledby', 'kbTitle');
  dialog.innerHTML = `
  <style>
    #knowledge {width:min(660px,95vw);max-height:90dvh;overflow:auto;background:var(--bg-card);color:var(--text);
      margin:auto;padding:clamp(16px,3vw,26px);border:1px solid var(--border);border-radius:20px;
      font:14px/1.5 system-ui;box-shadow:0 18px 70px #07132738;overflow-wrap:anywhere}
    #knowledge::backdrop {background:#07132770;backdrop-filter:blur(3px)}
    #knowledge h2 {font-size:22px;letter-spacing:-.6px;margin:2px 0 10px}
    #knowledge small,#knowledge p {font-size:13px;color:var(--muted-2);margin:5px 0 10px}
    #knowledge .line {display:flex;gap:8px;align-items:center;flex-wrap:wrap}
    #knowledge .grow {flex:1;min-width:130px}
    #knowledge .box {background:var(--bg-subtle);padding:16px;border-radius:14px;margin:12px 0;border:1px solid var(--border)}
    #knowledge input {min-width:150px;flex:1;padding:10px 12px;font:inherit;border:1px solid var(--border-strong);
      border-radius:9px;color:inherit;background:var(--bg-card)}
    #knowledge .btn {font-size:13px;min-height:34px}
    #knowledge [hidden] {display:none}
    #knowledge :focus-visible {outline:2px solid var(--accent);outline-offset:2px}
    #knowledge [role=alert],#kbRemove {color:var(--danger)}
    #knowledge .tag {color:var(--accent-text);font-size:12px;font-weight:650;background:var(--accent-soft);padding:4px 9px;border-radius:20px}
    #knowledge #kbResults button {display:block;background:transparent;text-align:left;color:inherit;cursor:pointer;
      padding:14px 4px;border:0;border-bottom:1px solid var(--border);width:100%;font:inherit}
    #knowledge #kbResults button:hover {background:var(--bg-subtle)}
    #knowledge progress {width:100%;height:7px;accent-color:var(--accent)}
    #knowledge summary {cursor:pointer}
    .kbRefs {margin:10px 0;color:var(--muted);font-size:12px;overflow-wrap:anywhere}
    .kbRefs summary {cursor:pointer}
    .kbRefs button {display:block;margin:5px 0;white-space:normal;text-align:left;overflow-wrap:anywhere}
  </style>
  <div class="line"><div class="grow"><span id="kbSpace" class="tag"></span><h2 id="kbTitle">Knowledge base</h2></div>
    <button class="btn" id="kbDone">Close</button></div>
  <div id="kbNew" hidden>
    <strong>Keep a folder in sync</strong>
    <p>Search thousands of documents in this Space. Vulcaris checks subfolders every 30 seconds while Studio runs. It never edits the originals.</p>
    <form id="kbLink">
      <div class="line"><input required aria-label="Local folder path" placeholder="Full local folder path" autocomplete="off"><button type="button" class="btn" id="kbBrowse">Browse…</button></div>
      <div class="box"><strong>What stays on this computer</strong>
        <p>Extracted text, relative paths and search indexes are stored unencrypted until you disconnect. Folder matches are included in this Space’s local chat. Replies may quote them.</p>
        <small>Text PDFs, DOCX, XLSX, EML, TXT, CSV, TSV, Markdown and logs up to 20 MiB. Hidden files, links and image-only scans are excluded.</small>
      </div>
      <button class="btn primary">Link folder and sync</button>
    </form>
  </div>
  <div id="kbActive" hidden>
    <div class="box">
      <div class="line"><strong id="kbStats" class="grow"></strong><span class="tag" id="kbState"></span></div>
      <p id="kbRoot"></p>
      <div id="kbTime"></div>
      <details id="kbRecent" hidden><summary>Recent changes</summary><div></div></details>
      <details id="kbIssues" hidden><summary></summary><p></p></details>
      <div class="line" style="margin-top:12px"><button class="btn" id="kbSync">Sync now</button><button class="btn" id="kbPause">Pause</button>
        <button class="btn" id="kbRemove">Disconnect</button></div>
    </div>
    <div class="line"><strong class="grow">Semantic search</strong><button class="btn" id="kbSemantic"></button></div>
    <p id="kbInfo"></p><progress id="kbProgress" aria-label="Embedded passages" hidden></progress>
    <form id="kbSearch" class="line" style="margin-top:14px"><input type="search" maxlength="2000" required placeholder="Search a question, phrase or ID" aria-label="Search linked folder"><button class="btn primary">Search</button></form>
    <p id="kbSummary" role="status"></p><div id="kbResults"></div>
  </div>
  <div role="alert" id="kbError"></div>`;
  document.body.append(dialog);
  let state, sid, timer, serial = 0;
  const call = (id, action, fields = {}) => localRequest('/api/knowledge', {space_id:id, action, ...fields});
  const error = e => { byId('kbError').textContent = e.message; };
  function render(s) {
    state = s;
    byId('kbNew').hidden = s.linked;
    byId('kbActive').hidden = !s.linked;
    const trigger = byId('knowledgeButton');
    if (trigger) trigger.textContent = s.linked ? 'Knowledge · ' + (s.paused ? 'paused' : s.files.toLocaleString() + ' files') : 'Link folder';
    if (!s.linked) return;
    byId('kbStats').textContent = s.files.toLocaleString() + ' files · ' + s.chunks.toLocaleString() + ' passages';
    byId('kbState').textContent = s.status;
    byId('kbRoot').textContent = s.root;
    byId('kbTime').textContent = s.error || (s.checked ? 'Last check ' + new Date(s.checked*1000).toLocaleString() + ' · ' + s.changes + ' changes' : 'Preparing your first index…');
    byId('kbRecent').hidden = !s.recent.length;
    byId('kbRecent').querySelector('div').replaceChildren(...s.recent.map(value => {
      const row = document.createElement('div');
      row.textContent = value;
      return row;
    }));
    byId('kbIssues').hidden = !s.issues;
    byId('kbIssues').querySelector('summary').textContent = s.issues + ' files need attention';
    byId('kbIssues').querySelector('p').textContent = s.warnings.map(w => w.name + ' · ' + w.issue).join(' / ');
    byId('kbPause').textContent = s.paused ? 'Resume' : 'Pause';
    byId('kbSync').disabled = !!s.paused;
    byId('kbSearch').hidden = !!s.paused;
    byId('kbSemantic').textContent = s.semantic ? 'Turn off' : s.installed ? 'Enable' : 'Download · 84 MB';
    byId('kbSemantic').disabled = s.download.startsWith('Downloading');
    byId('kbInfo').textContent = s.download || (s.semantic
      ? s.embedded.toLocaleString() + ' of ' + s.chunks.toLocaleString() + ' passages embedded locally. Keyword search stays available during indexing.'
      : 'Find similar ideas even when wording differs. Nomic Embed Text v1.5 runs locally on CPU using the Vulcaris engine. Keyword search works without it.');
    byId('kbProgress').hidden = !s.semantic || !s.chunks || s.embedded === s.chunks;
    byId('kbProgress').max = s.chunks || 1;
    byId('kbProgress').value = s.embedded;
  }
  async function update(action = 'status', fields = {}) {
    clearTimeout(timer);
    if (!sid || sid !== activeSpace?.id || airlockState.ephemeral_mode || !airlockState.loopback_only) return;
    const ticket = ++serial;
    if (action !== 'status') {
      byId('kbResults').replaceChildren();
      byId('kbSummary').textContent = '';
    }
    try {
      const next = await call(sid, action, fields);
      if (ticket !== serial || sid !== activeSpace?.id) return;
      byId('kbError').textContent = '';
      render(next);
    } catch (e) { if (ticket === serial) error(e); }
    if (ticket === serial && state?.linked && activeSpace?.id === sid) {
      timer = setTimeout(() => update(), dialog.open ? 2500 : 30000);
    }
  }
  byId('kbDone').onclick = () => dialog.close();
  dialog.onclose = () => {
    clearTimeout(timer);
    if (state?.linked && activeSpace?.id === sid && !airlockState.ephemeral_mode) timer = setTimeout(() => update(), 30000);
    byId('kbResults').replaceChildren();
    byId('kbSearch').reset();
    byId('kbLink').reset();
    byId('kbSummary').textContent = '';
  };
  byId('kbBrowse').onclick = async () => {
    try {
      const value = await window.pywebview.api.pick_project_folder();
      if (value) byId('kbLink').querySelector('input').value = value;
    } catch (e) { error(e); }
  };
  byId('kbLink').onsubmit = ev => {
    ev.preventDefault();
    update('link', {path:ev.target.querySelector('input').value.trim()});
  };
  byId('kbPause').onclick = () => update(state.paused ? 'resume' : 'pause');
  byId('kbSync').onclick = () => update('sync');
  byId('kbRemove').onclick = () => {
    if (confirm('Delete this folder’s local search index and stop syncing? Original files and chat history stay in place.')) update('unlink');
  };
  byId('kbSemantic').onclick = () => {
    if (state.semantic) {
      if (confirm('Delete this Space’s embeddings and keep keyword search?')) update('disable');
    } else if (state.installed) update('enable');
    else if (confirm('Download the verified 84 MB Nomic model from Hugging Face? No documents are sent. Choose Enable after download.')) update('install');
  };
  async function inspect(item, claim = '') {
    try {
      if (activeSpace?.id !== item.space || airlockState.ephemeral_mode) throw Error('Open the original Space outside Private Session.');
      const hit = await call(item.space, 'inspect', {ref:item.ref});
      if (activeSpace?.id !== item.space) return;
      inspectSource({name:hit.name, pages:[hit.body]}, 1, claim);
      byId('sourcePage').textContent = 'Linked folder · Page ' + hit.page + ' · Indexed passage';
    } catch (e) {
      if (dialog.open) error(e); else sourceNotice(e.message);
    }
  }
  byId('kbSearch').onsubmit = async ev => {
    ev.preventDefault();
    const box = byId('kbResults'), summary = byId('kbSummary'), id = sid;
    box.replaceChildren();
    summary.textContent = 'Searching locally…';
    const query = ev.target.querySelector('input').value.trim();
    try {
      const result = await call(id, 'search', {query});
      if (!dialog.open || id !== sid || !state.linked || state.paused || query !== byId('kbSearch').querySelector('input').value.trim()) return;
      summary.textContent = result.warning + (result.hits.length ? ' ' + result.hits.length + ' top passages · Select to inspect' : ' No matches yet. Try a different term or check sync.');
      for (const hit of result.hits) {
        const b = document.createElement('button'), title = document.createElement('strong'), p = document.createElement('p');
        title.textContent = hit.name + ' · p. ' + hit.page;
        p.textContent = hit.body.slice(0,240) + (hit.body.length > 240 ? '…' : '');
        const tag = document.createElement('span');
        tag.className = 'tag';
        tag.textContent = hit.match;
        b.append(title, p, tag);
        b.onclick = () => inspect({space:id, ref:hit.ref});
        box.append(b);
      }
    } catch (e) { summary.textContent = e.message; }
  };
  return {
    attach(actions) {
      const b = document.createElement('button');
      b.id = 'knowledgeButton';
      b.className = 'btn';
      b.style.cssText = 'padding:4px 9px;font-size:12px;color:var(--accent-text)';
      b.textContent = 'Link folder';
      b.disabled = airlockState.ephemeral_mode || !airlockState.loopback_only;
      actions.prepend(b);
      sid = activeSpace.id;
      state = null;
      b.onclick = () => {
        byId('kbSpace').textContent = activeSpace.name;
        byId('kbBrowse').hidden = !window.pywebview?.api?.pick_project_folder;
        if (state) render(state);
        else byId('kbActive').hidden = byId('kbNew').hidden = true;
        dialog.showModal();
        update();
      };
      if (!b.disabled) update();
    },
    privateMode(on) {
      if (on) {
        clearTimeout(timer);
        dialog.close();
      }
      const trigger = byId('knowledgeButton');
      if (trigger) trigger.disabled = on;
    },
    async linked(id) {
      const status = await call(id, 'linked');
      return status.linked && !status.paused;
    },
    async context(id, query, budget, required) {
      const result = await call(id, 'search', {query, budget});
      if (required && !result.hits.length) throw Error('No matching folder passages. Check sync or try different wording.');
      return result;
    },
    inspect,
    references(parent, refs) {
      if (!refs?.length) return;
      const list = document.createElement('details'), label = document.createElement('summary');
      list.className = 'kbRefs';
      label.textContent = 'Folder passages supplied · ' + refs.length;
      list.append(label);
      for (const item of refs) {
        const b = document.createElement('button');
        b.className = 'source-link';
        b.textContent = item.name + ' · p. ' + item.page + ' · ' + item.match;
        b.onclick = () => inspect(item);
        list.append(b);
      }
      parent.append(list);
    }
  };
})();
