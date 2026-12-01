#!/usr/bin/env python
# Full license can be found in License.md
# Full author list can be found in CITATION.cff
#
# ----------------------------------------------------------------------------
# Original Authors: pysat development team, (c) 2020 pysat
#
# Modified 2026+
# This is a U.S. government work and not under copyright protection in the U.S.
#
# DISTRIBUTION STATEMENT A: Approved for public release. Distribution is
# unlimited.
# ----------------------------------------------------------------------------
"""Supports Kp index values.

Properties
----------
platform
    'sw'
name
    'kp'
tag
    - 'def' Definitive Kp data from GFZ
    - 'now' Nowcast Kp data from GFZ
    - 'prediction' Predictions from SWPC for the next 3 days
    - 'forecast' Forecast data from SWPC (next 3 days)
    - 'recent' The last 30 days of Kp data from SWPC
inst_id
    - ''

Notes
-----
Downloads data from ftp.gfz-potsdam.de or SWPC. These files also contain ap
data (with the GFZ data additionally containing Cp data), and so the additional
data files will be saved to the appropriate data directories to avoid multiple
downloads.

The historic definitive and nowcast Kp files are stored in yearly files, with
the current year being updated remotely on a regular basis.  If you are using
historic data for the current year, we recommend re-downloading it before
performing your data processing.

The forecast data is stored by generation date, where each file contains the
forecast for the next three days. Forecast data downloads are only supported
for the current day. When loading forecast data, the date specified with the
load command is the date the forecast was generated. The data loaded will span
three days. To always ensure you are loading the most recent data, load
the data with tomorrow's date.

Recent data is also stored by the generation date from the SWPC. Each file
contains 30 days of Kp measurements. The load date issued to
GeospaceDataManagement corresponds to the generation date.

Examples
--------
::

    kp = gdm.Instrument('sw', 'kp', tag='recent')
    kp.download()
    kp.load(date=kp.tomorrow())


Warnings
--------
The 'forecast', 'prediction', and 'recent' tags load Kp data for a specific
period of time. Loading multiple files, loading multiple days, the data padding
feature, and multi_file_day feature available from the pyast.Instrument object
is not appropriate for these tags data.

"""

import datetime as dt
import numpy as np

import GeospaceDataManagement as gdm
from GeospaceDataManagement.instruments import sw_methods

# ----------------------------------------------------------------------------
# Instrument attributes

platform = 'sw'
name = 'kp'
tags = {'def': 'Definitive Kp data from GFZ',
        'now': 'Nowcast Kp data from GFZ',
        'prediction': 'SWPC Predictions for the next three days',
        'forecast': 'SWPC Forecast data next (3 days)',
        'recent': 'SWPC provided Kp for past 30 days'}
inst_ids = {'': list(tags.keys())}

# Generate todays date to support loading forecast data
now = dt.datetime.now(tz=dt.timezone.utc)
today = dt.datetime(now.year, now.month, now.day)

# ----------------------------------------------------------------------------
# Instrument test attributes

# Set test dates
_test_dates = {'': {'def': dt.datetime(2009, 1, 1),
                    'now': dt.datetime(2020, 1, 1),
                    'forecast': today + dt.timedelta(days=1),
                    'prediction': today + dt.timedelta(days=1),
                    'recent': today}}

# Set the trigger for testing mock downloads
_test_mock_download = {inst_id: {tag: True for tag in tags.keys()}
                       for inst_id in inst_ids.keys()}

# ----------------------------------------------------------------------------
# Instrument methods

preprocess = sw_methods.general.preprocess_fill


def init(self):
    """Initialize the Instrument object with instrument specific values."""

    self.acknowledgements = sw_methods.kp_ap.acknowledgements(
        self.name, self.tag)
    self.references = sw_methods.kp_ap.references(self.name, self.tag)
    gdm.logger.info(self.acknowledgements)

    return


def clean(self):
    """Clean the Kp, not required for this index (empty function)."""

    return


# ----------------------------------------------------------------------------
# Instrument functions


def load(fnames, tag='', inst_id=''):
    """Load Kp index files.

    Parameters
    ----------
    fnames : pandas.Series
        Series of filenames
    tag : str
        Instrument tag (default='')
    inst_id : str
        Instrument ID, not used. (default='')

    Returns
    -------
    result : pandas.DataFrame
        Object containing satellite data

    Notes
    -----
    Called by GeospaceDataManagement. Not intended for direct use by user.

    """
    if tag in ['def', 'now']:
        # Load the definitive or nowcast data. The Kp data stored in yearly
        # files, and we need to return data daily.  The daily date is
        # attached to filename.  Parse off the last date, load month of data,
        # and downselect to the desired day
        result = sw_methods.gfz.load_def_now(fnames)
        fill_val = np.nan
    else:
        # Load the prediction, forecast or recent data
        result = gdm.instruments.methods.general.load_csv_data(
            fnames, read_csv_kwargs={'parse_dates': True, 'index_col': 0})
        fill_val = -1

    # Recast the data
    result = result.to_xarray()

    # Initalize the meta data
    if tag in ['forecast', 'recent', 'prediction']:
        for kk in result.keys():
            result[kk].attrs.update(sw_methods.kp_ap.get_kp_metadata(fill_val))
    else:
        for kk in result.keys():
            if kk.find('Kp') >= 0:
                result[kk].attrs.update(sw_methods.kp_ap.get_kp_metadata(
                    fill_val))
            elif kk.find('Bartels') >= 0:
                result[kk].attrs.update(
                    sw_methods.kp_ap.get_bartel_metadata(kk))

    return result


def list_files(tag='', inst_id='', data_path='', format_str=None):
    """List local files for the requested Instrument tag.

    Parameters
    ----------
    tag : str
        Instrument tag, accepts any value from `tags`. (default='')
    inst_id : str
        Instrument ID, not used. (default='')
    data_path : str
        Path to data directory. (default='')
    format_str : str or NoneType
        User specified file format.  If None is specified, the default
        formats associated with the supplied tags are used. (default=None)

    Returns
    -------
    files : gdm._files.Files
        A class containing the verified available files

    Notes
    -----
    Called by GeospaceDataManagement. Not intended for direct use by user.

    """
    if tag in ['def', 'now']:
        files = sw_methods.gfz.kp_ap_cp_list_files(name, tag, inst_id,
                                                   data_path,
                                                   format_str=format_str)
    else:
        files = sw_methods.swpc.list_files(name, tag, inst_id, data_path,
                                           format_str=format_str)

    return files


def download(date_array, tag, inst_id, data_path, mock_download_dir=None,
             verify=True):
    """Download the Kp index data from the appropriate repository.

    Parameters
    ----------
    date_array : array-like or pandas.DatetimeIndex
        Array-like or index of datetimes to be downloaded.
    tag : str
        Denotes type of file to load.
    inst_id : str
        Specifies the instrument identification, not used.
    data_path : str
        Path to data directory.
    mock_download_dir : str or NoneType
        Local directory with downloaded files or None. If not None, will
        process any files with the correct name and date as if they were
        downloaded (default=None)
    verify : bool
        If True, uses certificate verification; if False will not do so. Only
        used for 'def' and 'now' tags (default=True)

    Raises
    ------
    IOError
        If an unknown mock download directory is supplied or there is a problem
        downloading the data.

    Notes
    -----
    Called by GeospaceDataManagement. Not intended for direct use by user.

    Warnings
    --------
    Only able to download current forecast data, not archived forecasts.

    """

    # Download standard Kp data
    if tag in ['def', 'now']:
        sw_methods.gfz.kp_ap_cp_download(platform, name, date_array, tag,
                                         inst_id, data_path, mock_download_dir,
                                         verify=verify)
    elif tag == 'forecast':
        sw_methods.swpc.geomag_forecast_download(name, date_array, data_path,
                                                 mock_download_dir)
    elif tag == 'recent':
        sw_methods.swpc.kp_ap_recent_download(name, date_array, data_path,
                                              mock_download_dir)
    elif tag == 'prediction':
        sw_methods.swpc.solar_geomag_predictions_download(
            name, date_array, data_path, mock_download_dir)

    return
