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
"""Supports ACE Magnetometer data.

Properties
----------
platform
    'ace' Advanced Composition Explorer
name
    'mag' Magnetometer
tag
    - 'realtime' Real-time data from the Space Weather Prediction Center (SWPC)
    - 'historic' Historic data from the SWPC
    - 'base' ACE/SWEPAM Solar Wind Experiment Base Data at NASA SPDF
    - 'key' ACE/SWEPAM Solar Wind Experiment Key Parameters at NASA SPDF
inst_id
    - '', '1sec', '16sec', '4min', '5min', or '1hr'

References
----------
- Stone, E., Frandsen, A., Mewaldt, R. et al. The Advanced Composition Explorer.
  Space Science Reviews 86, 1–22 (1998). https://doi.org/10.1023/A:1005082526237
- Smith, C., L'Heureux, J., Ness, N. et al. The ACE Magnetic Fields Experiment.
  Space Science Reviews 86, 613–632 (1998).
  https://doi.org/10.1023/A:1005092216668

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

    mag = gdm.Instrument('ace', 'mag', tag='realtime')
    mag.download(start=mag.today())
    mag.load(date=mag.today())



Warnings
--------
The 'realtime' data contains a changing period of time. Loading multiple files,
loading multiple days, the data padding feature, and multi_file_day feature
available from the Instrument object is not appropriate for 'realtime' data.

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
name = 'mag'
tags = {'realtime': 'Real-time data from the SWPC',
        'historic': ' Historic data from the SWPC',
        'base': 'ACE/SWEPAM Solar Wind Experiment Base Data',
        'key': 'ACE/SWEPAM Solar Wind Experiment Key Parameters'}
inst_ids = {'': ['realtime', 'historic'], '1sec': ['base'],
            '16sec': ['base', 'key'], '4min': ['base'], '5min': ['key'],
            '1hr': ['base', 'key']}

# Define today's date
now = dt.datetime.now(tz=dt.timezone.utc)

# ----------------------------------------------------------------------------
# Instrument test attributes

# Set test dates (first level: inst_id, second level: tag)
_test_dates = {
    '': {'realtime': dt.datetime(now.year, now.month, now.day),
         'historic': dt.datetime(2009, 1, 1)},
    '1sec': {tag: dt.datetime(2022, 1, 1) for tag in inst_ids['1sec']},
    '16sec': {tag: dt.datetime(2022, 1, 1) for tag in inst_ids['16sec']},
    '4min': {tag: dt.datetime(2022, 1, 1) for tag in inst_ids['4min']},
    '5min': {tag: dt.datetime(2022, 1, 1) for tag in inst_ids['5min']},
    '1hr': {tag: dt.datetime(2022, 1, 1) for tag in inst_ids['1hr']}}

# Set the trigger for testing mock downloads
_test_download = {
    '': {tag: False if nasa else True for tag in inst_ids['']},
    '1sec': {tag: True if nasa else False for tag in inst_ids['1sec']},
    '16sec': {tag: True if nasa else False for tag in inst_ids['16sec']},
    '4min': {tag: True if nasa else False for tag in inst_ids['4min']},
    '5min': {tag: True if nasa else False for tag in inst_ids['5min']},
    '1hr': {tag: True if nasa else False for tag in inst_ids['1hr']}}
_test_mock_download = {
    '': {tag: False if nasa else True for tag in inst_ids['']},
    '1sec': {tag: False for tag in inst_ids['1sec']},
    '16sec': {tag: False for tag in inst_ids['16sec']},
    '4min': {tag: False for tag in inst_ids['4min']},
    '5min': {tag: False for tag in inst_ids['5min']},
    '1hr': {tag: False for tag in inst_ids['1hr']}}

# Set clean warning tests
if not nasa:
    _clean_warn = {'': {tag: sw_ace.clean_warn for tag in inst_ids['']}}

# ----------------------------------------------------------------------------
# Instrument methods


def preprocess(self):
    """Preprocess the SWPC and NASA data."""
    if self.inst_id == '':
        sw_general.preprocess_fill(self)
    else:
        for var in self.variables:
            for meta_label in self.data[var].attrs.keys():
                if hasattr(self.data[var].attrs[meta_label], 'shape'):
                    if meta_label.lower().find('min') > 0:
                        self.data[var].attrs[meta_label] = np.nanmin(
                            self.data[var].attrs[meta_label])
                    else:
                        self.data[var].attrs[meta_label] = np.nanmax(
                            self.data[var].attrs[meta_label])

        for meta_label in self.data.attrs.keys():
            # Ensure it is list-like
            str_list = gdm.utils.listify(self.data.attrs[meta_label])

            # Combine the lists of strings
            self.data.attrs[meta_label] = " ".join(str_list)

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
    if self.inst_id == '':
        # Perform the standard ACE cleaning
        max_status = sw_ace.clean(self)

        # Replace bad values with NaN and remove times with no valid data
        self.data = self.data.where(self.data['status'] <= max_status,
                                    drop=True)
    elif nasa:
        nasa_gen.clean(self)
    else:
        gdm.logger.warning("Cannot clean: missing NASA dependencies")

    return


# ----------------------------------------------------------------------------
# Instrument functions

download_tags = {'1sec': {'base': 'AC_H3_MFI'},
                 '16sec': {'base': 'AC_H0_MFI', 'key': 'AC_K1_MFI'},
                 '4min': {'base': 'AC_H1_MFI'},
                 '5min': {'key': 'AC_K0_MFI'},
                 '1hr': {'base': 'AC_H2_MFI', 'key': 'AC_K2_MFI'}}


def download(date_array, tag, inst_id, data_path, mock_download_dir=None):
    """Download the ACE MAG from the appropriate repository.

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
    """List ACE MAG data files.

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
        strid = {'1sec': {'base': 'h3'}, '16sec': {'base': 'h0', 'key': 'k1'},
                 '4min': {'base': 'h1'}, '5min': {'key': 'k0'},
                 '1hr': {'base': 'h2', 'key': 'k2'}}
        fname = ''.join(('ac_{sid:s}_mfi_{{year:4d}}{{month:02d}}{{day:02d}}_',
                         'v{{version:02d}}.cdf'))
        supported_tags = {inst_id: {tag: fname.format(sid=strid[inst_id][tag])}}

        out_files = general.list_files(tag=tag, inst_id=inst_id,
                                       data_path=data_path,
                                       format_str=format_str,
                                       supported_tags=supported_tags)

    return out_files


def load(fnames, tag='', inst_id='', **kwargs):
    """Load the ACE MAG data.

    Parameters
    ----------
    fnames : array-like
        Series, list, or array of filenames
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
    gdm.instruments.methods.general.load_csv_data

    """
    if inst_id == '':
        # Save each file to the output DataFrame
        data = general.load_csv_data(fnames, read_csv_kwargs={
            'index_col': 0, 'parse_dates': True}).to_xarray()

        # Assign the meta data
        meta, status_desc = sw_ace.common_metadata()

        meta['status'] = {'units': '', 'name': 'Status',
                          'notes': '', 'desc': status_desc,
                          'fill_val': np.nan, 'min_val': 0, 'max_val': 9}
        meta['bx_gsm'] = {'units': 'nT', 'name': 'Bx GSM', 'max_val': np.inf,
                          'notes': '', 'desc': '1-min averaged IMF Bx',
                          'fill_val': -999.9, 'min_val': -np.inf}
        meta['by_gsm'] = {'units': 'nT', 'name': 'By GSM', 'max_val': np.inf,
                          'notes': '', 'desc': '1-min averaged IMF By',
                          'fill_val': -999.9, 'min_val': -np.inf}
        meta['bz_gsm'] = {'units': 'nT', 'notes': '', 'name': 'Bz GSM',
                          'desc': '1-min averaged IMF Bz', 'fill_val': -999.9,
                          'min_val': -np.inf, 'max_val': np.inf}
        meta['bt_gsm'] = {'units': 'nT', 'name': 'Bt GSM', 'notes': '',
                          'desc': '1-min averaged IMF Bt', 'fill_val': -999.9,
                          'min_val': -np.inf, 'max_val': np.inf}
        meta['lat_gsm'] = {'units': 'degrees', 'name': 'GSM Lat',
                           'notes': '', 'desc': 'GSM Latitude',
                           'fill_val': -999.9, 'min_val': -90.0,
                           'max_val': 90.0}
        meta['lon_gsm'] = {'units': 'degrees', 'name': 'GSM Lon', 'notes': '',
                           'desc': 'GSM Longitude', 'fill_val': -999.9,
                           'min_val': 0.0, 'max_val': 360.0}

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
