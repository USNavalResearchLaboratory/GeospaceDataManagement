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
"""Supports IVM data from the F7/COSMIC2 satellite.

The Formosat-7 (F7)/Constellation Observing System for Meteorology, Ionosphere,
and Climate 2 (COSMIC2) is comprised of six satellites in LEO with GPS
receivers. The occultation of GPS signals by the atmosphere provides a
measurement of atmospheric parameters. Data downloaded from the COSMIC Data
Analaysis and Archival Center.

More info about the dataset can be found at https://doi.org/10.5065/t353-c093

Properties
----------
platform
    'cosmic2'
name
    'ivm'
tag
    None supported
inst_id
    ['e1', 'e2', 'e3', 'e4', 'e5', 'e6']


Warnings
--------
- Routine was not produced by COSMIC team


Notes
-----
Since all six spacecraft are stored in a single zip file at the server, users
need only invoke download for one of the spacecraft (i.e., 'e1'). All others
will be updated accordingly.


"""

import datetime as dt
import functools
import os

import GeospaceDataManagement as gdm
from GeospaceDataManagement.instruments.methods import general
from GeospaceDataManagement.instruments.sw_methods import cdaac

# ----------------------------------------------------------------------------
# Instrument attributes

platform = 'cosmic2'
name = 'ivm'

tags = {'': 'Ion Velocity Meter data'}

inst_ids = {inst_id: list(tags.keys()) for inst_id in ['e1', 'e2', 'e3', 'e4',
                                                       'e5', 'e6']}

# Because all data products are stored in one tar file, inst_id not used
directory_format = os.path.join('{platform}', '{name}', '{tag}')

# ----------------------------------------------------------------------------
# Instrument test attributes

_test_dates = {inst_id: {'': dt.datetime(2021, 1, 1)}
               for inst_id in inst_ids.keys()}
_clean_warn = {
    inst_id: {tag:
              {level: [(
                  'logger', 'WARN', general.clean_warnings[level].format(
                      platform=platform, name=name, tag=tag, inst_id=inst_id),
                  level)] for level in general.clean_warnings.keys()}
              for tag in inst_ids[inst_id]}
    for inst_id in inst_ids.keys()}

# ----------------------------------------------------------------------------
# Instrument methods


def init(self):
    """Initialize the Instrument object with instrument specific values."""
    ack = ' '.join(('FORMOSAT-7/COSMIC-2 is a partnership between the National',
                    'Space Organization in Taiwan and NOAA, the U.S. Air',
                    'Force, and the University Corporation for Atmospheric',
                    'Research (UCAR) in the United States.'))
    refs = ' '.join(('UCAR COSMIC Program, 2019: COSMIC-2 Data Products [Data',
                     'set]. UCAR/NCAR - COSMIC, Access date [insert date],'
                     'https://doi.org/10.5065/T353-C093'))
    self.acknowledgements = ack
    self.references = refs
    gdm.logger.info(ack)
    gdm.logger.info(''.join(('All spacecraft data stored in single tar file on',
                             ' the CDAAC website. GeospaceDataManagement will',
                             ' download all and update accordingly.')))

    return


# No cleaning, use standard warning function instead
clean = general.clean_warn


def load(fnames, tag='', inst_id=''):
    """Load COSMIC2 IVM data.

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

    Returns
    -------
    data : xr.Dataset
        An xarray Dataset with data prepared for the gdm.Instrument

    Examples
    --------
    ::

        inst = gdm.Instrument('cosmic2', 'ivm', inst_id='e1')
        inst.load(2020, 1)

    """
    # Call the NetCDF load routine
    data = gdm.utils.io.load_netcdf(fnames, epoch_name='time', epoch_unit='s',
                                    epoch_origin=dt.datetime(1980, 1, 6))

    return data


# Use the general gdm routine to list files.
fname = 'ivmL2m_C2{instid}.{{year:04d}}.{{day:03d}}.??_????.{{version:04d}}_nc'
supported_tags = {inst_id: {'': fname.format(instid=inst_id.upper())}
                  for inst_id in inst_ids.keys()}
list_files = functools.partial(general.list_files,
                               supported_tags=supported_tags)

# Use general CDAAC routine for downloading.
download_tags = {
    inst_id: {'': {
        'remote_dir': 'gnss-ro/cosmic2/rapid/level2/{year:4d}/{day:03d}/',
        'tar_name': 'ivmL2m_rapid_{year:4d}_{day:03d}.tar.gz',
        'fname': supported_tags[inst_id]['']}}
    for inst_id in inst_ids.keys()}
download = functools.partial(cdaac.download, supported_tags=download_tags)
