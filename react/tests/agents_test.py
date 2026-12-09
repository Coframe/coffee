import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from agents import baseline, component_path
from agents.approximate_costs import approximate_costs

MODEL = "gpt-5.6-sol"


def fake_stream(*parts):
    return iter(
        SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=part))])
        for part in parts
    )


class TestApproximateCosts(unittest.TestCase):
    def setUp(self):
        self.fx_args = {
            "model": MODEL,
            "messages": [{"role": "user", "content": "Make the button blue"}],
        }

    def test_current_model_is_priced(self):
        cost = approximate_costs(self.fx_args, "<button className='blue' />")
        self.assertGreater(cost["total_cost"], 0)
        self.assertGreater(cost["total_tokens"], 0)

    def test_model_unknown_to_tiktoken_falls_back_to_o200k_base(self):
        with mock.patch(
            "agents.approximate_costs.tiktoken.encoding_for_model",
            side_effect=KeyError(MODEL),
        ):
            cost = approximate_costs(self.fx_args, "<button />")
        self.assertGreater(cost["total_tokens"], 0)


class TestComponentPathAgent(unittest.TestCase):
    def test_run_uses_current_model_and_returns_path(self):
        agent = component_path.ComponentPathAgent()
        with tempfile.TemporaryDirectory() as directory, \
                mock.patch.object(component_path.ComponentPathAgent, "cache", {}), \
                mock.patch.object(component_path, "client") as client:
            client.chat.completions.create.return_value = fake_stream(
                '{"file_path": ', '"components/Hero.tsx"}'
            )
            outputs = list(
                agent.run(
                    directory=directory,
                    component="Hero",
                    parent_file_path="app/page.tsx",
                    import_statement="import Hero from '../components/Hero'",
                )
            )

        self.assertEqual(
            client.chat.completions.create.call_args.kwargs["model"], MODEL
        )
        self.assertEqual(outputs[-1], {"file_path": "components/Hero.tsx"})


class TestBaselineAgent(unittest.TestCase):
    def test_modify_file_uses_current_model_and_writes_file(self):
        agent = baseline.BaselineAgent()
        new_code = "export default function Hero() {\n  return <h1>Hi</h1>\n}\n"
        with tempfile.TemporaryDirectory() as directory, \
                mock.patch.object(baseline.BaselineAgent, "cache", {}), \
                mock.patch.object(baseline, "client") as client:
            source_file = os.path.join(directory, "Hero.tsx")
            client.chat.completions.create.return_value = fake_stream(
                "```tsx\n", new_code, "```"
            )
            outputs = list(
                agent.modify_file(
                    user_query="A hero with a big heading",
                    file_content="",
                    parent_file_content="<Coffee>A hero with a big heading</Coffee>",
                    example_content="",
                    source_file=source_file,
                )
            )
            with open(source_file) as f:
                written = f.read()

        self.assertEqual(
            client.chat.completions.create.call_args.kwargs["model"], MODEL
        )
        self.assertEqual(written, new_code)
        self.assertTrue(outputs[-1].startswith("Cost: $"))
