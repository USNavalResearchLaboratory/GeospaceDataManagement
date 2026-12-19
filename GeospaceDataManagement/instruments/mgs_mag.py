#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Full license can be found in License.md
# Full author list can be found in CITATION.cff
#
# ----------------------------------------------------------------------------
# Original Authors: pysat development team, (c) 2023 pysat
#
# Modified 2026+
# This is a U.S. government work and not under copyright protection in the U.S.
# ----------------------------------------------------------------------------
"""Module for the NASA MGS mag instrument.

Supports the Magnetometer (MAG) onboard the Mars Global Surveyor (MGS)
satellite. Accesses local data in netCDF format. Downloads from CDAWeb.

Properties
----------
platform
    'mgs'
name
    'mag'
tag
    None supported
inst_id
    ['low', 'high']

Examples
--------
::

    import GeospaceDataManagement as gdm

    mag = gdm.Instrument('mgs', 'mag', inst_id='low')
    mag.download(dt.datetime(1998, 1, 1), dt.datetime(1998, 1, 31))
    mag.load(1998, 9)

"""

import datetime as dt
import functools
import numpy as np

from GeospaceDataManagement.instruments.methods import general
from GeospaceDataManagement.instruments.nasa_methods import cdaweb
from GeospaceDataManagement.instruments.nasa_methods import general as nasa_gen
from GeospaceDataManagement.instruments.nasa_methods import mgs
from GeospaceDataManagement.utils.io import load_netcdf

# ----------------------------------------------------------------------------
# Instrument attributes

platform = 'mgs'
name = 'mag'
tags = {'': 'Level 2 magnetometer data'}
inst_ids = {'high': [''], 'low': ['']}

# ----------------------------------------------------------------------------
# Instrument test attributes

_test_dates = {iid: {'': dt.datetime(1998, 1, 9)} for iid in inst_ids.keys()}

# ----------------------------------------------------------------------------
# Instrument methods

# Use standard init routine
init = functools.partial(nasa_gen.init, module=mgs, name=name)

# Use default clean
clean = nasa_gen.clean

# ----------------------------------------------------------------------------
# Instrument functions
#
# Use the CDAWeb and pysat methods

# Set the list_files routine
datestr = '{year:04d}{month:02d}{day:02d}_v{version:02d}'
fname1 = 'mgs_mag_high_{year:04d}{month:02d}{day:02d}_v{version:02d}.nc'
fname2 = 'mgs_mag_low_{year:04d}{month:02d}{day:02d}_v{version:02d}.nc'
supported_tags = {'high': {'': fname1},
                  'low': {'': fname2}}
list_files = functools.partial(general.list_files,
                               supported_tags=supported_tags)

# Set the download routine
download_tags = {'low': {'': 'MGS_MAG_LOW'}, 'high': {'': 'MGS_MAG_HIGH'}}
download = functools.partial(cdaweb.cdas_download, supported_tags=download_tags)

# Set the list_remote_files routine
list_remote_files = functools.partial(cdaweb.cdas_list_remote_files,
                                      supported_tags=download_tags)

# Set the load routine


def load(fnames, tag='', inst_id=''):
    """Load MGS Mag data and meta data.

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

    Returns
    -------
    data : xr.Dataset
        An xarray Dataset with data and meta data

    """
    data = load_netcdf(fnames, epoch_name='time', epoch_unit='ms',
                       epoch_origin='unix', decode_times=False)

    # Time conversion may have an issue due to fractions of seconds
    if np.unique(data['time'].values).shape[0] < data['time'].values.shape[0]:
        new_time = [
            dt.datetime.fromtimestamp(int(utime), tz=dt.timezone.utc)
            + dt.timedelta(microseconds=int((utime - np.floor(utime))
                                            * 1.0e6))
            for utime in data['unix_time'].values]

        data['time'] = (('time'), [dt.datetime(
            ntime.year, ntime.month, ntime.day, ntime.hour, ntime.minute,
            ntime.second, ntime.microsecond) for ntime in new_time])

    return data
