"""tools/prepare_card.py: copies the software and adds the first-start command once."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import prepare_card  # noqa: E402


def card(tmp_path, extra=""):
    (tmp_path / "config.txt").write_text("")
    (tmp_path / "user-data").write_text(
        "#cloud-config\nusers:\n- name: pi\n  lock_passwd: false\n" + extra)
    return tmp_path


def test_prepares_card_once(tmp_path):
    boot = card(tmp_path)
    pdf = tmp_path / "guide.pdf"
    pdf.write_bytes(b"%PDF")
    assert prepare_card.main([str(boot), "--printer-pdf", str(pdf)]) == 0
    assert (boot / "photobox" / "system" / "firstboot.sh").is_file()
    assert (boot / "photobox" / "src" / "photobox" / "app.py").is_file()
    assert (boot / "photobox" / "handbuecher" / "SELPHY_CP1300_Printer_User_Guide_DE.pdf").is_file()
    assert prepare_card.main([str(boot)]) == 0  # again: no second command
    text = (boot / "user-data").read_text()
    assert text.count("firstboot.sh") == 1 and text.count("runcmd:") == 1


def test_existing_runcmd_is_extended(tmp_path):
    boot = card(tmp_path, "runcmd:\n  - [echo, hello]\n")
    assert prepare_card.main([str(boot)]) == 0
    text = (boot / "user-data").read_text()
    assert text.count("runcmd:") == 1 and "firstboot.sh" in text and "hello" in text


def test_refuses_without_password_or_card(tmp_path):
    assert prepare_card.main([str(tmp_path)]) == 1
    (tmp_path / "config.txt").write_text("")
    (tmp_path / "user-data").write_text("#cloud-config\nusers:\n- name: pi\n  lock_passwd: true\n")
    assert prepare_card.main([str(tmp_path)]) == 1
