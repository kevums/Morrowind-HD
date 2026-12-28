"""5.35's boat input with an off switch: config/helm-look-original gives back 5.34's routing (both members need it)."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parents[2] / 'splitscreen/perf/lab/tide535/Helm.hpp'
HEADER = HERE / 'Helm.hpp'


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old[:80])
    return text.replace(old, new)


def header(text):
    """Members 44 and 183 carry the header's text."""
    return once(text, OLD.read_text(), HEADER.read_text())


def control(text):
    text = header(text)
    return once(text, '                if (!watercraftPilot && edge(MoveGameplayEdge::ResetPitch) &&',
                '                if ((!watercraftPilot || OpenMWPS3::HelmInput::original()) && edge(MoveGameplayEdge::ResetPitch) &&')
