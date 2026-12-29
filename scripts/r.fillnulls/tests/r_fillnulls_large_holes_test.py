# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test of filling holes larger than a subregion of r.resamp.bspline"""

import os

import pytest

import grass.script as gs
from grass.tools import Tools

# Both sides of the hole are 600 apart. When each side is only continued as a flat
# area, the error in the middle is about 300.
MAX_ERROR = 40


@pytest.fixture
def tools(tmp_path):
    """Tools in an XY project with a slope which has a hole of 600 by 40 cells"""
    project = tmp_path / "xy_test"
    gs.create_project(project)
    with (
        gs.setup.init(project, env=os.environ.copy()) as session,
        Tools(session=session) as tools,
    ):
        tools.g_region(s=0, n=40, w=0, e=900, res=1)
        tools.r_mapcalc(expression="slope = double(col())")
        tools.r_mapcalc(
            expression="holes = if(col() > 150 && col() <= 750, null(), slope)"
        )
        yield tools


def largest_error(tools, name):
    """Get the largest difference from the original slope"""
    tools.r_mapcalc(expression=f"error = abs({name} - slope)", overwrite=True)
    return tools.r_univar(map="error", format="json")["max"]


@pytest.mark.parametrize("method", ["bilinear", "bicubic"])
def test_large_hole(tools, method):
    """The hole is filled and continues the slope around it"""
    tools.r_fillnulls(input="holes", output="filled", method=method)
    assert tools.r_univar(map="filled", format="json")["null_cells"] == 0
    assert largest_error(tools, "filled") < MAX_ERROR


def test_mask_hides_part_of_large_hole(tools):
    """Only visible cells are filled, but hidden cells are used"""
    tools.r_mapcalc(expression="area = if(col() <= 450, 1, null())")
    tools.r_mask(raster="area")
    tools.r_fillnulls(input="holes", output="filled", method="bicubic")
    tools.r_mask(flags="r")
    assert tools.r_univar(map="filled", format="json")["null_cells"] == 450 * 40
    assert largest_error(tools, "filled") < MAX_ERROR
