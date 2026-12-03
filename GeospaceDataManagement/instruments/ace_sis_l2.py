#!/usr/bin/env python
#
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
"""Module for the NASA Advanced Composition Explorer (ACE) SIS instrument.

Properties
----------
platform
    'ace'
name
    'sis_l2'
tag
    'base' or 'key'
inst_id
    '256sec' or '1hr'

References
----------
- Stone, E., Frandsen, A., Mewaldt, R. et al. The Advanced Composition Explorer.
  Space Science Reviews 86, 1–22 (1998). https://doi.org/10.1023/A:1005082526237
- Stone, E., Cohen, C., Cook, W. et al. The Solar Isotope Spectrometer for the
  Advanced Composition Explorer. Space Science Reviews 86, 357–408 (1998).
  https://doi.org/10.1023/A:1005027929871

Notes
-----
- Level 1 ACE data is available through `ace_sis`
- Release notes are located in: https://cdaweb.gsfc.nasa.gov/pub/data/ace/

Warnings
--------
- The cleaning parameters for the instrument are still under development.

"""

import datetime as dt
import functools

from GeospaceDataManagement.instruments.methods import general
from GeospaceDataManagement.instruments.nasa_methods import ace
from GeospaceDataManagement.instruments.nasa_methods import cdaweb
from GeospaceDataManagement.instruments.nasa_methods import general as nasa_gen

# ----------------------------------------------------------------------------
# Instrument attributes

platform = 'ace'
name = 'sis_l2'
tags = {'base': 'ACE/SIS Solar Isotope Spectrometer Base Data',
        'key': 'ACE/SIS Solar Isotope Spectrometer Key Parameters'}
inst_ids = {'256sec': ['base'],
            '1hr': ['base', 'key']}

# ----------------------------------------------------------------------------
# Instrument test attributes

_test_dates = {id: {tag: dt.datetime(2022, 1, 1) for tag in inst_ids[id]}
               for id in inst_ids.keys()}

# ----------------------------------------------------------------------------
# Instrument methods


# Use standard init routine
init = functools.partial(nasa_gen.init, module=ace, name=name)

# Use default clean
clean = nasa_gen.clean

# ----------------------------------------------------------------------------
# Instrument functions
#
# Use the default CDAWeb and pysat methods

# Set the list_files routine
strid = {'256sec': {'base': 'h1'},
         '1hr': {'base': 'h2', 'key': 'k0'}}
fname = ''.join(('ac_{sid:s}_sis_{{year:4d}}{{month:02d}}{{day:02d}}_',
                 'v{{version:02d}}.cdf'))
supported_tags = {id: {tag: fname.format(sid=strid[id][tag])
                       for tag in inst_ids[id]}
                  for id in inst_ids.keys()}
list_files = functools.partial(general.list_files,
                               supported_tags=supported_tags)

# Set the load routine
load = ace.load

# Set the download routine
download_tags = {'256sec': {'base': 'AC_H1_SIS'},
                 '1hr': {'base': 'AC_H2_SIS', 'key': 'AC_K0_SIS'}}

download = functools.partial(cdaweb.cdas_download, supported_tags=download_tags)

# Set the list_remote_files routine
list_remote_files = functools.partial(cdaweb.cdas_list_remote_files,
                                      supported_tags=download_tags)
