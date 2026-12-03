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
"""Module for the NASA Advanced Composition Explorer (ACE) EPAM instrument.

Properties
----------
platform
    'ace'
name
    'swepam_l2'
tag
    'base' or 'key'
inst_id
    '64sec', '5min', '1hr'

References
----------
- Stone, E., Frandsen, A., Mewaldt, R. et al. The Advanced Composition Explorer.
  Space Science Reviews 86, 1–22 (1998). https://doi.org/10.1023/A:1005082526237
- McComas, D., Bame, S., Barker, P. et al. Solar Wind Electron Proton Alpha
  Monitor (SWEPAM) for the Advanced Composition Explorer. Space Science Reviews
  86, 563–612 (1998). https://doi.org/10.1023/A:1005040232597

Notes
-----
- Level 1 ACE data is available through `ace_swepam`
- Release notes at
  https://cdaweb.gsfc.nasa.gov/pub/data/ace/swepam/swepam_level2_release_notes.txt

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
name = 'swepam_l2'
tags = {'base': 'ACE/SWEPAM Solar Wind Experiment Base Data',
        'key': 'ACE/SWEPAM Solar Wind Experiment Key Parameters'}
inst_ids = {'64sec': ['base'], '5min': ['key'], '1hr': ['key', 'base']}

# ----------------------------------------------------------------------------
# Instrument test attributes

_test_dates = {id: {tag: dt.datetime(2021, 1, 1) for tag in inst_ids[id]}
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
strid = {'64sec': {'base': 'h0'},
         '5min': {'key': 'k0'},
         '1hr': {'base': 'h2', 'key': 'k1'}}
fname = ''.join(('ac_{sid:s}_swe_{{year:4d}}{{month:02d}}{{day:02d}}_',
                 'v{{version:02d}}.cdf'))
supported_tags = {id: {tag: fname.format(sid=strid[id][tag])
                       for tag in inst_ids[id]}
                  for id in inst_ids.keys()}
list_files = functools.partial(general.list_files,
                               supported_tags=supported_tags)


# Set the load routine
load = ace.load

# Set the download routine
download_tags = {'64sec': {'base': 'AC_H0_SWE'},
                 '5min': {'key': 'AC_K0_SWE'},
                 '1hr': {'base': 'AC_H2_SWE', 'key': 'AC_K1_SWE'}}

download = functools.partial(cdaweb.cdas_download, supported_tags=download_tags)

# Set the list_remote_files routine
list_remote_files = functools.partial(cdaweb.cdas_list_remote_files,
                                      supported_tags=download_tags)
