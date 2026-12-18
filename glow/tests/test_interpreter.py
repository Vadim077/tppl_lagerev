from interpreter.ast_nodes import ASTNode
from interpreter.device import SerialDevice
from interpreter.interpreter import Interpreter, NodeVisitor
from tests.test_device import FakeStream
import pytest


def test_simulation_trace_and_time():
    code = "leds 1;\nset 0 color #FF0000;\non 0;\nwait 500ms;\noff 0;"
    res = Interpreter().run(code)
    assert res.total_ms == 500
    assert res.trace == [
        "0ms: LED 0 off, color #000000, brightness 100%",
        "0ms: LED 0 off, color #FF0000, brightness 100%",
        "0ms: LED 0 on, color #FF0000, brightness 100%",
        "500ms: LED 0 off, color #FF0000, brightness 100%",
    ]


def test_off_preserves_color_and_brightness():
    code = "leds 1; set 0 color #00FF00; set 0 brightness 75%; on 0; off 0; on 0;"
    res = Interpreter().run(code)
    assert res.leds[0].is_on is True
    assert res.leds[0].color == "#00FF00"
    assert res.leds[0].brightness == 75


def test_repeat_zero_and_nested_loops_and_all():
    code = (
        "leds 2;\n"
        "repeat 0 { on 0; wait 1s; }\n"
        "set all color #0000FF;\n"
        "repeat 2 { repeat 2 { on all; wait 100ms; off all; wait 0ms; } }"
    )
    res = Interpreter().run(code)
    assert res.total_ms == 400
    assert all(not led.is_on and led.color == "#0000FF" for led in res.leds)


def test_device_mode_sends_frames_and_sleeps():
    stream = FakeStream([b"READY\n", b"OK\n", b"OK\n", b"OK\n", b"OK\n"])
    sleeps: list[float] = []
    with SerialDevice(stream=stream) as dev:
        res = Interpreter(device=dev, sleep_fn=sleeps.append).run(
            "leds 1; set 0 color #FF0000; on 0; wait 1s; off 0;"
        )
    assert sleeps == [1.0]
    assert len(res.frames) == 4
    assert res.frames[0] == "F" + "000000" * 8
    assert res.frames[1] == "F" + "000000" * 8  # set не включает светодиод
    assert res.frames[2] == "F" + "FF0000" + "000000" * 7
    assert res.frames[3] == "F" + "000000" * 8


def test_unknown_ast_node():
    class Dummy(ASTNode):
        pass

    with pytest.raises(NotImplementedError):
        NodeVisitor().visit(Dummy())
