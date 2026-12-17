#!/usr/bin/env python
# Full license can be found in License.md
# Full author list can be found in CITATION.cff
#
# ----------------------------------------------------------------------------
# Original Authors: pysat development team, (c) 2020 and 2023 pysat
#
# Modified 2026+
# This is a U.S. government work and not under copyright protection in the U.S.
#
# DISTRIBUTION STATEMENT A: Approved for public release. Distribution is
# unlimited.
# ----------------------------------------------------------------------------
"""Supports ACE Solar Isotope Spectrometer data.

Properties
----------
platform
    'ace' Advanced Composition Explorer
name
    'sis' Solar Isotope Spectrometer
tag
    - 'realtime' Real-time data from the Space Weather Prediction Center (SWPC)
    - 'historic' Historic data from the SWPC
    - 'base' ACE/SWEPAM Solar Wind Experiment Base Data at NASA SPDF
    - 'key' ACE/SWEPAM Solar Wind Experiment Key Parameters at NASA SPDF
inst_id
    - '', '256sec', or '1hr'

References
----------
- Stone, E., Frandsen, A., Mewaldt, R. et al. The Advanced Composition Explorer.
  Space Science Reviews 86, 1–22 (1998). https://doi.org/10.1023/A:1005082526237
- Stone, E., Cohen, C., Cook, W. et al. The Solar Isotope Spectrometer for the
  Advanced Composition Explorer. Space Science Reviews 86, 357–408 (1998).
  https://doi.org/10.1023/A:1005027929871

Notes
-----
Release notes are located in: https://cdaweb.gsfc.nasa.gov/pub/data/ace/

Examples
--------
The real-time data is stored by generation date, where each file contains the
data for the current day.  If you leave download dates empty, though, it will
grab today's file three times and assign dates from yesterday, today, and
tomorrow.
::

    sis = gdm.Instrument('ace', 'sis', tag='realtime')
    sis.download(start=sis.today())
    sis.load(date=sis.today())

Warnings
--------
The 'realtime' data contains a changing period of time. Loading multiple files,
loading multiple days, the data padding feature, and multi_file_day feature
available from the pyast.Instrument object is not appropriate for 'realtime'
data.

"""

import datetime as dt
import numpy as np
import xarray as xr

import GeospaceDataManagement as gdm
from GeospaceDataManagement.instruments.methods import general
from GeospaceDataManagement.instruments.sw_methods import ace as sw_ace
from GeospaceDataManagement.instruments.sw_methods import general as sw_general

try:
    from GeospaceDataManagement.instruments.nasa_methods import ace as nasa_ace
    from GeospaceDataManagement.instruments.nasa_methods import cdaweb
    from GeospaceDataManagement.instruments.nasa_methods import nasa_gen
    nasa = True
except ImportError:
    nasa = False

# ----------------------------------------------------------------------------
# Instrument attributes

platform = 'ace'
name = 'sis'
tags = {'realtime': 'Real-time data from the SWPC',
        'historic': ' Historic data from the SWPC',
        'base': 'ACE/SIS Solar Isotope Spectrometer Base Data',
        'key': 'ACE/SIS Solar Isotope Spectrometer Key Parameters'}
inst_ids = {'': ['realtime', 'historic'], '256sec': ['base'],
            '1hr': ['base', 'key']}

# Define today's date
now = dt.datetime.now(tz=dt.timezone.utc)

# ----------------------------------------------------------------------------
# Instrument test attributes

# Set test dates (first level: inst_id, second level: tag)
_test_dates = {'': {'realtime': dt.datetime(now.year, now.month, now.day),
                    'historic': dt.datetime(2009, 1, 1)},
               '256sec': {tag: dt.datetime(2022, 1, 1)
                          for tag in inst_ids['256sec']},
               '1hr': {tag: dt.datetime(2022, 1, 1) for tag in inst_ids['1hr']}}

# Set the trigger for testing mock downloads
_test_download = {
    '': {tag: False if nasa else True for tag in tags.keys()},
    '256sec': {tag: True if nasa else False for tag in inst_ids['256sec']},
    '1hr': {tag: True if nasa else False for tag in inst_ids['1hr']}}
_test_mock_download = {
    '': {tag: False if nasa else True for tag in tags.keys()},
    '256sec': {tag: False for tag in inst_ids['256sec']},
    '1hr': {tag: False for tag in inst_ids['1hr']}}

# Set clean warning tests
if not nasa:
    _clean_warn = {'': {tag: sw_ace.clean_warn for tag in inst_ids['']}}

# ----------------------------------------------------------------------------
# Instrument methods


def preprocess(self):
    """Preprocess the SWPC data, only."""
    if self.inst_id == '':
        sw_general.preprocess_fill(self)

    return


def init(self):
    """Initialize the Instrument object with instrument specific values."""

    # Set the appropraite acknowledgements and references
    self.references = '\n'.join((sw_ace.refs['mission'],
                                 sw_ace.refs[self.name]))

    if self.inst_id == '':
        self.acknowledgements = sw_ace.ackn_str
    elif nasa:
        self.acknowledgements = nasa_ace.ackn_str
    else:
        self.acknowledgements = "Please see NASA for ACE acknowledgements"

    gdm.logger.info(self.acknowledgements)

    return


def clean(self):
    """Clean real-time ACE data using the status flag.

    Notes
    -----
    Supports 'clean' and 'dirty'.  Replaces all fill values with NaN.
    Clean - status flag of zero (nominal data)
    Dirty - status flag < 9 (accepts bad data record, removes no data record)

    """
    # Perform the standard ACE cleaning
    if self.inst_id == '':
        max_status = sw_ace.clean(self)

        # Evaluate the different proton fluxes. Replace bad values with NaN and
        # times with no valid data
        self.data['int_pflux_10MeV'] = self.data['int_pflux_10MeV'].where(
            (self.data['status_10'] <= max_status), other=np.nan)
        self.data['int_pflux_30MeV'] = self.data['int_pflux_30MeV'].where(
            (self.data['status_30'] <= max_status), other=np.nan)

        eval_cols = ['int_pflux_10MeV', 'int_pflux_30MeV']

        # Remove lines without any good data
        good_sum = np.isfinite([self.data[ecol].values
                                for ecol in eval_cols]).sum(axis=0)
        if 0 in good_sum:
            self.data = self.data.where(self.data['Epoch'][good_sum != 0],
                                        drop=True)
    elif nasa:
        nasa_gen.clean(self)
    else:
        gdm.logger.warning("Cannot clean: missing NASA dependencies")

    return


# ----------------------------------------------------------------------------
# Instrument functions

download_tags = {'256sec': {'base': 'AC_H1_SIS'},
                 '1hr': {'base': 'AC_H2_SIS', 'key': 'AC_K0_SIS'}}


def download(date_array, tag, inst_id, data_path, mock_download_dir=None):
    """Download the ACE SIS data from the appropriate repository.

    Parameters
    ----------
    date_array : array-like or pandas.DatetimeIndex
        Array-like or index of datetimes to be downloaded.
    tag : str
        Denotes type of file to load.
    inst_id : str
        Specifies the instrument identification.
    data_path : str
        Path to data directory.
    mock_download_dir : str or NoneType
        Local directory with downloaded files or None. If not None, will
        process any files with the correct name and date as if they were
        downloaded. (default=None)

    Warnings
    --------
    Only able to download current SWPC data, not archived forecasts.

    """
    if inst_id == '':
        sw_ace.download(date_array, name, tag=tag, inst_id=inst_id,
                        data_path=data_path, now=now,
                        mock_download_dir=mock_download_dir)
    elif nasa:
        cdaweb.cdas_download(date_array, data_path, tag=tag, inst_id=inst_id,
                             mock_download_dir=mock_download_dir,
                             supported_tags=download_tags)
    else:
        gdm.logger.warning('unable to download without NASA dependencies')

    return


def list_files(tag='', inst_id='', data_path='', format_str=None):
    """List ACE SIS data files.

    Parameters
    ----------
    tag : str
        Instrument tag, accepts any value from `tags`. (default='')
    inst_id : str
        Instrument ID. (default='')
    data_path : str
        Path to data directory. (default='')
    format_str : str or NoneType
        User specified file format.  If None is specified, the default
        formats associated with the supplied tags are used. (default=None)

    Returns
    -------
    out_files : gdm._files.Files
        A class containing the verified available files

    """
    if inst_id == '':
        out_files = sw_ace.list_files(name, tag=tag, inst_id=inst_id,
                                      data_path=data_path,
                                      format_str=format_str)
    else:
        strid = {'256sec': {'base': 'h1'}, '1hr': {'base': 'h2', 'key': 'k0'}}
        fname = ''.join(('ac_{sid:s}_sis_{{year:4d}}{{month:02d}}{{day:02d}}_',
                         'v{{version:02d}}.cdf'))
        supported_tags = {inst_id: {tag: fname.format(sid=strid[inst_id][tag])}}

        out_files = general.list_files(tag=tag, inst_id=inst_id,
                                       data_path=data_path,
                                       format_str=format_str,
                                       supported_tags=supported_tags)

    return out_files


def load(fnames, tag='', inst_id='', **kwargs):
    """Load the ACE SIS data.

    Parameters
    ----------
    fnames : array-like
        Series, list, or array of filenames.
    tag : str
        Instrument tag. (default='')
    inst_id : str
        ACE instrument ID. (default='')
    **kwargs
        Optional keyword arguments, passed through to the NASA ACE load function

    Returns
    -------
    data : xr.Dataset
        Object containing instrument data

    See Also
    --------
    GeospaceDataManagement.instruments.methods.general.load_csv_data

    """
    if inst_id == '':
        # Save each file to the output DataFrame
        data = general.load_csv_data(fnames, read_csv_kwargs={
            'index_col': 0, 'parse_dates': True}).to_xarray()

        # Assign the meta data
        meta, status_desc = sw_ace.common_metadata()
        flux_name = 'Integral Proton Flux'

        meta['status_10'] = {'units': '', 'notes': '',
                             'name': ''.join([flux_name, ' > 10 MeV Status']),
                             'desc': status_desc, 'fill_val': np.nan,
                             'min_val': 0, 'max_val': 9}
        meta['status_30'] = {'units': '', 'notes': '',
                             'name': ''.join([flux_name, ' > 30 MeV Status']),
                             'desc': status_desc, 'fill_val': np.nan,
                             'min_val': 0, 'max_val': 9}
        meta['int_pflux_10MeV'] = {'units': 'p/cs2-sec-ster', 'notes': '',
                                   'name': ''.join([flux_name, ' > 10 MeV']),
                                   'desc': ''.join(['5-min averaged ',
                                                    flux_name, ' > 10 MeV']),
                                   'fill_val': -1.0e5, 'min_val': -np.inf,
                                   'max_val': np.inf}
        meta['int_pflux_30MeV'] = {'units': 'p/cs2-sec-ster', 'notes': '',
                                   'name': ''.join([flux_name, ' > 30 MeV']),
                                   'desc': ''.join(['5-min averaged ',
                                                    flux_name, ' > 30 MeV']),
                                   'fill_val': -1.0e5, 'min_val': -np.inf,
                                   'max_val': np.inf}

        # Add the meta data
        for dvar in data.data_vars.keys():
            if dvar in meta.keys():
                data[dvar].attrs.update(meta[dvar])
    elif nasa:
        data = nasa_ace.load(fnames, tag=tag, inst_id=inst_id, **kwargs)
    else:
        data = xr.Dataset(None)
        gdm.logger.warning('unable to load without NASA dependencies')

    return data


def list_remote_files(tag, inst_id, start=None, stop=None):
    """Return a Pandas Series of every file for chosen remote data.

    Parameters
    ----------
    tag : str
        Denotes type of file to load.
    inst_id : str
        Specifies the instrument ID.
    start : dt.datetime or NoneType
        Starting time for file list. A None value will start with the first
        file found. (default=None)
    stop : dt.datetime or NoneType
        Ending time for the file list.  A None value will stop with the last
        file found.(default=None)

    Returns
    -------
    file_list : list
        A list containing the verified available files

    Notes
    -----
    Only works for NASA data

    """
    if inst_id == "":
        gdm.warning("No remote listing ability for SWPC")
        file_list = []
    elif nasa:
        file_list = cdaweb.cdas_list_remote_files(
            tag=tag, inst_id=inst_id, start=start, stop=stop,
            supported_tags=download_tags)
    else:
        gdm.warning("Unable to list CDAWeb ACE files without NASA dependencies")
        file_list = []

    return file_list
