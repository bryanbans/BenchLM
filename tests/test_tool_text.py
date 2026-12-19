import json
import unittest
from unittest import mock

from vulcaris import tool_text
from vulcaris.engine import BenchEngine

TOOLS = [{"type": "function", "function": {"name": "get_weather", "parameters": {"type": "object"}}},
         {"type": "function", "function": {"name": "list_dir", "parameters": {"type": "object"}}}]


def names_args(calls):
    return [(c["function"]["name"], json.loads(c["function"]["arguments"])) for c in calls]


class ExtractTests(unittest.TestCase):
    def test_forms_written_by_models(self):
        cases = {
            '<function name="get_weather" arguments=\'{"city": "Oslo", "unit": "fahrenheit"}\' />':
                [("get_weather", {"city": "Oslo", "unit": "fahrenheit"})],
            '<function=list_dir>{"path": "."}</function>': [("list_dir", {"path": "."})],
            '```json\n{\n  "name": "list_dir",\n  "arguments": {"path": "."}\n}\n```\n\nThis lists the root.':
                [("list_dir", {"path": "."})],
            '<tool_call>{"name": "get_weather", "arguments": "{\\"city\\": \\"Paris\\"}"}</tool_call>':
                [("get_weather", {"city": "Paris"})],
            '<response>\n  {{"name": "get_weather", "arguments": {"city": "Oslo", "unit": "celsius"}}}\n</response>':
                [("get_weather", {"city": "Oslo", "unit": "celsius"})],
            '<response>\n <function name="get_weather" arguments=\'{"city": "Paris"}\' />\n'
            ' <function name="get_weather" arguments=\'{"city": "Tokyo"}\' />\n</response>':
                [("get_weather", {"city": "Paris"}), ("get_weather", {"city": "Tokyo"})],
        }
        for text, expected in cases.items():
            self.assertEqual(names_args(tool_text.extract_calls(text, TOOLS)), expected, text)

    def test_only_the_first_run_of_calls_counts(self):
        text = ('```json\n{"name": "list_dir", "arguments": {"path": "."}}\n```\n\nThis lists the root. Next I would '
                'call {"name": "get_weather", "arguments": {"city": "Nowhere"}} and more.')
        self.assertEqual(names_args(tool_text.extract_calls(text, TOOLS)), [("list_dir", {"path": "."})])
        pair = '[{"name": "list_dir", "arguments": {}}, {"name": "get_weather", "arguments": {"city": "Oslo"}}]'
        self.assertEqual(len(tool_text.extract_calls(pair, TOOLS)), 2)
        led = 'I will check. <tool_call>{"name": "list_dir", "arguments": {"path": "."}}</tool_call>'
        self.assertEqual(len(tool_text.extract_calls(led, TOOLS)), 1)

    def test_rejects_undeclared_incomplete_and_echoed_definitions(self):
        for text in ('{"name": "delete_everything", "arguments": {}}',
                     '<function name="get_weather" arguments=\'{"city": "Oslo"\' />',
                     '{"name": "get_weather", "arguments": {"city": ',
                     '{"name": "get_weather", "parameters": {"type": "object", "properties": {"city": {}}}}',
                     'The weather in Oslo is cold.'):
            self.assertEqual(tool_text.extract_calls(text, TOOLS), [], text)
        self.assertEqual(tool_text.extract_calls('{"name": "get_weather", "arguments": {}}', None), [])

    def test_stream_prefix_decisions(self):
        for text, expected in (("", "wait"), ("  ", "wait"), ("{", "call"), ("<fun", "wait"), ("<function", "call"),
                               ("<b>Hi", "text"), ("``", "wait"), ("```", "wait"), ("```json", "wait"),
                               ("```json\n{", "call"), ("```python", "text"), ("```\nimport os", "text"),
                               ("Sure, here", "text")):
            self.assertEqual(tool_text.starts_like_call(text), expected, text)

    def test_cut_off_reply_converts_only_when_a_tool_was_required(self):
        text = '```json\n{"name": "list_dir", "arguments": {"path": "."}}\n```\nThis command will list'
        self.assertEqual(tool_text.recover(text, TOOLS, finish_reason="length"), [])
        for choice in ("required", {"type": "function", "function": {"name": "list_dir"}},
                       {"type": "any"}, {"type": "tool", "name": "list_dir"}):
            self.assertEqual(len(tool_text.recover(text, TOOLS, finish_reason="length", tool_choice=choice)), 1)
        self.assertEqual(tool_text.recover("Okay. " + text, TOOLS, finish_reason="stop", streamed=True), [])


def sse(*events):
    lines = []
    for event in events:
        lines += [b"data: " + json.dumps(event).encode() + b"\n", b"\n"]
    return lines + [b"data: [DONE]\n", b"\n"]


def chunk(content=None, finish=None, **extra):
    delta = {} if content is None else {"content": content}
    return {"id": "x1", "object": "chat.completion.chunk", "created": 1, "model": "m",
            "choices": [{"index": 0, "delta": delta, "finish_reason": finish}], **extra}


def events_of(lines):
    out = []
    for line in lines:
        if line.startswith(b"data:") and line[5:].strip() != b"[DONE]":
            out.append(json.loads(line[5:]))
    return out


class StreamRepairTests(unittest.TestCase):
    def repair(self, lines, tool_choice=None):
        return list(BenchEngine._repair_text_tool_stream(iter(lines), TOOLS, tool_choice))

    def test_ordinary_reply_passes_through_unchanged(self):
        lines = sse(chunk("Here is "), chunk("a plain answer."), chunk(finish="stop"))
        self.assertEqual(self.repair(lines), lines)
        code = sse(chunk("```python\n"), chunk("print(1)\n```"), chunk(finish="stop"))
        self.assertEqual(self.repair(code), code)

    def test_text_call_becomes_tool_calls_with_timings(self):
        lines = sse(chunk('<function name="get_weather" '), chunk('arguments=\'{"city": "Oslo"}\' />'),
                    chunk(finish="stop", timings={"predicted_n": 20}))
        events = events_of(self.repair(lines))
        calls = events[0]["choices"][0]["delta"]["tool_calls"]
        self.assertEqual((calls[0]["index"], calls[0]["function"]["name"]), (0, "get_weather"))
        self.assertEqual(json.loads(calls[0]["function"]["arguments"]), {"city": "Oslo"})
        self.assertEqual(events[-1]["choices"][0]["finish_reason"], "tool_calls")
        self.assertEqual(events[-1]["timings"], {"predicted_n": 20})
        self.assertEqual(events[0]["id"], "x1")

    def test_unparseable_held_reply_is_released_verbatim(self):
        lines = sse(chunk('{"answer": '), chunk('42}'), chunk(finish="stop"))
        self.assertEqual(self.repair(lines), lines)

    def test_native_tool_calls_pass_through(self):
        native = {"id": "x1", "choices": [{"index": 0, "delta": {"tool_calls": [{"index": 0, "id": "c", "function": {
            "name": "list_dir", "arguments": "{}"}}]}, "finish_reason": None}]}
        lines = sse(native, chunk(finish="tool_calls"))
        self.assertEqual(self.repair(lines), lines)

    def test_forced_choice_recovers_a_call_before_runaway_text(self):
        lines = sse(chunk('```json\n{"name": "list_dir", "arguments": {"path": "."}}\n```'),
                    chunk(" This command will"), chunk(finish="length"))
        self.assertEqual(self.repair(lines), lines)
        events = events_of(self.repair(lines, tool_choice="required"))
        self.assertEqual(events[0]["choices"][0]["delta"]["tool_calls"][0]["function"]["name"], "list_dir")


class NonStreamRepairTests(unittest.TestCase):
    def test_forced_choice_and_recovery_count(self):
        with mock.patch.object(BenchEngine, "__init__", lambda self: None):
            engine = BenchEngine()
        text = '```json\n{"name": "list_dir", "arguments": {"path": "."}}\n```\nThis command will'
        metrics = mock.Mock(recovered_calls=0)
        with mock.patch("vulcaris.engine.current_request") as current:
            current.get.return_value = metrics
            auto = engine._normalize_fallback_tool_calls(
                {"choices": [{"message": {"content": text}, "finish_reason": "length"}]}, TOOLS)
            self.assertEqual(auto["choices"][0]["message"]["content"], text)
            forced = engine._normalize_fallback_tool_calls(
                {"choices": [{"message": {"content": text}, "finish_reason": "length"}]}, TOOLS, "required")
        self.assertEqual(forced["choices"][0]["finish_reason"], "tool_calls")
        self.assertIsNone(forced["choices"][0]["message"]["content"])
        self.assertEqual(metrics.recovered_calls, 1)


if __name__ == "__main__":
    unittest.main()
