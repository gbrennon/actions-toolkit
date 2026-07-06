"""Integration tests for FileSystemAdapter using real filesystem."""

from pathlib import Path

from actions_toolkit.adapters.file_system import FileSystemAdapter


def test_exists(tmp_path: Path) -> None:
    fs = FileSystemAdapter()
    d = tmp_path / "sub"
    d.mkdir()
    f = d / "file.txt"
    f.write_text("hello")

    assert fs.exists(str(d))
    assert fs.exists(str(f))
    assert not fs.exists(str(tmp_path / "nope"))


def test_is_file(tmp_path: Path) -> None:
    fs = FileSystemAdapter()
    f = tmp_path / "a.txt"
    f.write_text("data")
    d = tmp_path / "adir"
    d.mkdir()

    assert fs.is_file(str(f)) is True
    assert fs.is_file(str(d)) is False
    assert fs.is_file(str(tmp_path / "nope")) is False


def test_is_dir(tmp_path: Path) -> None:
    fs = FileSystemAdapter()
    d = tmp_path / "adir"
    d.mkdir()
    f = tmp_path / "a.txt"
    f.write_text("data")

    assert fs.is_dir(str(d)) is True
    assert fs.is_dir(str(f)) is False
    assert fs.is_dir(str(tmp_path / "nope")) is False


def test_unlink(tmp_path: Path) -> None:
    fs = FileSystemAdapter()
    f = tmp_path / "a.txt"
    f.write_text("data")

    fs.unlink(str(f))
    assert not f.exists()


def test_make_temp_dir_and_remove_dir(tmp_path: Path) -> None:
    fs = FileSystemAdapter()
    temp = fs.make_temp_dir("act-test-")
    assert Path(temp).is_dir()
    assert "act-test-" in temp

    fs.remove_dir(temp)
    assert not Path(temp).exists()


def test_copy_tree(tmp_path: Path) -> None:
    fs = FileSystemAdapter()
    src = tmp_path / "src"
    src.mkdir()
    (src / "inner.txt").write_text("content")
    dst = tmp_path / "dst"

    fs.copy_tree(str(src), str(dst))
    assert dst.is_dir()
    assert (dst / "inner.txt").is_file()
    assert (dst / "inner.txt").read_text() == "content"


def test_copy_file(tmp_path: Path) -> None:
    fs = FileSystemAdapter()
    src = tmp_path / "src.txt"
    src.write_text("data")
    dst = tmp_path / "dst.txt"

    fs.copy_file(str(src), str(dst))
    assert dst.is_file()
    assert dst.read_text() == "data"


def test_list_dir(tmp_path: Path) -> None:
    fs = FileSystemAdapter()
    (tmp_path / "file_a.txt").write_text("")
    (tmp_path / "file_b.txt").write_text("")
    (tmp_path / "sub").mkdir()

    entries = fs.list_dir(str(tmp_path))
    names = {e[0] for e in entries}
    assert names == {"file_a.txt", "file_b.txt", "sub"}

    by_name = {e[0]: (e[1], e[2]) for e in entries}
    assert by_name["file_a.txt"] == (False, False)
    assert by_name["sub"] == (True, False)
