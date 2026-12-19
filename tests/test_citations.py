"""Run the shipped Studio citation mapper and link renderer without model downloads."""
import shutil
import subprocess
import unittest
from pathlib import Path


@unittest.skipUnless(shutil.which("node"), "Requires Node for browser logic")
class CitationTests(unittest.TestCase):
    def test_only_exact_retrieved_pages_become_links(self):
        js = (Path(__file__).resolve().parents[1] / "vulcaris/ui/documents.js").read_text(encoding="utf8")
        code = js[js.index("function pageCitations("):js.index("function stoppedText(")]
        checks = r"""
const assert = require('node:assert/strict');
const a = {name:'Field guide.pdf',pages:['one','two']};
const b = {name:'Ferry.v2.pdf',pages:['one','two']};
const f = {name:'Folder/notes.md',page:7,ref:'local'};
const sources = [a,b,f];
const pages = [{name:a.name,page:1},{name:b.name,page:2},f];
const plan = pageCitations(pages,sources);
assert.equal(plan.header(pages[1]),'[D2P2] Ferry.v2.pdf');
assert.equal(plan.expand('[D1P1] [D2P2]'), '[Source: Field guide.pdf, p. 1] [Source: Ferry.v2.pdf, p. 2]');
assert.equal(plan.expand('[D3P7]'),'[Source: Folder/notes.md, p. 7]');
for (const text of ['[D1P2]', '[D2P1]', '[D1P0]', '[D1P01]', '[D1P1', '[d1p1]',
                    '[Source: Field guide. pdf, p. 1]', '`[D1P1]`', '```js\n[D1P1]\n```'])
  assert.equal(plan.expand(text), text);
for (const set of [[], [a,a], [{name:a.name,pages:[]}], [{name:a.name,kind:'image'}]])
  assert.equal(pageCitations([pages[0]], set).instruction,'');
assert.equal(pageCitations([],sources).expand('[D1P1]'),'[D1P1]');
assert.equal(pageCitations([{name:f.name,page:6}],sources).instruction,'');
const document = {createElement:tag=>({tag}),createTextNode:text=>({text})};
function render(text, files=sources) {
  const children=[];
  appendCitations({append:n=>children.push(n)},text,files);
  return children.filter(n=>n.tag).map(n=>n.className);
}
const saved = JSON.parse(JSON.stringify({answer:plan.expand('[D2P2]'),sources}));
assert.deepEqual(render(saved.answer,saved.sources),['source-link']);
assert.deepEqual(render(plan.expand('[D3P7]')),['source-link']);
for (const text of ['[D9P1]', '[D1P2]', '[Source: Field guide. pdf, p. 1]',
                    '[Source: Field guide.pdf]', '[Source: Field guide.pdf, p. 3]',
                    '[Source: Folder/notes.md, p. 6]', '[Source: fake.pdf, p. 1]'])
  assert.deepEqual(render(text),['unresolved-source']);
assert.deepEqual(render(saved.answer,[b,b]),['unresolved-source']);
assert.deepEqual(render('[Source: photo.jpg]',[{name:'photo.jpg',kind:'image'}]),['source-link']);
"""
        subprocess.run(["node", "-"], input=(code + checks).encode(), check=True, timeout=10)
