import multiprocessing

import pytest

from sandbox.text_channel import TextChannel


@pytest.mark.parametrize(
    ("sent", "received"),
    [("é ✓", "é ✓"), ("", ""), ("\ud800", "\\ud800")],
)
def test_text_arrives_on_the_other_side(sent, received):
    first, second = map(TextChannel, multiprocessing.Pipe())

    first.send(sent)

    assert second.receive() == received
