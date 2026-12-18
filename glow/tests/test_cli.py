import os
import subprocess
import sys

from interpreter.cli import main


def test_cli_simulation_success(tmp_path):
    glow_file = tmp_path / "prog.glow"
    glow_file.write_text("leds 1; set 0 color #FF0000; on 0; wait 500ms; off 0;", encoding="utf-8")

    glow_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    proc = subprocess.run(
        [sys.executable, os.path.join(glow_dir, "main.py"), str(glow_file)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "0ms: LED 0 on, color #FF0000, brightness 100%" in proc.stdout
    assert "Время завершения программы: 500 ms" in proc.stdout
    assert proc.stderr == ""


def test_cli_errors_return_nonzero(tmp_path):
    assert main(["non_existent_123.glow"]) == 1
    assert main([]) != 0

    bad_sem = tmp_path / "bad_sem.glow"
    bad_sem.write_text("leds 2; on 5;", encoding="utf-8")
    assert main([str(bad_sem)]) == 1

    bad_syn = tmp_path / "bad_syn.glow"
    bad_syn.write_text("leds 2 on 0;", encoding="utf-8")
    assert main([str(bad_syn)]) == 1
