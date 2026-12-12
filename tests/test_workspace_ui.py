"""Lightweight UI contracts for the packaged Studio and Projects workspace."""
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from benchlm_desktop import DesktopApi


class Markup(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.ids = {}
        self.references = []
        self.feed((Path(__file__).parents[1] / "benchlm" / "ui" / page).read_text(encoding="utf8"))

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if "id" in fields:
            self.ids.setdefault(fields["id"], []).append(fields)
        for key in ("aria-controls", "aria-labelledby", "aria-describedby", "for"):
            self.references.extend((fields.get(key) or "").split())


class WorkspaceInterface(TestCase):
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
