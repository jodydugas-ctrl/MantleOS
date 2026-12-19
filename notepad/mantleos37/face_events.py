"""Interpret a finite native Face contract, never authorize its output."""
from pathlib import Path
from .TheCompiler import parse_anchor

RULE = parse_anchor(Path(__file__).with_name('EditorEvents.anchor').read_text(encoding='utf-8'))


def command_for(event):
    token = event if type(event) is str and event in RULE.inputs['event'] else 'unsupported'
    return RULE.evaluate(token)[0]
