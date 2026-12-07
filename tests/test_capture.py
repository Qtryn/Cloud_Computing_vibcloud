import io

import pytest

from scripts.capture import read_window


class SerialRows(io.BytesIO):
    def read_until(self, expected, size):
        assert expected == b"\n"
        return self.readline(size)


def frame(header="# BEGIN errors=0 seq=1 missed=0 dropped=0", period=2000, x="0.0"):
    samples = "".join(f"{i * period},{x},0.0,0.0\n" for i in range(500))
    return SerialRows(f"# STATS\n{header}\n{samples}# END\n".encode("ascii"))


def test_capture_accepts_a_contiguous_window():
    rows, quality = read_window(frame(), 1)
    assert len(rows) == 500
    assert quality == (500, 2000, 2000)
    read_window(frame("# BEGIN errors=0"), 1, legacy=True)


@pytest.mark.parametrize("data,sequence", [
    (frame(), 2),
    (frame("# BEGIN errors=0 seq=1 missed=1 dropped=0"), 1),
    (frame("# BEGIN errors=1 seq=1 missed=0 dropped=0"), 1),
    (frame(period=2100), 1),
    (frame(x="nan"), 1),
    (SerialRows(b"# BEGIN errors=0 seq=1 missed=0 dropped=0\n"), 1),
])
def test_capture_rejects_corruption(data, sequence):
    with pytest.raises(ValueError):
        read_window(data, sequence)
