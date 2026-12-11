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
"""The REACH dosimeter instrument at NASA.

Supports the dosimeter instrument on the Responsive Environmental Assessment
Commercially Hosted (REACH) mission.

The Responsive Environmental Assessment Commercially Hosted (REACH)
constellation is collection of 32 small sensors hosted on six orbital planes of
the Iridium-Next space vehicles in Low Earth Orbit. Each sensor contains two
micro-dosimeters sensitive to the passage of charged particles from the Earth's
radiation belts. There are six distinct dosimeter types spread among the 64
individual sensors, which are unique in shielding and electronic threshold.
When taken together, this effectively enables a high time-cadence measurement
of protons and electrons in six integral energy channels over the entire globe.

Properties
----------
platform
    'reach'
name
    'dosimeter'
tag
    None Supported
inst_id
    '101', '102', '105', '108', '113', '114', '115', '116', '133', '134', '135',
    '136', '137', '138', '139', '140', '148', '149', '162', '163', '164', '165',
    '166', '169', '170', '171', '172', '173', '175', '176', '180', '181'

"""

import datetime as dt
import functools

from GeospaceDataManagement.instruments.methods import general
from GeospaceDataManagement.instruments.nasa_methods import cdaweb
from GeospaceDataManagement.instruments.nasa_methods import general as nasa_gen
from GeospaceDataManagement.instruments.nasa_methods import reach
from GeospaceDataManagement.utils.io import load_netcdf

# ----------------------------------------------------------------------------
# Instrument attributes

platform = 'reach'
name = 'dosimeter'
tags = {'': 'Dosimeter data from the REACH mission'}
iids = ['101', '102', '105', '108', '113', '114', '115', '116', '133', '134',
        '135', '136', '137', '138', '139', '140', '148', '149', '162', '163',
        '164', '165', '166', '169', '170', '171', '172', '173', '175', '176',
        '180', '181']
inst_ids = {iid: [tag for tag in tags.keys()] for iid in iids}

# ----------------------------------------------------------------------------
# Instrument test attributes

_test_dates = {iid: {tag: dt.datetime(2019, 12, 1) for tag in tags.keys()}
               for iid in inst_ids.keys()}

# ----------------------------------------------------------------------------
# Instrument methods
# Use standard init routine
init = functools.partial(nasa_gen.init, module=reach, name=name)

# Use default clean
clean = nasa_gen.clean


def preprocess(self):
    """Update acknowledgement with info from file."""

    self.acknowledgements = self.data.attrs['Acknowledgement']

    return
# ----------------------------------------------------------------------------
# Instrument functions


# Set the list_files routine
datestr = '{year:04d}{month:02d}{day:02d}'
fname = 'reach-vid-{inst_id}_dosimeter-l1c_{datestr}_v{{version:01d}}.nc'
supported_tags = {iid: {'': fname.format(inst_id=iid, datestr=datestr)}
                  for iid in inst_ids.keys()}
list_files = functools.partial(general.list_files,
                               supported_tags=supported_tags)


# Support download routine
download_tags = {iid: {'': 'REACH-VID-{iid}_DOSIMETER-L1C'.format(iid=iid)}
                 for iid in inst_ids.keys()}
download = functools.partial(cdaweb.cdas_download, supported_tags=download_tags)

# Support listing files currently on CDAWeb
list_remote_files = functools.partial(cdaweb.cdas_list_remote_files,
                                      supported_tags=download_tags)

# Define the loading routine


def load(fnames, tag='', inst_id=''):
    """Load REACH Dosimeter data and meta data.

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
    data = load_netcdf(fnames, epoch_name='Epoch', decode_times=False)

    return data
