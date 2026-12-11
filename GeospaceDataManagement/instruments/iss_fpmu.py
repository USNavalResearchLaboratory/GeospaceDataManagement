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
"""Module for the NASA ISS FPMU instrument.

Supports the Floating Potential Measurement Unit (FPMU) instrument onboard the
International Space Station (ISS). Downloads data from the NASA Coordinated
Data Analysis Web (CDAWeb).

Properties
----------
platform
    'iss'
name
    'fpmu'
tag
    None Supported
inst_id
    None supported

Warnings
--------
- Currently clean only replaces fill values with Nans.
- Module not written by FPMU team.

"""

import datetime as dt
import functools
import numpy as np

import GeospaceDataManagement as gdm
from GeospaceDataManagement.instruments.methods import general
from GeospaceDataManagement.instruments.nasa_methods import cdaweb
from GeospaceDataManagement.instruments.nasa_methods import general as nasa_gen
from GeospaceDataManagement.instruments.nasa_methods import iss

# ----------------------------------------------------------------------------
# Instrument attributes

platform = 'iss'
name = 'fpmu'
tags = {'': ''}
inst_ids = {'': ['']}

# ----------------------------------------------------------------------------
# Instrument test attributes

_test_dates = {'': {'': dt.datetime(2017, 10, 1)}}

# ----------------------------------------------------------------------------
# Instrument methods

init = functools.partial(nasa_gen.init, module=iss, name=name)

# Use default clean
clean = nasa_gen.clean

# ----------------------------------------------------------------------------
# Instrument functions
#
# Use the default methods

# Set the list_files routine
fname = 'iss_sp_fpmu_{year:04d}{month:02d}{day:02d}_v{version:02d}.cdf'
supported_tags = {'': {'': fname}}
list_files = functools.partial(general.list_files,
                               supported_tags=supported_tags)

# Set the download routine
download_tags = {'': {'': 'ISS_SP_FPMU'}}
download = functools.partial(cdaweb.cdas_download, supported_tags=download_tags)

# Set the list_remote_files routine
list_remote_files = functools.partial(cdaweb.cdas_list_remote_files,
                                      supported_tags=download_tags)



# Set the load routine
def load(fnames, tag='', inst_id='', make_strict_time_flag=True):
    """Load ISS FPMU data and meta data.

    Parameters
    ----------
    fnames : array-like
        iterable of filename strings, full path, to data files to be loaded.
    tag : str
        Tag name used to identify particular data set to be loaded.
        (default='')
    inst_id : str
        Instrument ID used to identify particular data set to be loaded.
        (default='')
    make_strict_time_flag : bool
        The ISS FPMU data contains duplicate timestamps; if True they will
        be modified by 1 microsec to provide uniqueness (default=True)

    Returns
    -------
    data : xr.Dataset
        A xarray Dataset with data and meta data

    Raises
    ------
    ValueError
        If temporal dimensions are not consistent

    """
    data = cdaweb.load_xarray(fnames, tag=tag, inst_id=inst_id)

    if make_strict_time_flag:
        same_ind = np.where(data['time'][:-1].values == data['time'][1:].values)

        if len(same_ind[0]) > 0:
            # There are non-unique times, warn the user about alterations
            gdm.logger.warning(''.join(['Identical timestamps found in ',
                                        '{:d} places,'.format(len(same_ind[0])),
                                        ' adding 1 microsecond to the second ',
                                        'timestamp.']))
            new_times = data['time'].values

            # Alter the second unique time
            for sind in same_ind[0]:
                new_times[sind + 1] += np.timedelta64(1, "us")

            # Assign new unique time data
            data['time'] = (('time'), new_times, data['time'].attrs)

    return data
