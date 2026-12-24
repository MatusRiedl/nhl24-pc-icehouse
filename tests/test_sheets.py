"""The rosters as an Excel file and back."""
import io
import os
import zipfile

import pytest

from icehouse import xlsx
from test_tools import tools  # noqa: F401  (the launcher with a stand-in for the helper)

ROWS = [["ID", "First name", "Team", "Number"], [7, "Zdeno é", "Boston <Bruins> & co", 33], [8, "=1+1", None, 0]]


class Window:
    def __init__(self, path):
        self.path = path

    def create_file_dialog(self, kind, **_):
        return [str(self.path)] if self.path else None


def test_a_workbook_comes_back_as_it_was(tmp_path):
    data = xlsx.write(io.BytesIO(), [("Players", ROWS)])
    assert xlsx.read(data) == {"Players": ROWS}


@pytest.mark.parametrize("cell, why", [('<c r="A1"><f>1+1</f><v>2</v></c>', "formula"), ('<c r="A1" t="inlineStr"><is><t>%s</t></is></c>' % ("x" * 300), "longer")])
def test_what_is_refused(cell, why):
    data = xlsx.write(io.BytesIO(), [("Players", [["ID"]])])
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as old, zipfile.ZipFile(out, "w") as new:
        for name in old.namelist():
            text = old.read(name).decode()
            if name.endswith("sheet1.xml"):
                text = text[:text.index("<sheetData>")] + f'<sheetData><row r="1">{cell}</row></sheetData></worksheet>'
            new.writestr(name, text)
    with pytest.raises(xlsx.XlsxError, match=why):
        xlsx.read(out.getvalue())


def test_out_to_excel_and_back_in(tools, tmp_path):
    tools._window = Window(tmp_path / "roster")
    said = tools.sheet_save("nhl")
    assert said["players"] == 1 and said["path"].endswith("roster.xlsx") and os.listdir(tmp_path).count("roster.xlsx") == 1
    tools._window = Window(said["path"])
    back = tools.sheet_open()
    assert back["file"] == "roster.xlsx" and back["done"] == {"players": 1, "got": {"Players": [["ID", "Name"], [7, "é"]]}}


def test_a_file_that_is_no_workbook(tools, tmp_path):
    (tmp_path / "a.xlsx").write_bytes(b"hello")
    tools._window = Window(tmp_path / "a.xlsx")
    assert "not an .xlsx" in tools.sheet_open()["error"]
    tools._window = Window(None)
    assert tools.sheet_open() == {}
    assert "Unknown" in tools.sheet_save("everything")["error"]
