#!/usr/bin/env python
# Full license can be found in License.md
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
"""Provides non-instrument specific routines for REACH data."""

ackn_str = "Please load a file for full acknowledgments."

refs = {'dosimeter':
        '\n'.join((' '.join(("Guild, T., O'Brien, T.P., Boyd,",
                             "A.J., Mazur, J.E., Halford, A.J., (2019)",
                             "Intra-calibration of REACH Dosimeters,",
                             "AEROSPACE REPORT NO. TOR-2019-02361")),
                   ' '.join(("Halford, A.J., Guild, T., O'Brien, T.P., Boyd,",
                             "A.J., Mazur, J.E. (2019)",
                             "REACH Maps and Indices for UDL: Version 1,",
                             "AEROSPACE REPORT NO. TOR-2019-02650")),
                   ' '.join(("Guild, T., O'Brien, T.P., Boyd, A.J., Mazur,",
                             "J.E. (2021)",
                             "REACH Maps and Indices for UDL: Version 1",
                             "AEROSPACE REPORT NO. TOR-2021-01076"))))}
