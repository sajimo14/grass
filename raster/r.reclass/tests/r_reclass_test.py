import io
from pathlib import Path

import pytest


def test_reclass_of_reclass_with_no_category_mapped(session_tools):
    """Reclass of a reclass which maps no category is all null"""
    session_tools.r_mapcalc(expression="base = 2000000000")
    session_tools.r_reclass(
        input="base", output="rc1", rules=io.StringIO("2000000000 = 5")
    )
    session_tools.r_reclass(input="rc1", output="rc2", rules=io.StringIO("1 = 7"))
    assert session_tools.r_univar(map="rc2", format="json")["n"] == 0


@pytest.fixture
def base_map(session_tools):
    """Raster map with one recorded reclass map, and a function to list these"""
    session_tools.r_mapcalc(expression="base = row()")
    session_tools.r_reclass(input="base", output="recorded", rules=io.StringIO("* = 1"))
    env = session_tools.g_gisenv(get="GISDBASE,LOCATION_NAME,MAPSET", sep="/")
    path = Path(env.text) / "cell_misc" / "base" / "reclassed_to"
    return lambda: [line.split("@")[0] for line in path.read_text().splitlines()]


def test_output_is_recorded_by_default(session_tools, base_map):
    """Input knows about its reclass maps"""
    session_tools.r_reclass(input="base", output="other", rules=io.StringIO("* = 2"))
    assert base_map() == ["recorded", "other"]
    session_tools.g_remove(type="raster", name="other", flags="f")
    assert base_map() == ["recorded"]


def test_n_flag_leaves_input_unchanged(session_tools, base_map):
    """The n flag gives a usable map which the input does not know about"""
    session_tools.r_reclass(
        input="base", output="other", rules=io.StringIO("* = 2"), flags="n"
    )
    assert base_map() == ["recorded"]
    assert session_tools.r_univar(map="other", format="json")["mean"] == 2


def test_rename_and_remove_of_unrecorded_map(session_tools, base_map):
    """A map which the input does not know about can be renamed and removed"""
    session_tools.r_reclass(
        input="base", output="other", rules=io.StringIO("* = 2"), flags="n"
    )
    session_tools.g_rename(raster=("other", "renamed"))
    assert session_tools.r_univar(map="renamed", format="json")["mean"] == 2
    session_tools.g_remove(type="raster", name="renamed", flags="f")
    assert base_map() == ["recorded"]
