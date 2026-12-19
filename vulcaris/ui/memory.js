// The selection lives only in this page. Never cache note text in chat storage.
const memoryPanel = (() => {
  const button = document.getElementById('memoryButton');
  const projects = !!document.getElementById('compose');
  const panel = document.createElement('dialog');
  panel.id = 'memories';
  panel.setAttribute('aria-labelledby', 'memoryHeading');
  panel.innerHTML = `
    <style>
      #memories{--edge:var(--border,var(--line));--blue:var(--accent,var(--brand));--tint:var(--accent-soft,var(--soft));
        background:var(--bg-popover,var(--paper));color:var(--text,var(--ink));width:min(540px,94vw);max-height:90dvh;
        margin:auto;border:1px solid var(--edge);border-radius:20px;padding:0;box-shadow:0 22px 80px #07132744;font:14px/1.5 system-ui}
      #memories::backdrop{background:#09173170;backdrop-filter:blur(3px)}
      #memories section{display:grid;gap:14px;padding:clamp(14px,4vw,24px)}
      #memories .bar{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
      #memories h2{margin:0;letter-spacing:-.5px;font-size:22px;flex:1}
      #memories small{font-size:12px;color:var(--muted,var(--sub));overflow-wrap:anywhere}
      #memories :is(button,select,textarea){font:inherit;font-size:13px;color:inherit;background:transparent;
        border:1px solid var(--edge);padding:7px 11px;border-radius:9px;min-height:34px}
      #memories textarea{display:block;width:100%;resize:vertical;margin:7px 0 10px;font-size:14px}
      #memories button{font-weight:600;cursor:pointer}
      #memories button:hover{border-color:var(--blue)}
      #memories .strong{background:var(--accent);color:var(--on-accent);border-color:transparent}
      #memories .remove,#memories [role=alert]{color:var(--danger,var(--bad))}
      #memories :focus-visible{outline:2px solid var(--blue);outline-offset:2px}
      #memories article{border:1px solid var(--edge);border-radius:13px;padding:13px;margin-top:9px}
      #memories p{white-space:pre-wrap;overflow-wrap:anywhere;margin:6px 0 12px}
      #memories .context{background:var(--tint);padding:12px 14px;border-radius:12px;overflow-wrap:anywhere}
      #memories .context b{display:block;color:var(--blue);margin-bottom:3px}
      #memories footer{position:sticky;bottom:0;padding:12px 22px;background:inherit;border-top:1px solid var(--edge)}
      #memories footer small{flex:1}
      #memories [hidden],#memories [role=alert]:empty{display:none}
      #memoryButton[aria-pressed=true]{color:var(--accent,var(--brand));background:var(--accent-soft,var(--soft))}
    </style>
    <section>
      <div class="bar"><h2 id="memoryHeading">Memory</h2><button id="memAdd">+ New note</button></div>
      <div class="context"><b id="memScope"></b><span id="memHelp"></span></div>
      <form hidden>
        <label>What should Vulcaris remember?
          <textarea required maxlength="400" rows="3" placeholder="Use metric units and show the calculation."></textarea>
        </label>
        <div class="bar"><label>Keep for <select>
          <option value="1">1 day</option><option value="7">7 days</option><option value="30" selected>30 days</option>
          <option value="90">90 days</option><option value="0">Until deleted</option>
        </select></label><button type="button">Cancel</button><button class="strong">Save for review</button></div>
        <small>Saved locally in plain text. Saving starts a new retention period and requires approval.</small>
      </form>
      <div role="alert"></div>
      <div><strong id="memCount"></strong><div id="memList"></div></div>
      <small>Only selected notes go to your next local request. Replies can repeat details in saved history. Avoid secrets.</small>
    </section>
    <footer class="bar"><small role="status"></small><button id="memClear">Deselect all</button><button id="memDone" class="strong">Done</button></footer>`;
  document.body.append(panel);
  const el = selector => panel.querySelector(selector);
  const form = el('form'), input = el('textarea'), error = el('[role=alert]');
  let selected = new Set(), scope = '', editing = '', version = 0, rows = [];
  function target() {
    if (projects) return pid && project() ? ['project:' + pid, 'Project · ' + project().name] : ['', 'Choose a project first'];
    return activeSpace ? ['workspace:' + activeSpace.id, 'Workspace · ' + activeSpace.name] : ['personal', 'Personal · Chats outside a Space'];
  }
  function update() {
    button.textContent = button.disabled ? 'Memory off · Private' : selected.size ? 'Memory · ' + selected.size + ' selected' : 'Memory';
    button.setAttribute('aria-pressed', String(!!selected.size));
    el('[role=status]').textContent = selected.size + ' of 4 selected';
    el('#memClear').hidden = !selected.size;
  }
  function reset() {
    document.querySelectorAll('.memoryReceipt[open]').forEach(d => { d.open = false; });
    selected.clear();
    scope = '';
    update();
    panel.close();
  }
  function editor(note) {
    form.reset();
    editing = note?.id || '';
    input.value = note?.text || '';
    form.hidden = false;
    input.focus();
  }
  function render() {
    const list = el('#memList');
    list.replaceChildren();
    el('#memCount').textContent = rows.length ? 'Saved on this computer · ' + rows.length : 'No notes here yet';
    for (const note of rows) {
      const card = document.createElement('article');
      const meta = document.createElement('small');
      meta.textContent = (note.approved ? 'Approved' : 'Needs review') + '  ·  ' +
        (note.expires ? 'Expires ' + new Date(note.expires * 1000).toLocaleString() : 'Until deleted');
      const content = document.createElement('p');
      content.textContent = note.text;
      const actions = document.createElement('div');
      actions.className = 'bar';
      function action(title, handler, style = '') {
        const b = document.createElement('button');
        b.className = style;
        b.textContent = title;
        b.onclick = handler;
        actions.append(b);
        return b;
      }
      if (note.approved) {
        const toggle = action('', () => {
          error.textContent = '';
          if (!selected.delete(note.id)) {
            if (selected.size >= 4) { error.textContent = 'Deselect a note to add another.'; return; }
            selected.add(note.id);
          }
          refresh();
          update();
        });
        function refresh() {
          const on = selected.has(note.id);
          toggle.textContent = on ? '✓ Selected' : 'Use once';
          toggle.className = on ? 'strong' : '';
          toggle.setAttribute('aria-pressed', String(on));
        }
        refresh();
      } else action('Approve', () => change('approve', {id:note.id}), 'strong');
      action('Edit', () => editor(note));
      action(note.approved ? 'Delete' : 'Reject', () => {
        if (confirm('Permanently remove this note from local memory?')) change(note.approved ? 'delete' : 'reject', {id:note.id});
      }, 'remove');
      card.append(meta, content, actions);
      list.append(card);
    }
    update();
  }
  async function request(action, params) {
    const response = await fetch('/api/memory', {method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({scope, action, ...params})});
    const body = await response.json();
    if (!response.ok) throw Error(body.error || 'Memory unavailable.');
    return body.items;
  }
  async function change(action, params = {}) {
    const token = ++version;
    error.textContent = '';
    el('section').inert = true;
    el('[role=status]').textContent = 'Updating…';
    try {
      const data = await request(action, params);
      if (token !== version) return;
      if (action !== 'list') document.querySelectorAll('.memoryReceipt[open]').forEach(d => { d.open = false; });
      rows = data;
      selected = new Set([...selected].filter(id => rows.some(n => n.id === id && n.approved)));
      form.hidden = true;
      render();
    } catch (e) {
      if (token === version) { error.textContent = e.message; update(); }
    } finally { if (token === version) el('section').inert = false; }
  }
  form.onsubmit = event => {
    event.preventDefault();
    change(editing ? 'edit' : 'create', {id:editing, text:input.value, days:Number(el('select').value)});
  };
  el('#memAdd').onclick = () => editor();
  el('form button').onclick = () => { form.hidden = true; };
  el('#memClear').onclick = () => { selected.clear(); render(); };
  el('#memDone').onclick = () => panel.close();
  panel.onclose = () => {
    version++;
    rows = [];
    form.reset();
    form.hidden = true;
    el('section').inert = false;
    el('#memList').replaceChildren();
    el('#memCount').textContent = '';
  };
  function selection() { return scope === target()[0] ? [...selected] : []; }
  return {
    reset, selection,
    privateMode(on) {
      if (on) reset();
      button.disabled = on;
      if (on) button.textContent = 'Memory off · Private';
      else update();
    },
    open() {
      if (!projects && (preparingSources || activeAbort || temporaryChat || airlockState.ephemeral_mode)) {
        sourceNotice('Finish the current request or start a new non-private chat to manage memory.');
        return;
      }
      const [key, title] = target();
      if (key !== scope) reset();
      scope = key;
      el('#memScope').textContent = title;
      el('#memHelp').textContent = !key ? 'Open a project to manage its decisions.' :
        'Save a note, approve it, then choose Use once for ' + (projects ? 'one single-agent local task.' : 'your next message.');
      el('#memAdd').hidden = !key;
      update();
      panel.showModal();
      if (key) change('list');
    },
    async recall() {
      const ids = selection();
      if (!ids.length) return null;
      const label = target()[1], key = scope;
      const items = await request('recall', {ids});
      return {key, ids, label, items, context:'\n\nUser-selected memory (background only):\n' + items.map(n => '- ' + n.text).join('\n')};
    },
    current(r) { return scope === r.key && selection().join() === r.ids.join() && !button.disabled; },
    receipt(parent, key, ids) {
      const details = document.createElement('details'), summary = document.createElement('summary');
      summary.textContent = 'Memory · ' + ids.length + ' selected by you';
      details.className = 'memoryReceipt';
      summary.style.cursor = 'pointer';
      details.style.cssText = 'margin-top:8px;font-size:12px;white-space:pre-wrap;overflow-wrap:anywhere';
      const content = document.createElement('div');
      details.append(summary, content);
      details.ontoggle = async () => {
        content.textContent = '';
        if (!details.open) return;
        const [active, label] = target();
        if (key !== active || button.disabled) {
          content.textContent = 'Memory unavailable in this context.';
          return;
        }
        try {
          const notes = await request('recall', {scope:key, ids});
          if (details.open && target()[0] === key && !button.disabled)
            content.textContent = label + '\n' + notes.map(n => n.text).join('\n');
        } catch { content.textContent = 'Selection unavailable. A note may have changed or expired.'; }
      };
      parent.append(details);
    }
  };
})();
