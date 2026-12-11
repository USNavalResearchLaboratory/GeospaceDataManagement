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
"""Module for the NASA MAVEN Solar Energetic Particle instrument.

Supports the Solar Energetic Particle (SEP) data from onboard the Mars
Atmosphere and Volatile Evolution (MAVEN) satellite. Accesses local data in CDF
format and downloads from CDAWeb.

Properties
----------
platform
    'maven'
name
    'sep'
tag
    None supported
inst_id
    ['s1', 's2']

Examples
--------
::
    import GeospaceDataManagement as gdm

    sep = gdm.Instrument(platform='maven', name='sep', inst_id='s1')
    sep.download(dt.datetime(2020, 1, 1), dt.datetime(2020, 1, 31))
    sep.load(2020, 1, use_header=True)

"""

import datetime as dt
import functools

from GeospaceDataManagement.instruments.methods import general
from GeospaceDataManagement.instruments.nasa_methods import cdaweb
from GeospaceDataManagement.instruments.nasa_methods import general as nasa_gen
from GeospaceDataManagement.instruments.nasa_methods import maven

# ----------------------------------------------------------------------------
# Instrument attributes

platform = 'maven'
name = 'sep'
tags = {'': 'Level 2 Solar Energetic Particle data'}
inst_ids = {'s1': [''], 's2': ['']}

# ----------------------------------------------------------------------------
# Instrument test attributes

_test_dates = {id: {'': dt.datetime(2020, 1, 1)} for id in inst_ids.keys()}

# TODO(#2): Remove when compliant with multi-day load tests
_new_tests = {inst_id: {tag: False for tag in tags.keys()}
              for inst_id in inst_ids.keys()}

# ----------------------------------------------------------------------------
# Instrument methods

# Use standard init routine
init = functools.partial(nasa_gen.init, module=maven, name=name)

# Use default clean
clean = nasa_gen.clean

# ----------------------------------------------------------------------------
# Instrument functions
#
# Use the MAVEN and pysat methods

# Set the list_files routine
fname = ''.join(('mvn_sep_l2_s1-cal-svy-full_{year:04d}{month:02d}{day:02d}_',
                 'v{version:02d}_r{revision:02d}.cdf'))

fname2 = ''.join(('mvn_sep_l2_s2-cal-svy-full_{year:04d}{month:02d}{day:02d}_',
                 'v{version:02d}_r{revision:02d}.cdf'))

supported_tags = {'s1': {'': fname},
                  's2': {'': fname2}}

list_files = functools.partial(general.list_files,
                               supported_tags=supported_tags)

# Set the download routine
download_tags = {'s1': {'': 'MVN_SEP_L2_S1-CAL-SVY-FULL'},
                 's2': {'': 'MVN_SEP_L2_S2-CAL-SVY-FULL'}}

# Set the download routine
download = functools.partial(cdaweb.cdas_download, supported_tags=download_tags)

# Set the list_remote_files routine
list_remote_files = functools.partial(cdaweb.cdas_list_remote_files,
                                      supported_tags=download_tags)

# Set the load routine
load = functools.partial(cdaweb.load_xarray, epoch_name='epoch')
