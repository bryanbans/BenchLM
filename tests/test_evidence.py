"""Exercise the exact selector shipped in Studio without a model download."""
import shutil
import subprocess
import unittest
from pathlib import Path


@unittest.skipUnless(shutil.which("node"), "Requires Node for browser logic")
class EvidenceTests(unittest.TestCase):
    def check_js(self, script):
        source = Path(__file__).resolve().parents[1] / "vulcaris/ui/evidence.js"
        setup = """
const assert = require('node:assert/strict');
const rows = evidence.passages([
  {name:'A.md', page:3, text:'Mirror costs $50. Sign off on Friday.'},
  {name:'B.md', page:1, text:'Sign off on Thursday.'}
]);
"""
        subprocess.run(["node", "-"], input=source.read_bytes() + (setup + script).encode(),
                       check=True, timeout=10)

    def test_conflicting_quotes(self):
        self.check_js(r"""
assert.equal(evidence.answer('{"ids":[2,3,2]}',rows),
  '“Sign off on Friday.” [Source: A.md, p. 3]\n\n“Sign off on Thursday.” [Source: B.md, p. 1]');
""")

    def test_invalid_selections(self):
        self.check_js("""
for (const raw of ['Mirror costs $80 [Source: A.md, p. 3]', '{}', 'null', '{"ids":[]}',
    '{"ids":[1,4]}', '{"ids":[0]}', '{"ids":["1"]}', '{"ids":[1.5]}']) {
  assert.match(evidence.answer(raw,rows), /^No supporting passage/);
}
""")

    def test_ignore_generated_prose(self):
        self.check_js("""
assert.equal(evidence.answer('{"ids":[1],"claim":"Mirror costs $80"}',rows),
  '“Mirror costs $50.” [Source: A.md, p. 3]');
assert.equal(evidence.request(rows,'Cost?').length,2);
""")

    def test_unsupported_source(self):
        self.check_js("""
assert.deepEqual(evidence.passages([{name:'bad].txt',page:1,text:'unsafe'}]),[]);
assert.deepEqual(evidence.passages([{name:'ok',page:0,text:'unknown'}]),[]);
""")
