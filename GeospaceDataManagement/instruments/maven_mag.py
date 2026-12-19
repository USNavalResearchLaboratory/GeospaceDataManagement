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
"""Module for the NASA MAVEN magnetometer.

Supports the Magnetometer (MAG) onboard the Mars Atmosphere and Volatile
Evolution (MAVEN) satellite. Accesses local data in CDF format. Downloads from
CDAWeb.

Properties
----------
platform
    'maven'
name
    'mag'
tag
    None supported
inst_id
    None supported

Warnings
--------

- Only supports level-2 sunstate 1 second data.

Examples
--------
::
    import GeospaceDataManagement as gdm

    mag = gdm.Instrument(platform='maven', name='mag')
    mag.download(dt.datetime(2020, 1, 1), dt.datetime(2020, 1, 31))
    mag.load(2020, 1, use_header = True)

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
name = 'mag'
tags = {'': 'Level 2 magnetometer data'}
inst_ids = {'': ['']}

# ----------------------------------------------------------------------------
# Instrument test attributes

_test_dates = {'': {'': dt.datetime(2020, 1, 1)}}

# ----------------------------------------------------------------------------
# Instrument methods

# Use standard init routine
init = functools.partial(nasa_gen.init, module=maven, name=name)


# Use default clean
clean = nasa_gen.clean


# ----------------------------------------------------------------------------
# Instrument functions

# Set the list_files routine
fname = ''.join(('mvn_mag_l2-sunstate-1sec_{year:04d}{month:02d}{day:02d}_',
                 'v{version:02d}_r{revision:02d}.cdf'))
supported_tags = {'': {'': fname}}
list_files = functools.partial(general.list_files,
                               supported_tags=supported_tags)
# Set the download routine
download_tags = {'': {'': 'MVN_MAG_L2-SUNSTATE-1SEC'}}
download = functools.partial(cdaweb.cdas_download, supported_tags=download_tags)

# Set the list_remote_files routine
list_remote_files = functools.partial(cdaweb.cdas_list_remote_files,
                                      supported_tags=download_tags)

# Set the load routine
load = functools.partial(cdaweb.load_xarray, epoch_name='epoch')
