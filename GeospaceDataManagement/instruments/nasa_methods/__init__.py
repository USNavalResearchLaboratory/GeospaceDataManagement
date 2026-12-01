#!/usr/bin/env pythond in License.md
# Full author list can be found in CITATION.cff
#
# ----------------------------------------------------------------------------
# Original Authors: pysat development team, (c) 2023 pysat
#
# Modified 2026+
# This is a U.S. government work and not under copyright protection in the U.S.
#
# DISTRIBUTION STATEMENT A: Approved for public release. Distribution is
# unlimited.
# ----------------------------------------------------------------------------
"""Methods for NASA instruments."""

try:
    from GeospaceDataManagement.instruments.nasa_methods._cdf import CDF  # noqa F401
    from GeospaceDataManagement.instruments.nasa_methods import cdaweb  # noqa F401
    from GeospaceDataManagement.instruments.nasa_methods import cnofs  # noqa F401
    from GeospaceDataManagement.instruments.nasa_methods import de2  # noqa F401
    from GeospaceDataManagement.instruments.nasa_methods import dmsp  # noqa F401
    from GeospaceDataManagement.instruments.nasa_methods import formosat  # noqa F401
    from GeospaceDataManagement.instruments.nasa_methods import general  # noqa F401
    from GeospaceDataManagement.instruments.nasa_methods import gps  # noqa F401
    from GeospaceDataManagement.instruments.nasa_methods import icon  # noqa F401
    from GeospaceDataManagement.instruments.nasa_methods import iss  # noqa F401
    from GeospaceDataManagement.instruments.nasa_methods import jhuapl  # noqa F401
    from GeospaceDataManagement.instruments.nasa_methods import omni  # noqa F401
    from GeospaceDataManagement.instruments.nasa_methods import reach  # noqa F401
    from GeospaceDataManagement.instruments.nasa_methods import ses14  # noqa F401
    from GeospaceDataManagement.instruments.nasa_methods import timed  # noqa F401
    from GeospaceDataManagement.instruments.nasa_methods import mgs  # noqa F401
except ImportError:
    raise ImportError('missing NASA dependencies')
