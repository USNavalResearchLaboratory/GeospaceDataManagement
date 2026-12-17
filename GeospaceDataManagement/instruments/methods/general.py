#!/usr/bin/env python
# Full license can be found in License.md
# Full author list can be found in CITATION.cff
#
# ----------------------------------------------------------------------------
# Original Authors: pysat development team (c) 2016, Russell Stoneback
# Original Authors: pysat development team, (c) 2020 pysat
#
# Modified 2026+
# This is a U.S. government work and not under copyright protection in the U.S.
#
# DISTRIBUTION STATEMENT A: Approved for public release. Distribution is
# unlimited.
# ----------------------------------------------------------------------------
# -*- coding: utf-8 -*-
"""Provides generalized routines for integrating instruments."""

import datetime as dt
import numpy as np
import os
import pandas as pds
import shutil
import zipfile

import GeospaceDataManagement as gdm


# Define standard clean warnings
clean_warnings = {level: ''.join(['No cleaning routines available for ',
                                  '{platform:s} {name:s} with tag {tag:s} and',
                                  ' inst_id {inst_id:s} for level ', level])
                  for level in ['clean', 'dusty', 'dirty']}


def is_daily_file_cadence(file_cadence):
    """Evaluate file cadence to see if it is daily or greater than daily.

    Parameters
    ----------
    file_cadence : dt.timedelta or pds.DateOffset
        GeospaceDataManagement assumes a daily file cadence, but some instrument
        data file contain longer periods of time.  This parameter allows the
        specification of regular file cadences greater than or equal to a day
        (e.g., weekly, monthly, or yearly). (default=dt.timedelta(days=1))

    Returns
    -------
    is_daily : bool
        True if the cadence is daily or less, False if the cadence is greater
        than daily

    """
    is_daily = True

    if hasattr(file_cadence, 'days'):
        if file_cadence.days > 1:
            is_daily = False
    else:
        if not (hasattr(file_cadence, 'microseconds')
                or hasattr(file_cadence, 'seconds')
                or hasattr(file_cadence, 'minutes')
                or hasattr(file_cadence, 'hours')):
            is_daily = False

    return is_daily


def list_files(tag='', inst_id='', data_path='', format_str=None,
               supported_tags=None, file_cadence=dt.timedelta(days=1),
               two_digit_year_break=None, delimiter=None):
    """Return a Pandas Series of every file for chosen Instrument data.

    Parameters
    ----------
    tag : str
        Tag name used to identify particular data set to be loaded.
        This input is nominally provided by GeospaceDataMangement. (default='')
    inst_id : str
        Instrument ID used to identify particular data set to be loaded.
        This input is nominally provided by GeospaceDataMangement. (default='')
    data_path : str
        Path to data directory. This input is nominally provided by
        GeospaceDataMangement. (default='')
    format_str : string or NoneType
        User specified file format.  If None is specified, the default
        formats associated with the supplied tags are used. See `Files.from_os`
        `format_str` kwarg for more details. (default=None)
    supported_tags : dict or NoneType
        Keys are `inst_id`, each containing a dict keyed by `tag`
        where the values are file format template strings. (default=None)
    file_cadence : dt.timedelta or pds.DateOffset
        GeospaceDataMangement assumes a daily file cadence, but some instrument
        data file contain longer periods of time.  This parameter allows the
        specification of regular file cadences greater than or equal to a day
        (e.g., weekly, monthly, or yearly). (default=dt.timedelta(days=1))
    two_digit_year_break : int or NoneType
        If filenames only store two digits for the year, then '1900' will be
        added for years >= two_digit_year_break and '2000' will be added for
        years < two_digit_year_break. If None, then four-digit years are
        assumed. (default=None)
    delimiter : str or NoneType
        Delimiter string upon which files will be split (e.g., '.'). If None,
        filenames will be parsed presuming a fixed width format. (default=None)

    Returns
    -------
    out : GeospaceDataManagement._files.Files
        A class containing the verified available files

    See Also
    --------
    GeospaceDataMangement.Files.from_os

    Notes
    -----
    This routine provides a standard interface for instrument modules, and
    is intended to be invoked by GeospaceDataManagement rather than the user.

    Examples
    --------
    ::

        from GeospaceDataManagement.instruments.methods import general as mm_gen
        fname = 'instrument_{year:04d}{month:02d}{day:02d}_v{version:02}.cdf'
        supported_tags = {'tag_name': fname}
        list_files = functools.partial(mm_gen.list_files,
                                       supported_tags=supported_tags)

    """

    if format_str is None:
        # gdm performs a check against `inst_id` and `tag` before calling
        # `list_files`. However, supported_tags is a non-gdm input.
        try:
            format_str = supported_tags[inst_id][tag]
        except KeyError as kerr:
            raise ValueError(' '.join(('Unknown inst_id or tag:',
                                       str(kerr))))

    # Get the series of files
    out = gdm.Files.from_os(data_path=data_path, format_str=format_str,
                            two_digit_year_break=two_digit_year_break,
                            delimiter=delimiter)

    # If the data is not daily, pad the series.  Both pds.DateOffset and
    # dt.timedelta contain the 'days' attribute, so evaluate using that
    if not out.empty and not is_daily_file_cadence(file_cadence):
        emonth = out.index[-1]
        out.loc[out.index[-1] + file_cadence
                - dt.timedelta(days=1)] = out.iloc[-1]
        new_out = out.asfreq('D')

        for i, out_month in enumerate(out.index):
            if all([out_month.month == emonth.month,
                    out_month.year == emonth.year]):
                out_month = emonth

            crange = pds.date_range(start=out_month, periods=2,
                                    freq=file_cadence)
            irange = pds.date_range(*crange.values, freq="D").values[:-1]
            sel_range = new_out.index.intersection(irange)
            new_out[sel_range] = out.loc[out_month]

        # Assign the non-NaN files to out and add days to the filenames
        out = new_out.dropna()
        out = out + '_' + out.index.strftime('%Y-%m-%d')

    return out


def remove_leading_text(inst, target=None):
    """Remove leading text on variable names.

    Parameters
    ----------
    inst : gdm.Instrument
        Associated gdm.Instrument object
    target : str or list of strings
        Leading string to remove. If none supplied, returns unmodified

    """

    if target is None:
        return
    elif isinstance(target, str):
        target = [target]
    elif (not isinstance(target, list)) or (not isinstance(target[0], str)):
        raise ValueError('target must be a string or list of strings')

    for prepend_str in target:
        if isinstance(inst.data, pds.DataFrame):
            inst.data = inst.data.rename(
                columns=lambda x: x.split(prepend_str)[-1])
        else:
            map_keys = {}
            for key in inst.data.variables.keys():
                new_key = key.split(prepend_str)[-1]
                if key != new_key:
                    map_keys[key] = new_key

            if len(map_keys.keys()) > 0:
                inst.data = inst.data.rename(name_dict=map_keys)

    return


def load_csv_data(fnames, read_csv_kwargs=None):
    """Load CSV data from a list of files into a single DataFrame.

    Parameters
    ----------
    fnames : array-like
        Series, list, or array of filenames
    read_csv_kwargs : dict or NoneType
        Dict of kwargs to apply to `pds.read_csv`. (default=None)

    Returns
    -------
    data : pds.DataFrame
        Data frame with data from all files in the fnames list

    See Also
    --------
    pds.read_csv

    """
    # Ensure the filename input is array-like
    fnames = np.asarray(fnames)
    if fnames.shape == ():
        fnames = np.asarray([fnames])

    # Initialize the optional kwargs
    if read_csv_kwargs is None:
        read_csv_kwargs = {}

    # Create a list of data frames from each file
    fdata = []
    for fname in fnames:
        fdata.append(pds.read_csv(fname, **read_csv_kwargs))

    if len(fdata) == 0:
        data = pds.DataFrame()
    else:
        data = pds.concat(fdata, axis=0)

        if data.index.name is None:
            data.index.name = "Epoch"

    return data


def is_fill_val(data, fill_val):
    """Evaluate whether or not a value is a fill value.

    Parameters
    ----------
    data : int, float, or str
        Data value
    fill_val : int, float, or str
        Fill value

    Returns
    -------
    is_fill : bool
        True if the data is equal to the fill value, False if it is not.

    """

    try:
        # NaN and finite evaluation will fail for non-numeric types
        if np.isnan(fill_val):
            is_fill = np.isnan(data)
        elif np.isfinite(fill_val):
            is_fill = data == fill_val
        else:
            is_fill = ~np.isfinite(data)
    except TypeError:
        # Use equality for string and similar types
        is_fill = data == fill_val

    return is_fill


def clean_warn(self):
    """Warn user that cleaning not yet available for this data set."""
    log_msg = clean_warnings[self.clean_level]
    gdm.logger.warning(log_msg.format(platform=self.platform, name=self.name,
                                      tag=self.tag, inst_id=self.inst_id))

    return


def distinguish_duplicate_times(data, epoch_name='time', time_inc_unit="us",
                                drop=False):
    """Adjust a time series to be unique by adding an increment to duplicates.

    Parameters
    ----------
    data : xr.Dataset
        Data set
    epoch_name : str
        Data key for the time index (default='time')
    time_inc_unit : str
        Units for time increment, following numpy time unit standards
        (default='us')
    drop : bool
        If True, drops duplicate values instead of altering time (default=False)

    Returns
    -------
    data : xr.Dataset
        Dataset with an updated epoch name

    """
    # Identify indices where times are the same
    dup_mask = pds.DatetimeIndex(data[epoch_name]).duplicated(keep='first')
    num_dups = sum(dup_mask)

    # If there are non-unique times, adjust them
    if num_dups > 0:
        if drop:
            # Warn the user about alterations
            gdm.logger.warning(''.join(['Identical timestamps found in ',
                                        '{:d} places, '.format(num_dups),
                                        'dropping second occurance.']))
            data = data.drop_duplicates(dim=epoch_name, keep='first')
        else:
            # Warn the user about alterations
            gdm.logger.warning(''.join(['Identical timestamps found in ',
                                        '{:d} places, '.format(num_dups),
                                        'adding 1 ', time_inc_unit, ' to the ',
                                        'second timestamp.']))

            # Create a copy of the times that can be altered
            new_times = np.array(data[epoch_name].values)

            # Alter the duplicate times
            new_times[dup_mask] += np.timedelta64(1, time_inc_unit)

            # Assign new unique time data and save any meta data
            data[epoch_name] = ((epoch_name), new_times, data[epoch_name].attrs)

    return data


def retrieve_unique_filenames(fnames, timestamp_fmt='_%Y-%m-%d',
                              timestamp_len=11):
    """Obtain a list of unique filenames after removing trailing timestamps.

    Parameters
    ----------
    fnames : list-like
        List of filenames with a trailing timestamp that is used to create a
        sequence of unique filenames at a desired temporal cadence.
    timestamp_fmt : str
        Format of the trailing timestamp (default='%Y-%m-%d')
    timestamp_len : int
        Length of the trailing timestamp string.

    Returns
    -------
    unique_files : list
        List of unique filenames
    file_dates : list
        List of file dates for all files, not all unique files

    """
    # Initialize the output
    file_dates = list()
    unique_files = list()

    # Cycle through the input file list
    for fname in fnames:
        # Get the date for each file from the timestamp
        file_dates.append(dt.datetime.strptime(fname[-timestamp_len:],
                                               timestamp_fmt))

        # Determine whether or not this file is unique
        if fname[0:-timestamp_len] not in unique_files:
            unique_files.append(fname[0:-timestamp_len])

    return unique_files, file_dates


def convert_epoch_name(data, old_epoch, new_epoch, rename_epoch=None):
    """Convert the epoch name in a Dataset.

    Parameters
    ----------
    data : xr.Dataset
        Dataset with an undesireable epoch name
    old_epoch : str
        Old epoch name
    new_epoch : str
        New epoch name
    rename_epoch : str or NoneType
        If `new_epoch` is present in data, assign it this new variable name
        or use `old_epoch` if None (default=None)

    Returns
    -------
    data : xr.Dataset
        Dataset with an updated epoch name

    Raises
    ------
    ValueError
        If the old epoch name cannot be found in `data`

    """
    # If the old and new epoch names are identical (including case), exit
    if old_epoch == new_epoch:
        return data

    # Get all variable names
    all_vars = gdm.utils.xarray_all_vars(data)

    # If the new epoch name is already present, we need to rename it
    if new_epoch in all_vars:
        new_epoch_old_data = data[new_epoch]
        del data[new_epoch]
    else:
        new_epoch_old_data = None

    # Rename the old epoch
    if old_epoch in data.dims:
        data = data.rename({old_epoch: new_epoch})
        if new_epoch_old_data is not None:
            new_epoch_old_data = new_epoch_old_data.rename(
                {old_epoch: new_epoch})
    elif old_epoch in all_vars:
        data = data.rename({old_epoch: new_epoch})
        wstr = ''.join(['Epoch label: "', old_epoch, '"',
                        ' is not a dimension.'])
        gdm.logger.warning(wstr)
    else:
        estr = ''.join(['Epoch label: "', old_epoch, '"',
                        ' not found in loaded data, ', repr(all_vars)])
        raise ValueError(estr)

    # Rename the data formerly assigned the new epoch name
    if new_epoch_old_data is not None:
        if rename_epoch is None:
            rename_epoch = old_epoch
        data[rename_epoch] = new_epoch_old_data

    return data


def mock_download(mock_download_dir, remote_filename, data_path, local_filename,
                  zip_method=None, zip_path=''):
    """Copy a downloaded file into the desired directory.

    Parameters
    ----------
    mock_download_dir : str
        Directory where the previously downloaded files are stored
    remote_filename : str
        Name of the file in the mock download directory
    data_path : str
        Directory path managed by GeospaceDataManagement
    local_filename : str
        Desired local filename for future access by GeospaceDataManagement
    zip_method : str or NoneType
        'zip' to use `zipfile` to extract file(s) from an archive or None if
        unzipping is not necessary (default=None)
    zip_path : str
        Optional directory that a zip archive should be moved to when unzipping,
        only used if `zip_method` is active and the path exists (default='')

    Return
    ------
    success : bool
        True if all operations succeeded, False if there was an issue

    """
    success = False
    # Set the remote filename
    remote_file = os.path.join(mock_download_dir, remote_filename)

    # Set the local filename
    if zip_method is None:
        local_file = os.path.join(data_path, local_filename)
    elif os.path.isdir(zip_path):
        local_file = os.path.join(zip_path, local_filename)
    else:
        local_file = remote_file

    # Copy the remote file to the desired location
    if os.path.isfile(remote_file):
        if zip_method is None:
            shutil.copyfile(remote_file, local_file)
            success = os.path.isfile(local_file)
        elif zip_method == 'zip':
            if local_file != remote_file:
                shutil.copyfile(remote_file, local_file)

            with zipfile.ZipFile(local_file, 'r') as open_zip:
                open_zip.extractall(data_path)
            success = True
        else:
            gdm.logger.warning('{:} is not a recognized zip method'.format(
                zip_method))

    return success
