/* Local source workspace shared by ordinary chats and the festival walkthrough. */
let pendingSources = 0;
const byId = id => document.getElementById(id);
function reserveValue() { return Number(byId('reserveInput').value) || 0; }
byId('reserveInput').value = localStorage.getItem('benchlm_reserve') || '0';
function setReserve(value) {
  localStorage.setItem('benchlm_reserve', value);
  onTuningChanged();
  byId('reserveNote').textContent = 'Apply tuning to launch with this target.';
}
function updateReserveNote(free) {
  const goal = reserveValue();
  byId('reserveNote').textContent = free == null ? 'Live headroom unavailable.' :
    Number(free).toFixed(1) + ' GiB free now' + (goal && free < goal ? ' · Below target. Reduce GPU offload or close another GPU app.' : '.');
}

function sourceNotice(message = '') {
  byId('sourceNotice').textContent = message;
}

async function localRequest(path, body) {
  const response = await fetch(path, body === undefined ? {} : {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)
  });
  const data = await response.json();
  if (!response.ok || data.error) throw new Error(data.error || response.statusText);
  return data;
}

function dataUrl(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(new Error('Could not read ' + file.name));
    reader.readAsDataURL(file);
  });
}

function allSources() {
  return chatHistory.flatMap(message => message.sources || []);
}

async function handleFiles(fileList) {
  const session = chatId;
  const files = Array.from(fileList);
  switchView('chat');
  pendingSources++;
  sourceNotice('Reading local files…');
  const errors = [];
  try {
    for (const file of files) {
      try {
        if (file.size > 12 * 1024 * 1024) throw new Error('Choose a file smaller than 12 MiB.');
        if (/[\r\n\[\]]/.test(file.name)) throw new Error('Rename this file without brackets or line breaks.');
        const url = await dataUrl(file);
        const source = file.type.startsWith('image/')
          ? {name: file.name, kind: 'image', content: url}
          : await localRequest('/api/extract-document', {name: file.name, data: url.split(',')[1]});
        if (file.name.toLowerCase().endsWith('.pdf')) source.pdf = url.split(',')[1];
        if (session !== chatId) return;
        if ([...allSources(), ...attachedContextFiles].some(s => s.name === source.name)) {
          throw new Error('This filename is already in this chat. Rename the new copy to distinguish its citations.');
        }
        attachedContextFiles.push(source);
        if (source.pages?.some(p => !p)) errors.push(file.name + ' includes pages without readable text.');
      } catch (error) { errors.push(file.name + ' — ' + error.message); }
    }
  } finally {
    pendingSources--;
    if (session === chatId) {
      sourceNotice(errors.join(' '));
      renderContextChips();
    }
  }
}

function sourceLabel(source) {
  if (!source.pages) return source.name + ' · image';
  return source.name + ' · ' + source.pages.length + ' pg · ~' + source.estimated_tokens.toLocaleString() + ' tokens';
}

function renderContextChips() {
  const box = byId('attachedChips');
  box.replaceChildren();
  box.classList.toggle('hidden', !attachedContextFiles.length);
  attachedContextFiles.forEach((source, index) => {
    const chip = document.createElement('span');
    chip.className = 'att-chip';
    const inspect = document.createElement('button');
    inspect.textContent = sourceLabel(source);
    inspect.onclick = () => inspectSource(source, 1);
    const remove = document.createElement('button');
    remove.textContent = '×';
    remove.setAttribute('aria-label', 'Remove ' + source.name);
    remove.onclick = () => { attachedContextFiles.splice(index, 1); renderContextChips(); };
    chip.append(inspect, remove);
    box.append(chip);
  });
}

let sourceRevision = 0;
function inspectSource(source, page, claim = '') {
  const dialog = byId('sourceDialog');
  byId('sourceHeading').textContent = source.name;
  byId('sourcePage').textContent = source.pages ? 'Extracted text · Page ' + page + ' of ' + source.pages.length : 'Original image';
  const body = byId('sourceBody');
  body.replaceChildren();
  const revision = ++sourceRevision;
  byId('originalContent').replaceChildren();
  const original = byId('originalPage');
  original.hidden = !source.pdf;
  original.disabled = false;
  original.textContent = 'View original PDF page';
  original.onclick = async () => {
    original.disabled = true;
    try {
      const data = await localRequest('/api/document-page', {data:source.pdf, page});
      if (revision !== sourceRevision) return;
      const image = document.createElement('img');
      image.alt = source.name + ', page ' + page;
      image.src = data.image;
      byId('originalContent').append(image);
      original.hidden = true;
      image.scrollIntoView({block:'nearest'});
    } catch (e) { if (revision === sourceRevision) {original.textContent = e.message; original.disabled = false;} }
  };
  if (source.pages) {
    const text = source.pages[page-1] || 'No readable text on this page.';
    const terms = [...claim.matchAll(/["“]([^"”]{4,140})["”]|\b(\d{1,2}:\d{2})\b/g)].map(m => m[1] || m[2]);
    const exact = terms.find(term => text.includes(term));
    if (exact) {
      const at = text.indexOf(exact);
      const mark = document.createElement('mark'); mark.textContent = exact;
      body.append(document.createTextNode(text.slice(0,at)), mark, document.createTextNode(text.slice(at+exact.length)));
    } else body.textContent = text;
  }
  else {
    const image = document.createElement('img');
    image.alt = source.name;
    image.src = source.content;
    const bounds = source.region;
    if (bounds && claim.includes(bounds.label) && source.name === 'Board.png') {
      const figure = document.createElement('div');
      figure.className = 'board-region';
      const outline = document.createElement('span');
      outline.setAttribute('aria-label', 'Printed start time');
      figure.append(image, outline);
      body.append(figure);
    } else body.append(image);
  }
  for (const [id, offset] of [['prevSource', -1], ['nextSource', 1]]) {
    byId(id).hidden = !source.pages || page + offset < 1 || page + offset > source.pages.length;
    byId(id).onclick = () => inspectSource(source, page + offset);
  }
  body.scrollTop = 0;
  if (!dialog.open) dialog.showModal();
}

function appendCitations(parent, text, sources) {
  for (const token of text.split(/(\[Source:\s*[^\]\n]+\])/gi)) {
    const match = /^\[Source:\s*(.+?)(?:,\s*p\.\s*(\d+))?\]$/i.exec(token);
    const source = match && sources.find(s => s.name === match[1]);
    const page = Number(match?.[2] || 1);
    if (source && (source.pages ? match[2] && page >= 1 && page <= source.pages.length : !match[2])) {
      const button = document.createElement('button');
      button.className = 'source-link';
      button.textContent = token;
      button.onclick = () => {
        const line = parent.textContent.split('\n').find(line => line.includes(token)) || '';
        inspectSource(source, page, line.replace(token, ''));
      };
      parent.append(button);
    } else if (match && sources.length) {
      const unresolved = document.createElement('span');
      unresolved.className = 'unresolved-source';
      unresolved.textContent = token + ' (unverified reference)';
      parent.append(unresolved);
    } else parent.append(document.createTextNode(token));
  }
}

function modelMessage(message) {
  const {role, content, sources} = message;
  if (!sources?.length) return {role, content};
  const parts = [{type: 'text', text: content}];
  for (const source of sources) {
    if (source.pages) {
      source.pages.forEach((text, i) => parts.push({type: 'text', text: '\n[Source: ' + source.name + ', p. ' + (i+1) + ']\n' + text}));
    } else {
      parts.push({type: 'text', text: '\n[Source: ' + source.name + ']'}, {type: 'image_url', image_url: {url: source.content}});
    }
  }
  return {role, content: parts};
}

function exportMarkdown(latest) {
  const messages = latest ? chatHistory.filter(m => m.role === 'assistant').slice(-1) : chatHistory;
  if (!messages.length) return sourceNotice('Send a message first to export an answer.');
  const blocks = messages.map(m => {
    const text = typeof m.content === 'string' ? m.content : m.content.filter(p => p.type === 'text').map(p => p.text).join('\n');
    return '## ' + (m.role === 'user' ? 'You' : 'BenchLM') + '\n\n' + text;
  });
  const sources = allSources();
  if (sources.length) blocks.push('## Sources\n\n' + sources.map(s => '- ' + s.name + (s.pages ? ' (' + s.pages.length + ' pages)' : ' (image)')).join('\n'));
  const blob = new Blob(['# ' + getActiveChatTitle() + '\n\n' + blocks.join('\n\n') + '\n'], {type: 'text/markdown;charset=utf-8'});
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = latest ? 'BenchLM-answer.md' : 'BenchLM-chat.md';
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}

function visionModel() {
  const installed = allModels.map(row => row.model).filter(m => m.local_path && m.capabilities.includes('vision'));
  return installed.find(m => m.id === selectedModelId) || installed[0];
}

async function readyForSources(images) {
  let status = await localRequest('/api/status');
  const model = images ? visionModel() : (
    status.active_model?.id === selectedModelId ? status.active_model
      : allModels.map(row => row.model).find(m => m.id === selectedModelId)
  );
  if (!model?.local_path) throw new Error('Open Models and download ' + (images ? 'a vision model and its projector.' : 'a local model.'));
  if (status.active_model?.id !== model.id || ['idle', 'error'].includes(status.lifecycle) || status.active_plan?.reserve_gb !== reserveValue() || status.backend_mode === 'demo') {
    selectedModelId = model.id;
    renderModelSelectors();
    status = await localRequest('/api/launch', {model_id: model.id, context_length: Number(byId('ctxSelect').value), kv_quant: byId('kvSelect').value, reserve_gb: reserveValue(), gpu_offload: byId('gpuToggle').checked});
  }
  const deadline = Date.now() + 120000;
  while (status.lifecycle === 'loading' && Date.now() < deadline) {
    await new Promise(resolve => setTimeout(resolve, 250));
    status = await localRequest('/api/status');
  }
  if (status.active_model?.id !== model.id || status.lifecycle !== 'ready' || status.backend_mode !== 'llama-server' || (images && !status.mmproj_path)) {
    throw new Error(status.last_error || 'Check the engine and downloaded model files in Models, then try again.');
  }
  selectedModelId = model.id;
  updateStatusUI(status);
  return status;
}

async function tryFestival() {
  if (pendingSources || activeAbort) return;
  try {
    const fixture = await localRequest('/api/festival-case');
    if (attachedContextFiles.length || byId('promptInput').value.trim()) {
      return sourceNotice('Start an empty chat to try the festival without replacing your draft.');
    }
    attachedContextFiles = fixture.sources;
    byId('promptInput').value = fixture.prompt;
    renderContextChips();
    await sendMessage();
  } catch (error) { sourceNotice(error.message); }
}

async function runVisionEvalUI() {
  const button = byId('visionEvalBtn');
  button.disabled = true;
  const note = byId('visionNote');
  note.textContent = 'Loading the vision model and checking both sources of schedule information…';
  try {
    const data = await localRequest('/api/eval-vision', {model_id: visionModel()?.id || 'qwen2.5-vl-7b', variant: byId('caseVariant').value, reserve_gb:reserveValue()});
    note.textContent = data.report.error || 'Completed on this PC.';
    await Promise.all([loadEvalHistory(), loadLibrary()]);
  } catch (error) { note.textContent = error.message; }
  finally { button.disabled = false; }
}

function renderVisionHistory(reports) {
  const list = byId('visionHistory');
  list.replaceChildren();
  for (const r of reports.filter(e => e.task === 'night-signals-v1').slice(0, 6)) {
    const details = document.createElement('details');
    const summary = document.createElement('summary');
    const hits = Object.values(r.checks).filter(Boolean).length;
    summary.textContent = (r.passed ? 'Passed' : 'Failed') + ' · ' + hits + '/7 · ' + r.model_name + ' · ' + r.variant;
    const result = document.createElement('p');
    result.textContent = 'Total ' + (r.total_elapsed_ms / 1000).toFixed(2) + ' s · Load ' + (r.setup_ms ?? '—') + ' ms · First token ' + (r.ttft_ms ?? '—') + ' ms · Sampled peak ' + (r.peak_vram_gb ?? '—') + ' GiB VRAM';
    const checks = document.createElement('p');
    checks.textContent = Object.entries(r.checks).map(([k,v]) => (v ? '✓ ' : '× ') + k.replaceAll('_',' ')).join(' · ');
    details.append(summary, result, checks);
    if (r.error) details.append(document.createTextNode(r.error));
    list.append(details);
  }
  if (!list.children.length) list.textContent = 'No festival runs recorded yet.';
}
let caseLibrary = {cases:[], community:[]};
let replaying = false;

const pythonCaseFilename = /^[A-Za-z_][A-Za-z0-9_]{0,60}\.py$/;
let caseDraftVersion = 0;

function caseFileRows() {
  return Array.from(byId('caseFileRows').children);
}

function setCaseStatus(message, error = false) {
  const status = byId('caseError');
  status.style.color = error ? 'var(--danger)' : 'var(--accent-text)';
  status.textContent = message;
}

function updateCaseFileCount() {
  const rows = caseFileRows();
  const editable = rows.filter(row => row.querySelector('select').value === 'editable').length;
  byId('caseFileCount').textContent = rows.length + ' of 6 files · ' + editable + ' editable (1–4 required)';
  byId('addCaseFileBtn').disabled = rows.length >= 6;
}

function appendCaseFile(name, content, editable, starter) {
  const row = document.createElement('div');
  row.className = 'case-file-row';
  row.dataset.starter = starter ? 'yes' : 'no';
  row.innerHTML = '<div class="case-file-fields"><label>Filename<input maxlength="64" placeholder="solution.py"></label>'
    + '<label>Model access<select><option value="editable">Editable by model</option>'
    + '<option value="readonly">Read-only caller / helper</option></select></label>'
    + '<button type="button" class="btn">Remove</button></div>'
    + '<details><summary>Edit starter code</summary><label>Python source<textarea rows="5" maxlength="32768"></textarea></label></details>';
  const filename = row.querySelector('input');
  filename.value = name;
  row.querySelector('textarea').value = content;
  row.querySelector('select').value = editable ? 'editable' : 'readonly';
  const remove = row.querySelector('button');
  remove.setAttribute('aria-label', 'Remove ' + (name || 'file'));
  filename.addEventListener('input', () => remove.setAttribute('aria-label', 'Remove ' + (filename.value || 'file')));
  row.addEventListener('change', updateCaseFileCount);
  remove.onclick = () => {
    row.remove();
    caseDraftVersion++;
    setCaseStatus('');
    updateCaseFileCount();
    byId('addCaseFileBtn').focus();
  };
  byId('caseFileRows').append(row);
  updateCaseFileCount();
  return filename;
}

function resetCaseFiles(sources = []) {
  caseDraftVersion++;
  byId('caseFileRows').replaceChildren();
  if (sources.length) {
    sources.forEach((source, index) => appendCaseFile(source.name, source.pages.join('\n'), index === 0, true));
  } else {
    appendCaseFile('solution.py', '', true, false);
  }
}

function addBlankCaseFile() {
  if (caseFileRows().length >= 6) return;
  const canEdit = caseFileRows().filter(row => row.querySelector('select').value === 'editable').length < 4;
  caseDraftVersion++;
  appendCaseFile('', '', canEdit, false).focus();
}

async function attachCaseFiles(files) {
  const version = caseDraftVersion;
  const rows = caseFileRows();
  const placeholder = rows.length === 1 && rows[0].dataset.starter === 'no'
    && rows[0].querySelector('input').value === 'solution.py'
    && !rows[0].querySelector('textarea').value
    && rows[0].querySelector('select').value === 'editable';
  const existing = placeholder ? [] : rows;
  try {
    if (existing.length + files.length > 6) throw new Error('Choose up to six Python files in total.');
    const names = new Set(existing.map(row => row.querySelector('input').value.trim().toLowerCase()));
    const loaded = [];
    for (const file of files) {
      if (!pythonCaseFilename.test(file.name)) throw new Error('Use Python module filenames such as solution.py.');
      if (names.has(file.name.toLowerCase())) throw new Error('A file named ' + file.name + ' already exists.');
      if (file.size > 128 * 1024) throw new Error(file.name + ' exceeds the starter code limit.');
      const content = new TextDecoder('utf-8', {fatal: true}).decode(await file.arrayBuffer());
      if (content.length > 32768) throw new Error(file.name + ' exceeds the starter code limit.');
      loaded.push({name: file.name, content});
      names.add(file.name.toLowerCase());
    }
    if (version !== caseDraftVersion || !byId('caseDialog').open) return;
    if (placeholder) rows[0].remove();
    const needsEditable = !existing.some(row => row.querySelector('select').value === 'editable');
    loaded.forEach((file, index) => appendCaseFile(file.name, file.content, needsEditable && index === 0, true));
    caseDraftVersion++;
    setCaseStatus('Files attached. Review which files the model may edit.');
  } catch (e) {
    if (version === caseDraftVersion) setCaseStatus(e.message, true);
  }
}

byId('caseFilePicker').onchange = event => {
  const files = Array.from(event.target.files);
  event.target.value = '';
  if (files.length) attachCaseFiles(files);
};
const caseDropZone = byId('codingCaseFields');
caseDropZone.ondragover = event => {
  if (!event.dataTransfer.types.includes('Files')) return;
  event.preventDefault();
  caseDropZone.classList.add('dragging');
};
caseDropZone.ondragleave = event => {
  if (!caseDropZone.contains(event.relatedTarget)) caseDropZone.classList.remove('dragging');
};
caseDropZone.ondrop = event => {
  event.preventDefault();
  caseDropZone.classList.remove('dragging');
  const files = Array.from(event.dataTransfer.files);
  if (files.length) attachCaseFiles(files);
};
byId('caseForm').addEventListener('input', () => {
  caseDraftVersion++;
  setCaseStatus('');
});

async function dryRunCaseUI() {
  const version = caseDraftVersion;
  const button = byId('dryRunCaseBtn');
  button.disabled = true;
  setCaseStatus('Running checks in the isolated sandbox…');
  try {
    const result = await localRequest('/api/cases/dry-run', buildCasePayloadFromDialog());
    if (version !== caseDraftVersion || !byId('caseDialog').open) return;
    const checks = Object.entries(result.checks);
    const title = result.status === 'completed'
      ? checks.filter(([, passed]) => passed).length + ' of ' + checks.length + ' checks passed.'
      : result.detail;
    setCaseStatus(title, result.status !== 'completed');
    if (checks.length) {
      const list = document.createElement('ul');
      for (const [label, passed] of checks) {
        const item = document.createElement('li');
        item.textContent = (passed ? 'PASS  ' : 'FAIL  ') + label;
        list.append(item);
      }
      byId('caseError').append(list);
    }
  } catch (e) {
    if (version === caseDraftVersion) setCaseStatus(e.message, true);
  } finally {
    button.disabled = false;
  }
}

function syncCaseEditorMode() {
  caseDraftVersion++;
  const isCoding = byId('newCaseKind').value === 'coding';
  byId('codingCaseFields').classList.toggle('hidden', !isCoding);
  byId('verifyCaseSyntaxBtn').classList.toggle('hidden', !isCoding);
  byId('dryRunCaseBtn').classList.toggle('hidden', !isCoding);
  byId('newCaseChecksLabel').textContent = isCoding ? 'Python assertions (hidden during generation)' : 'Answer checks';
  byId('newCaseChecks').placeholder = isCoding
    ? 'parse_duration("1h 30m") == 90\nparse_duration("45m") == 45\nraises ValueError: parse_duration("-5m")'
    : 'Revised start time = 18:40\nScreen assignment = unconfirmed';
  byId('newCaseChecksHelp').textContent = isCoding
    ? 'Enter one Python check per line (expr == expected, assert ..., or raises ValueError: ...). BenchLM withholds checks during inference and runs them inside the isolated sandbox.'
    : 'Enter one field = expected answer per line. BenchLM asks for the fields and keeps the expected answers hidden during the run.';
  byId('caseSources').hidden = isCoding;
  byId('caseError').textContent = '';
}

function buildCasePayloadFromDialog() {
  const kind = byId('newCaseKind').value;
  if (kind === 'coding') {
    const starter_files = [];
    const editable_files = [];
    const names = new Set();
    for (const row of caseFileRows()) {
      const name = row.querySelector('input').value.trim();
      if (!pythonCaseFilename.test(name)) throw new Error('Use Python module filenames such as solution.py.');
      if (names.has(name.toLowerCase())) throw new Error('Duplicate filename: ' + name);
      names.add(name.toLowerCase());
      const content = row.querySelector('textarea').value;
      const editable = row.querySelector('select').value === 'editable';
      if (editable) editable_files.push(name);
      if (!editable || row.dataset.starter === 'yes' || content.trim()) starter_files.push({name, content});
    }
    if (editable_files.length < 1 || editable_files.length > 4) {
      throw new Error('Choose between one and four editable Python files.');
    }
    const assertions = byId('newCaseChecks').value
      .split('\n')
      .map(s => s.trim())
      .filter(s => s && !s.startsWith('#'));
    return {
      kind: 'coding',
      name: byId('newCaseName').value,
      prompt: byId('newCasePrompt').value,
      editable_files,
      starter_files,
      assertions,
    };
  }
  const checks = Object.create(null);
  for (const line of byId('newCaseChecks').value.split('\n').filter(s=>s.trim())) {
    const at = line.indexOf('=');
    const field = line.slice(0,at).trim();
    if (at <= 0 || !line.slice(at+1).trim() || Object.hasOwn(checks,field)) throw new Error('Use a distinct field = expected answer on each line.');
    checks[field] = line.slice(at+1).trim();
  }
  return {name:byId('newCaseName').value, prompt:byId('newCasePrompt').value, checks, sources:allSources()};
}

async function validateCaseDraftUI() {
  const version = caseDraftVersion;
  try {
    await localRequest('/api/cases/validate', buildCasePayloadFromDialog());
    if (version === caseDraftVersion) setCaseStatus('Checks parsed cleanly and are ready for sandboxed grading.');
  } catch (e) {
    if (version === caseDraftVersion) setCaseStatus(e.message, true);
  }
}

function openCaseEditor() {
  const question = chatHistory.filter(m => m.role === 'user').at(-1);
  if (!question) return sourceNotice('Ask a question before saving a case.');
  const prompt = typeof question.content === 'string' ? question.content : question.content.filter(p => p.type === 'text').map(p => p.text).join('\n');
  const pythonSources = [...new Map(allSources().filter(s => s.pages && pythonCaseFilename.test(s.name))
    .map(s => [s.name.toLowerCase(), s])).values()];
  const looksLikeCoding = pythonSources.length > 0 || /```(?:python|py)\b/i.test(chatHistory.map(m => typeof m.content === 'string' ? m.content : '').join('\n'));
  byId('caseHeading').textContent = 'Make a personal benchmark';
  byId('newCaseKind').value = looksLikeCoding && !allSources().some(s => s.kind === 'image' || s.name.toLowerCase().endsWith('.pdf')) ? 'coding' : 'qa';
  byId('newCasePrompt').value = prompt;
  byId('newCaseName').value = prompt.slice(0, 66);
  resetCaseFiles(pythonSources.slice(0, 6));
  byId('newCaseChecks').value = '';
  byId('caseSources').textContent = 'Saved locally with this case: ' + (allSources().map(s=>s.name).join(', ') || 'question only');
  syncCaseEditorMode();
  byId('caseDialog').showModal();
  if (pythonSources.length > 6 && byId('newCaseKind').value === 'coding') {
    setCaseStatus('Loaded six chat files. Remove a file to attach a different one.');
  }
}

function openStandaloneCodingCaseEditor() {
  byId('caseHeading').textContent = 'New personal coding case';
  byId('newCaseKind').value = 'coding';
  byId('newCaseName').value = '';
  byId('newCasePrompt').value = '';
  resetCaseFiles();
  byId('newCaseChecks').value = '';
  byId('caseSources').textContent = '';
  syncCaseEditorMode();
  byId('caseDialog').showModal();
}

byId('caseForm').onsubmit = async event => {
  event.preventDefault();
  const save = byId('saveCaseBtn');
  save.disabled = true;
  try {
    const payload = buildCasePayloadFromDialog();
    const data = await localRequest('/api/cases/save', payload);
    byId('caseDialog').close();
    switchView('finder');
    await loadLibrary(data.id);
    byId('caseNote').textContent = payload.kind === 'coding'
      ? 'Personal coding case saved locally. Choose one or two models to run it inside the isolated sandbox.'
      : 'Saved locally. Choose a model to replay this case.';
    byId('libraryCase').scrollIntoView({block:'center'});
  } catch(e) { setCaseStatus(e.message, true); }
  finally { save.disabled = false; }
};

let libraryRequest = 0;
async function loadLibrary(preferred) {
  const request = ++libraryRequest;
  try {
    const data = await localRequest('/api/cases');
    if (request !== libraryRequest) return;
    caseLibrary = data;
    const picker = byId('libraryCase');
    const selected = preferred || picker.value;
    picker.replaceChildren(...data.cases.map(c => {
      const tag = c.kind === 'coding' ? ' [Coding]' : (c.vision ? ' [Vision]' : ' [Doc]');
      return new Option(c.name + tag, c.id);
    }));
    if (data.cases.some(c=>c.id === selected)) picker.value = selected;
    renderLibraryCase();
  } catch (e) { byId('caseNote').textContent = e.message; }
}

function currentCase() { return caseLibrary.cases.find(c=>c.id===byId('libraryCase').value); }

function renderLibraryCase() {
  const c = currentCase();
  if (!c) return;
  const kindBadge = byId('caseKindBadge');
  if (kindBadge) {
    if (c.kind === 'coding') {
      kindBadge.className = 'badge accent';
      kindBadge.textContent = 'Coding · Isolated sandbox';
    } else if (c.vision) {
      kindBadge.className = 'badge';
      kindBadge.textContent = 'Vision & Docs';
    } else {
      kindBadge.className = 'badge';
      kindBadge.textContent = 'Document Q&A';
    }
  }
  const models = allModels.map(row=>row.model).filter(m=>m.local_path && (!c.vision || m.capabilities.includes('vision')));
  for (const id of ['caseModel','caseCompare']) {
    const picker = byId(id);
    const selected = picker.value;
    picker.replaceChildren(...models.map(m=>new Option(m.name,m.id)));
    if (id === 'caseCompare') picker.prepend(new Option('One model only',''));
    picker.value = models.some(m=>m.id===selected) ? selected : id==='caseCompare' ? '' : models[0]?.id || '';
  }
  byId('runCase').disabled = replaying || !models.length;
  byId('caseNote').textContent = models.length ? '' : 'Download a compatible model in Models to run this case.';
  byId('includeLabel').hidden = c.id.startsWith('night-signals-v1/');
  byId('includeCase').checked = false;
  if (byId('includeCaseText')) {
    byId('includeCaseText').textContent = c.kind === 'coding'
      ? 'Include prompt, starter code, and Python checks'
      : 'Include question, checks and source contents';
  }

  const compBox = byId('caseCompareSummary');
  if (compBox) {
    compBox.replaceChildren();
    if (c.comparison?.headline) {
      compBox.classList.remove('hidden');
      const strong = document.createElement('div');
      strong.className = 'coding-compare-headline';
      strong.textContent = c.comparison.headline;
      compBox.appendChild(strong);
    } else {
      compBox.classList.add('hidden');
    }
  }

  const best = byId('caseBest');
  best.replaceChildren();
  if (c.recommendation) {
    const r = c.recommendation;
    const heading = document.createElement('strong');
    heading.textContent = 'Lowest measured memory on this case · ' + r.model_id;
    const evidence = document.createElement('div');
    evidence.textContent = r.count + (r.count === 1 ? ' passing run' : ' passing runs') + ' · Median peak ' + r.peak.toFixed(2) + ' GiB · Median time ' + (r.ms/1000).toFixed(2) + ' s';
    best.append(heading,evidence);
    const use = document.createElement('button'); use.className='btn'; use.textContent='Use this setup';
    use.onclick = async () => {
      try {
        selectedModelId = r.model_id;
        byId('ctxSelect').value = String(r.settings.context_length);
        byId('kvSelect').value = r.settings.kv_quant;
        byId('reserveInput').value = String(r.settings.reserve_gb);
        setReserve(String(r.settings.reserve_gb));
        byId('gpuToggle').checked = true;
        byId('ggufInput').value = '';
        await selectAndLaunchModel(r.model_id);
      } catch(e) { byId('caseNote').textContent = e.message; }
    };
    best.append(use);
  }
  const runs = byId('caseRuns'); runs.replaceChildren();
  for (const r of c.runs) {
    const details = document.createElement('details');
    const summary = document.createElement('summary');
    const vramTxt = (typeof r.peak_vram_gb === 'number' && isFinite(r.peak_vram_gb)) ? r.peak_vram_gb.toFixed(2) + ' GiB peak' : 'VRAM unmeasured';
    const verdictTxt = r.execution_available === false ? 'Sandbox unavailable' : (r.passed ? 'Passed' : 'Failed');
    summary.textContent = verdictTxt + ' · ' + r.model_id + ' · ' + ((r.total_elapsed_ms || 0)/1000).toFixed(2) + ' s · ' + vramTxt;
    const checks = document.createElement('p');
    checks.textContent = Object.entries(r.checks || {}).map(([key,ok])=>(ok?'✓ ':'× ')+key).join(' · ');
    const answer = document.createElement('pre');
    answer.textContent = [r.error, r.answer, r.test_output ? ('--- Sandbox unittest output ---\n' + r.test_output) : ''].filter(Boolean).join('\n\n');
    details.append(summary,checks,answer);
    if (r.settings?.reserve_gb) details.append(document.createTextNode('Headroom target ' + r.settings.reserve_gb + ' GiB · ' + (r.reserve_met === null ? 'unmeasured' : r.reserve_met ? 'met in samples' : 'below target in samples')));
    runs.append(details);
  }
  const community = byId('communityRuns'); community.replaceChildren();
  for (const r of caseLibrary.community) {
    const p = document.createElement('p');
    const title = caseLibrary.cases.find(x => x.id===r.case_id)?.name || 'Private case ' + r.case_id.slice(0,10);
    p.textContent = title + ' · ' + r.gpu + ' (' + (r.vram_gb ?? '—') + ' GiB) · ' + r.model_id + ' · ' + (r.passed ? 'Passed' : 'Failed') + ' · ' + (r.total_elapsed_ms == null ? 'time unavailable' : (r.total_elapsed_ms/1000).toFixed(2)+' s') + ' · Imported, unverified';
    community.append(p);
  }
  if (!community.children.length) community.textContent = 'Import a bundle to see results from another PC.';
}

async function replayCase() {
  if (replaying) return;
  const id = byId('libraryCase').value;
  const ids = [...new Set([byId('caseModel').value,byId('caseCompare').value].filter(Boolean))];
  replaying = true;
  byId('runCase').disabled = true;
  const settings = {reserve_gb:reserveValue(),context_length:Number(byId('ctxSelect').value),kv_quant:byId('kvSelect').value};
  try {
    for (const [index,model] of ids.entries()) {
      byId('caseNote').textContent = 'Running ' + model + ' (' + (index+1) + ' of ' + ids.length + ')…';
      await localRequest('/api/cases/run',{case_id:id,model_id:model,...settings});
    }
    await Promise.all([loadLibrary(id),loadEvalHistory(),pollStatus()]);
    byId('caseNote').textContent = 'Finished. Open a run to inspect its checks and answer.';
  } catch(e) { byId('caseNote').textContent=e.message; }
  finally { replaying=false; byId('runCase').disabled=!byId('caseModel').value; }
}

async function exportCaseFile() {
  try {
    const bundle = await localRequest('/api/cases/export',{case_id:byId('libraryCase').value,include_sources:byId('includeCase').checked});
    const url = URL.createObjectURL(new Blob([JSON.stringify(bundle,null,2)],{type:'application/json'}));
    const a = document.createElement('a'); a.href=url;a.download='BenchLM-case-'+bundle.case_id.replace('/','-').slice(0,24)+'.json';a.click();
    setTimeout(()=>URL.revokeObjectURL(url),30000);
    byId('caseNote').textContent = bundle.case ? 'Export includes the question, checks and source contents.' : 'Export contains the case ID and redacted measurements.';
  } catch(e) { byId('caseNote').textContent=e.message; }
}

async function importCaseFile(input) {
  try {
    const file = input.files[0];
    if (!file) return;
    if (file.size>48*1024*1024) throw new Error('Choose a bundle smaller than 48 MiB.');
    const record = await localRequest('/api/cases/import',JSON.parse(await file.text()));
    await loadLibrary(record.case_id);
    byId('caseNote').textContent = record.runs + ' community run(s) imported. ' + (record.runnable ? 'Case available to replay.' : 'The fixture was private; these measurements are reference only.');
  } catch(e) { byId('caseNote').textContent=e.message; }
  finally {input.value='';}
}

let activityBusy = false;
let activityRowsSignature = '';

function renderApiActivity(data) {
  const recent = data.recent || [];
  const lastExternal = recent.find(row => row.client !== 'Desktop UI' && row.outcome === 'ok');
  const connection = data.active ? data.active + ' API request(s) in flight'
    : lastExternal ? 'Last external response · ' + lastExternal.client
        + (lastExternal.demo ? ' · Demo' : '') + ' · ' + activityTime(lastExternal.timestamp)
      : 'No external responses recorded';
  byId('apiConnectionSummary').textContent = connection + ' · ' + data.requests + ' recent requests';
  byId('activityMetrics').textContent = [
    data.requests + ' recent · ' + data.active + ' in flight',
    'Median TTFT ' + (data.median_ttft_ms == null ? '—' : data.median_ttft_ms + ' ms'),
    'Median generation ' + (data.median_generation_tok_s == null ? '—' : data.median_generation_tok_s + ' tok/s'),
    data.tool_calls + ' tool calls',
  ].join('  /  ');
  const state = recent.length
    ? 'Retains up to 50 requests in memory. Expand a request for timing and GPU headroom.'
    : 'Send a request from a coding client or BenchLM chat to see activity here.';
  if (byId('activityState').textContent !== state) byId('activityState').textContent = state;
  byId('clearActivityBtn').disabled = !data.requests && !data.active;

  const signature = JSON.stringify(recent);
  if (signature === activityRowsSignature) return;
  activityRowsSignature = signature;
  const list = byId('activityRows');
  const previous = new Map(Array.from(list.children, el => [el.dataset.id, el]));
  const wanted = new Set(recent.map(row => String(row.id)));
  for (const node of Array.from(list.children)) {
    if (!wanted.has(node.dataset.id)) node.remove();
  }
  recent.forEach((row, index) => {
    const id = String(row.id);
    if (list.children[index]?.dataset.id === id) return;
    const details = previous.get(id) || buildActivityRow(row);
    list.insertBefore(details, list.children[index] || null);
  });
}

function activityTime(timestamp) {
  return new Date(timestamp).toLocaleTimeString([], {hour: 'numeric', minute: '2-digit', second: '2-digit'});
}

function buildActivityRow(row) {
  const details = document.createElement('details');
  details.dataset.id = row.id;
  details.className = 'activity-row';
  const heading = document.createElement('summary');
  const protocol = row.protocol === 'openai' ? 'OpenAI' : 'Anthropic';
  const outcome = {ok: 'OK', cancelled: 'Cancelled', error: 'Error'}[row.outcome];
  heading.textContent = [activityTime(row.timestamp), row.client, protocol, outcome,
    row.tool_calls ? row.tool_calls + ' tool calls' : null, row.demo ? 'Demo' : null].filter(Boolean).join(' · ');
  const request = document.createElement('p');
  request.textContent = [row.endpoint, row.model || 'Model unavailable', row.stream ? 'Stream' : 'JSON',
    row.messages + ' messages', (row.input_tokens_estimated ? '≈' : '') + row.input_tokens + ' input tokens',
    row.declared_tools + ' tools declared'].join(' · ');
  const timings = document.createElement('p');
  timings.textContent = [
    'TTFT ' + (row.ttft_ms == null ? '—' : row.ttft_ms + ' ms'),
    row.generation_tok_s == null ? 'Generation —'
      : (row.generation_estimated ? '≈' : '') + row.generation_tok_s + ' tok/s',
    row.elapsed_ms + ' ms total',
    row.vram_free_gib == null ? 'VRAM unavailable' : row.vram_free_gib.toFixed(2) + ' GiB free',
  ].join(' · ');
  details.append(heading, request, timings);
  return details;
}

async function refreshApiActivity() {
  if (activityBusy || !['monitor', 'connect'].includes(currentView)) return;
  activityBusy = true;
  try {
    renderApiActivity(await localRequest('/api/activity'));
  } catch (e) {
    const message = 'API activity unavailable. ' + e.message;
    if (byId('activityState').textContent !== message) byId('activityState').textContent = message;
    byId('apiConnectionSummary').textContent = 'API activity unavailable';
  } finally {
    activityBusy = false;
  }
}

async function clearApiActivity() {
  if (activityBusy) return;
  activityBusy = true;
  byId('clearActivityBtn').disabled = true;
  try {
    renderApiActivity(await localRequest('/api/activity/clear', {}));
  } catch (e) {
    byId('activityState').textContent = 'Could not clear activity. ' + e.message;
    byId('clearActivityBtn').disabled = false;
  } finally {
    activityBusy = false;
  }
}

