"""Lightweight UI contracts for the packaged Studio and Projects workspace."""
from html.parser import HTMLParser
import shutil
import subprocess
from unittest import skipUnless
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from vulcaris_desktop import DesktopApi


class Markup(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.ids = {}
        self.references = []
        self.feed((Path(__file__).parents[1] / "vulcaris" / "ui" / page).read_text(encoding="utf8"))

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if "id" in fields:
            self.ids.setdefault(fields["id"], []).append(fields)
        for key in ("aria-controls", "aria-labelledby", "aria-describedby", "for"):
            self.references.extend((fields.get(key) or "").split())


class WorkspaceInterface(TestCase):
    @skipUnless(shutil.which("node"), "Requires a JavaScript runtime")
    def test_preference_migration(self):
        script = (Path(__file__).parents[1] / "vulcaris/ui/preferences.js").read_text(encoding="utf8")
        subprocess.run(["node", "-e", """
            const assert = require('node:assert/strict');
            const data = new Map(Object.entries({benchlm_theme:'dark', vulcaris_theme:'light',
                benchlm_reserve:'2', benchlm_routing:'manual', 'benchlm.updateCheck.1.2':'1', other:'keep'}));
            const localStorage = {length:data.size, key:i=>[...data.keys()][i],
                getItem:k=>data.get(k) ?? null, setItem:(k,v)=>data.set(k,v), removeItem:k=>data.delete(k)};
        """ + script + """
            assert.deepEqual(Object.fromEntries(data), {vulcaris_theme:'light', vulcaris_reserve:'2',
                vulcaris_routing:'manual', 'vulcaris.updateCheck.1.2':'1', other:'keep'});
        """], check=True, timeout=10)

    @skipUnless(shutil.which("node"), "Requires a JavaScript runtime")
    def test_answer_table_cells(self):
        script = (Path(__file__).parents[1] / "vulcaris/ui/index.html").read_text(encoding="utf8")
        parser = script[script.index("function tableCells("):script.index("function renderAnswerBlocks(")]
        subprocess.run(["node", "-e", parser + r"""
            const assert = require('node:assert/strict');
            assert.deepEqual(tableCells('| Owner | Task |'), ['Owner','Task']);
            assert.deepEqual(tableCells(' Maya | `a|b` '), ['Maya','`a|b`']);
            assert.deepEqual(tableCells('| a\\|b | | c |'), ['a|b','','c']);
            assert.deepEqual(tableCells('plain text'), []);
        """], check=True, timeout=10)

    @skipUnless(shutil.which("node"), "Requires a JavaScript runtime")
    def test_vision_grid_matches_windows_reference_sizes(self):
        script = (Path(__file__).parents[1] / "vulcaris/ui/documents.js").read_text(encoding="utf8")
        grid = script[script.index("function visionGridTokens"):script.index("async function imageBudget")]
        subprocess.run(["node", "-e", grid + """
            const assert = require('node:assert/strict');
            for (const [w,h,tokens] of [[28,28,11],[100,100,18],[224,224,66],[560,420,302],
                 [512,512,326],[1024,768,1001],[1280,720,1198],[1920,1080,2076],
                 [3840,2160,2076],[2048,2048,2118],[1680,1050,2090],[700,1050,952]]) {
                assert.equal(visionGridTokens(w,h), tokens);
                assert.equal(visionGridTokens(h,w), tokens);
            }
        """], check=True, timeout=10)

    def test_reopened_answers_keep_their_actions(self):
        page = (Path(__file__).parents[1] / "vulcaris" / "ui" / "index.html").read_text(encoding="utf8")
        # New and reopened replies share one footer, so Pin, staff copy and corrections work on both.
        self.assertEqual(page.count("appendAnswerActions(footer, ") - page.count("function appendAnswerActions("), 2)
        self.assertIn("appendAnswerActions(footer, m.content, lastAsked)", page)

    def test_control_targets_and_accessible_names(self):
        for page, controls in [
            ("index.html", ("modelQuery", "modelTask", "modelOrder", "workspaceMode", "routingMode", "chatSearchInput")),
            ("projects.html", ("level", "project", "lookup", "fileFilter", "agent", "reviewer", "prompt")),
        ]:
            markup = Markup(page)
            self.assertFalse(set(markup.references) - markup.ids.keys())
            self.assertEqual([key for key, entries in markup.ids.items() if len(entries) > 1], [])
            for key in controls:
                self.assertTrue(markup.ids[key][0].get("aria-label"))

    def test_native_folder_picker_selection_and_cancel(self):
        api = DesktopApi()
        api._window = Mock()
        picker = api._window.create_file_dialog
        picker.side_effect = [None, (), ("/work/Project One",), "/work/Project Two"]
        with patch.dict("sys.modules", webview=SimpleNamespace(FileDialog=SimpleNamespace(FOLDER=4))):
            self.assertIsNone(api.pick_project_folder())
            self.assertIsNone(api.pick_project_folder())
            self.assertEqual(api.pick_project_folder(), "/work/Project One")
            self.assertEqual(api.pick_project_folder(), "/work/Project Two")
            picker.assert_called_with(4, allow_multiple=False)
