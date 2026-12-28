"""Shared fixtures: the design is computed once per test session."""

import pytest

from canopy import bom, design, electrical, geometry, params


@pytest.fixture(scope="session")
def p():
    return params.load()


@pytest.fixture(scope="session")
def g(p):
    return geometry.build(p)


@pytest.fixture(scope="session")
def result(p):
    return design.run(p)


@pytest.fixture(scope="session")
def elec(p, g):
    return electrical.run(p, g)


@pytest.fixture(scope="session")
def materials_list(p, g, elec):
    return bom.build(p, g, elec)
