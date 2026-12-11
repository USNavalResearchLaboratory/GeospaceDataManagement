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
"""Module for the NASA MAVEN in situ instruments.

Supports the in situ Key Parameter (KP) data from multiple instruments
onboard the Mars Atmosphere and Volatile Evolution (MAVEN) satellite.

Accesses local data in CDF format.
Downloads from CDAWeb.

Properties
----------
platform
    'maven'
name
    'insitu_kp'
tag
    None supported
inst_id
    None supported


Examples
--------
::
    import GeospaceDataManagement as gdm

    insitukp = gdm.Instrument(platform='maven', name='insitu_kp')
    insitukp.download(dt.datetime(2020, 1, 1), dt.datetime(2020, 1, 31))
    insitukp.load(2020, 1, use_header=True)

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
name = 'insitu_kp'
tags = {'': 'in situ Key Parameter data'}
inst_ids = {'': ['']}

# ----------------------------------------------------------------------------
# Instrument test attributes

_test_dates = {'': {'': dt.datetime(2020, 1, 1)}}

# TODO(#2): Remove when compliant with multi-day load tests
_new_tests = {'': {'': False}}

# ----------------------------------------------------------------------------
# Instrument methods

# Use standard init routine
init = functools.partial(nasa_gen.init, module=maven, name=name)


# Use default clean
clean = functools.partial(nasa_gen.clean,
                          skip_names=['Rotation_matrix_IAU_MARS_MAVEN_MSO',
                                      'Rotation_matrix_SPACECRAFT_MAVEN_MSO'])


def preprocess(self):
    """Reformat data after loading."""

    # Fix the rotation matrices to not have duplicate dimensions
    for dkey in ['Rotation_matrix_IAU_MARS_MAVEN_MSO',
                 'Rotation_matrix_SPACECRAFT_MAVEN_MSO']:
        self.data[dkey] = (('time', 'compno_3', 'compno_3a'),
                           self.data[dkey].values, self.data[dkey].attrs)
    return


# ----------------------------------------------------------------------------
# Instrument functions

# Set the list_files routine
fname = ''.join(('mvn_insitu_kp-4sec_{year:04d}{month:02d}{day:02d}_',
                 'v{version:02d}_r{revision:02d}.cdf'))
supported_tags = {'': {'': fname}}
list_files = functools.partial(general.list_files,
                               supported_tags=supported_tags)
# Set the download routine
download_tags = {'': {'': 'MVN_INSITU_KP-4SEC'}}
download = functools.partial(cdaweb.cdas_download, supported_tags=download_tags)

# Set the list_remote_files routine
list_remote_files = functools.partial(cdaweb.cdas_list_remote_files,
                                      supported_tags=download_tags)


# Set the load routine
load = functools.partial(cdaweb.load_xarray, epoch_name='epoch')
