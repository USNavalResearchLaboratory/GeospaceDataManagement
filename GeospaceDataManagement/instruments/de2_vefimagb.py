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
"""Module for the NASA DE2 VEFI instrument.

From CDAWeb (adpated):
This directory gathers data for the VEFI and Magnetometer instruments that flew
on the DE 2 spacecraft which was launched on 3 August 1981 into an elliptical
orbit with an altitude range of 300 km to 1000 km and re-entered the atmosphere
on 19 February 1983.


References
----------
Maynard, N. C., E. A. Bielecki, H. G. Burdick, Instrumentation for vector
electric field measurements from DE-B, Space Sci. Instrum., 5, 523, 1981.

Properties
----------
platform
    'de2'
name
    'vefimagb'
tag
    'e', 'b'
inst_id
    none supported

Notes
-----
Electric and Magnetic fields have the same cadence, but different time indices.
Currently loads one index per instrument. Files kept in the same directory to
prevent duplication of downloads.

Examples
--------
::

    import datetime as dt
    import GeospaceDataManagement as gdm

    # Set electric field instrument
    vefi = gdm.Instrument(platform='de2', name='vefimagb', tag='e')
    vefi.download(dt.datetime(1983, 1, 1))

    # Set magnetic field instrument
    mag = gdm.Instrument(platform='de2', name='vefimagb', tag='b')

    # Both instruments can be loaded from the same download
    vefi.load(1983, 1)
    mag.load(1983, 1)


"""

import datetime as dt
import functools
import os

from GeospaceDataManagement.instruments.methods import general
from GeospaceDataManagement.instruments.nasa_methods import cdaweb
from GeospaceDataManagement.instruments.nasa_methods import de2
from GeospaceDataManagement.instruments.nasa_methods import general as nasa_gen

# ----------------------------------------------------------------------------
# Instrument attributes

platform = 'de2'
name = 'vefimagb'
tags = {'e': '62 ms cadence Electric Field data',
        'b': '62 ms cadence Magnetometer data'}
inst_ids = {'': [tag for tag in tags.keys()]}

# Because both data products are stored in one file, tag not used
directory_format = os.path.join('{platform}', '{name}', '{inst_id}')

# ----------------------------------------------------------------------------
# Instrument test attributes

_test_dates = {'': {tag: dt.datetime(1983, 1, 1) for tag in tags.keys()}}
_clean_warn = {
    inst_id: {tag:
              {level: [(
                  'logger', 'WARN', general.clean_warnings[level].format(
                      platform=platform, name=name, tag=tag, inst_id=inst_id),
                  level)] for level in general.clean_warnings.keys()}
              for tag in inst_ids[inst_id]} for inst_id in inst_ids.keys()}

# ----------------------------------------------------------------------------
# Instrument methods

# Use standard init routine
init = functools.partial(nasa_gen.init, module=de2, name='vefi')

# No cleaning, use standard warning function instead
clean = general.clean_warn

# ----------------------------------------------------------------------------
# Instrument functions
#
# Use the default methods

# Set the list_files routine
datestr = '{year:04d}{month:02d}{day:02d}_v{version:02d}'
fname = 'de2_62ms_vefimagb_{datestr:s}.cdf'
supported_tags = {'': {tag: fname.format(datestr=datestr)
                       for tag in tags.keys()}}
list_files = functools.partial(general.list_files,
                               supported_tags=supported_tags)


# Set the load routine
def load(fnames, tag='', inst_id='', **kwargs):
    """Load DE2 VEFI MAG B-field data.

    Parameters
    ----------
    fnames : array-like
        Iterable of filename strings, full path, to data files to be loaded.
    tag : str
        Tag name used to identify particular data set to be loaded.
        (default='')
    inst_id : str
        Instrument ID used to identify particular data set to be loaded.
        (default='')
    kwargs : dict
        Additional kwargs that may be supplied to the instrument during the
        course of unit tests. Not implemented for this instrument.

    Returns
    -------
    data : xr.Dataset
        A pandas DataFrame with data prepared for the Instrument.

    Notes
    -----
    Several variables relating to time stored in different formats are dropped.
    These are redundant and complicate the load procedure.

    """

    # Select which epoch to use, drop the rest.
    if tag == 'b':
        epoch_name = 'mtimeEpoch'
        drop_dims = 'vtimeEpoch'
    elif tag == 'e':
        epoch_name = 'vtimeEpoch'
        drop_dims = 'mtimeEpoch'

    # Load and drop appropriate data.
    data = cdaweb.load_xarray(fnames, tag=tag, inst_id=inst_id,
                              epoch_name=epoch_name, drop_dims=drop_dims)

    # Ensure all times are unique
    general.distinguish_duplicate_times(data, time_inc_unit="us")

    return data


# Set the download routine
download_tags = {'': {'e': 'DE2_62MS_VEFIMAGB', 'b': 'DE2_62MS_VEFIMAGB'}}
download = functools.partial(cdaweb.cdas_download, supported_tags=download_tags)

# Set the list_remote_files routine
list_remote_files = functools.partial(cdaweb.cdas_list_remote_files,
                                      supported_tags=download_tags)
