import pytest

from photobox.core import dcf


def test_first_session_starts_at_one(tmp_path):
    paths = dcf.save_session(tmp_path, [b"a", b"b", b"c", b"d"], b"collage")
    assert [p.name for p in paths] == ["PBOX0001.JPG", "PBOX0002.JPG", "PBOX0003.JPG",
                                       "PBOX0004.JPG", "PBOX0005.JPG"]
    assert paths[0].parent == tmp_path / "DCIM" / "100PHOTO"
    assert paths[4].read_bytes() == b"collage"
    assert not list(paths[0].parent.glob("*.tmp"))


def test_numbering_continues_after_existing_files(tmp_path):
    directory = dcf.folder(tmp_path)
    directory.mkdir(parents=True)
    (directory / "IMG_0042.JPG").write_bytes(b"x")  # other DCF file names count too
    (directory / "notes.txt").write_text("ignored")
    paths = dcf.save_session(tmp_path, [b"a"], b"c")
    assert [p.name for p in paths] == ["PBOX0043.JPG", "PBOX0044.JPG"]


def test_gap_is_not_reused(tmp_path):
    dcf.save_session(tmp_path, [b"a", b"b", b"c", b"d"], b"e")
    (dcf.folder(tmp_path) / "PBOX0002.JPG").unlink()
    assert dcf.next_block(tmp_path) == 6


def test_full_when_numbers_exhausted(tmp_path):
    directory = dcf.folder(tmp_path)
    directory.mkdir(parents=True)
    (directory / "PBOX9996.JPG").write_bytes(b"x")
    with pytest.raises(dcf.StorageFull):
        dcf.check_room(tmp_path)  # 9997..10001 does not fit


def test_last_possible_block(tmp_path):
    directory = dcf.folder(tmp_path)
    directory.mkdir(parents=True)
    (directory / "PBOX9994.JPG").write_bytes(b"x")
    assert dcf.next_block(tmp_path) == 9995  # 9995..9999 fits exactly
    (directory / "PBOX9995.JPG").write_bytes(b"x")
    with pytest.raises(dcf.StorageFull):
        dcf.next_block(tmp_path)


def test_full_when_too_little_space(tmp_path, monkeypatch):
    class Usage:
        free = 10 * 1024 * 1024
    monkeypatch.setattr(dcf.shutil, "disk_usage", lambda _p: Usage)
    with pytest.raises(dcf.StorageFull):
        dcf.check_room(tmp_path)


def test_save_reports_progress(tmp_path):
    from photobox.core import dcf
    steps = []
    dcf.save_session(tmp_path, [b"1", b"2"], b"c", progress=lambda d, n: steps.append((d, n)))
    assert steps == [(1, 3), (2, 3), (3, 3)]
