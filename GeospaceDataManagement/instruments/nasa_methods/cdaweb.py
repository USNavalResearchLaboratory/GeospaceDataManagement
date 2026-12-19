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
"""Provides default routines for NASA CDAWeb instruments."""

import datetime as dt
import numpy as np
import os
import pandas as pds
import requests
import tempfile
from time import sleep
import xarray as xr
import zipfile

from bs4 import BeautifulSoup
from cdasws import CdasWs
from cdflib.xarray import cdf_to_xarray

import GeospaceDataManagement as gdm
from GeospaceDataManagement.instruments.methods import general
from GeospaceDataManagement import utils


def _get_file(remote_file, data_path, fname, temp_path=None, zip_method=None):
    """Retrieve a file, unzipping if necessary.

    Parameters
    ----------
    remote_file : file content
        File content retireved via requests.
    data_path : str
        Path to the GeospaceDataManagement archival directory.
    fname : str
        Name of file on the remote server.
    temp_path : str
        Path to temporary directory. Must be specified if zip_method is True.
        (Default=None)
    zip_method : str
        The method used to zip the file. Supports 'zip' and None.
        If None, downloads files directly. (default=None)

    Raises
    ------
    ValueError
        If temp_path not specified with `zip_method`
        An unknown value is supplied for `zip_method`

    """

    if zip_method:
        # Use a temporary location.
        if temp_path:
            dl_fname = os.path.join(temp_path, fname)
        else:
            raise ValueError('Temp path needs to be set if unzipping')
    else:
        # Use the GeospaceDataManagement data directory.
        dl_fname = os.path.join(data_path, fname)

    # Download the file to desired destination.
    with open(dl_fname, 'wb') as open_f:
        open_f.write(remote_file)

    # Unzip and move the files from the temporary directory.
    if zip_method == 'zip':
        with zipfile.ZipFile(dl_fname, 'r') as open_zip:
            open_zip.extractall(data_path)

    elif zip_method is not None:
        gdm.logger.warning('{:} is not a recognized zip method'.format(
            zip_method))

    return


def try_inst_dict(inst_id, tag, supported_tags):
    """Check that the inst_id and tag combination is valid.

    Parameters
    ----------
    tag : str
        Data product tag
    inst_id : str
        Instrument ID
    supported_tags : dict
        dict of dicts. Keys are supported tag names for download. Value is
        a dict with 'remote_dir', 'fname'. Inteded to be
        pre-set with functools.partial then assigned to new instrument code.

    Returns
    -------
    inst_dict : dict or str
        dictionary containing file location in SPDF archive, or dataset ID for
        CDAsws

    Raises
    ------
    ValueError
        If an unknown combination of `inst_id` and `tag` are supplied

    """
    try:
        inst_dict = supported_tags[inst_id][tag]
    except KeyError:
        raise ValueError('inst_id / tag combo unknown.')

    return inst_dict


def load_xarray(fnames, tag='', inst_id='', file_cadence=dt.timedelta(days=1),
                epoch_name='Epoch', time_inc_unit='us', drop_dims=None,
                var_translation=None, drop_meta_labels=None,
                drop_duplicates=False, rename_time=None):
    """Load NASA CDAWeb CDF files into an xarray Dataset.

    Parameters
    ----------
    fnames : pds.Series
        Series of filenames
    tag : str
        Data product tag (default='')
    inst_id : str
        Instrument ID (default='')
    file_cadence : dt.timedelta or pds.DateOffset
        GeospaceDataManagement assumes a daily file cadence, but some instrument
        data files contain longer periods of time.  This parameter allows the
        specification of regular file cadences greater than or equal to a day
        (e.g., weekly, monthly, or yearly). (default=dt.timedelta(days=1))
    epoch_name : str
        Data key for epoch variable.  The epoch variable is expected to be an
        array of integer or float values denoting time elapsed from an origin
        specified by `epoch_origin` with units specified by `epoch_unit`. This
        epoch variable will be converted to a `DatetimeIndex` for consistency
        across GeospaceDataMangement instruments.  (default='Epoch')
    time_inc_unit : str
        Units for time increment, following numpy time unit standards
        (default='us')
    drop_dims : list or NoneType
        List of variable dimensions that should be dropped. Applied
        to data as loaded from the file. (default=None)
    var_translation : dict or NoneType
        Variables that should be renamed. Applied to data as loaded
        from the file. (default=None)
    drop_meta_labels : list or NoneType
        List of variable metadata labels that should be dropped. Applied
        to meta data as loaded from the file. (default=None)
    drop_dupicates : bool
        If True, drops values with duplicate times instead of altering the
        timestamp (default=False)
    rename_time : str or NoneType
        If 'time' is present in data, assign it this new variable name
        or use `epoch_name` if None (default=None)

    Returns
    -------
    data : xarray.Dataset
        Class holding file data

    Examples
    --------
    ::

        # Within the new instrument module, at the top level define
        # a new variable named load, and set it equal to this load method.
        # Code below taken from cnofs_ivm.py.

        # support load routine
        # use the default CDAWeb method
        load = functools.partial(cdw.load, drop_meta_labels=['SI_CONVERSION'])

    """
    # Load data from any files provided
    if len(fnames) <= 0:
        gdm.logger.info("No filenames provided")
        return xr.Dataset(None)

    # Using cdflib wrapper to load the CDF and format data and meta data for
    # GeospaceDataManagement using some assumptions. Depending upon your
    # needs the resulting pandas DataFrame may need modification.
    ldata = []

    # Find unique files for monthly / yearly cadence.
    # Arbitrary timestamp needed for comparison.
    t0 = dt.datetime(2009, 1, 1)
    if (t0 + file_cadence) > (t0 + dt.timedelta(days=1)):
        lfnames = list(np.unique([fname[:-11] for fname in fnames]))
    else:
        lfnames = fnames

    for lfname in lfnames:
        # Load the data and obtain a timestamp index
        temp_data = load_cdf_and_format_times(lfname, epoch_name)

        # If either load method worked, modify and save the temp data
        if temp_data is not None:
            # Remove any NaT values, if present
            nat_mask = np.isnat(temp_data[epoch_name])

            if np.any(nat_mask):
                temp_data = temp_data.where(~nat_mask, drop=True)

            if drop_dims:
                temp_data = temp_data.drop_dims(drop_dims)

            if var_translation:
                temp_data = temp_data.rename(var_translation)

            ldata.append(temp_data)

    # Combine individual files together, concat along epoch
    data = combine_cdf_xarray(ldata, epoch_name)

    if data is None:
        gdm.logger.warning("unable to load any data")
        return xr.Dataset(None)

    # Drop metadata labels as desired
    if drop_meta_labels is not None:
        drop_meta_labels(data, utils.meta.drop_meta_labels)

    # Convert output epoch name to 'time' for consistency
    if epoch_name != 'time':
        data = general.convert_epoch_name(data, epoch_name, 'time',
                                          rename_time)
        epoch_name = 'time'

    # Ensure all times are unique
    data = general.distinguish_duplicate_times(data, epoch_name=epoch_name,
                                               time_inc_unit=time_inc_unit,
                                               drop=drop_duplicates)

    return data


def load_cdf_and_format_times(filename, epoch_name):
    """Use CDFLIB to load data and handle timestamps it cannot.

    Parameters
    ----------
    filename : str
        CDF filename
    epoch_name : str
        Data key for epoch variable.  The epoch variable is expected to be an
        array of integer or float values denoting time elapsed from an origin
        specified by `epoch_origin` with units specified by `epoch_unit`. This
        epoch variable will be converted to a `DatetimeIndex` for consistency
        across GeospaceDataMangement instruments.

    Returns
    -------
    data : xr.Dataset or NoneType
        Dataset with a numpy.datetime64 time index or None if no data was loaded

    """
    try:
        # Try CDFLIB's native timestamp handling
        data = cdf_to_xarray(filename, to_datetime=True)
    except (OverflowError, FileNotFoundError):
        try:
            # cdflib is failing to do the datetime conversion correctly
            # in Python 3.14; this issue was logged in as:
            # https://github.com/lasp/cdflib/issues/353
            data = cdf_to_xarray(filename, to_datetime=False, to_unixtime=True)

            # Convert from unix to UTC; use numpy time to remove timestamp and
            # allow NaT evaluation, to be consistent with the output from the
            # `to_datetime` option
            data[epoch_name] = (
                (epoch_name), [
                    pds.to_datetime(dt.datetime.fromtimestamp(
                        int(temp_time), dt.timezone.utc)).to_datetime64()
                    for temp_time in data[epoch_name].values],
                data[epoch_name].attrs)
        except FileNotFoundError as ferr:
            gdm.logger.warning("unable to load {:}: {:}".format(filename,
                                                                str(ferr)))
            data = None

    return data


def combine_cdf_xarray(data_list, epoch_name):
    """Combine a list of xarray Datasets created by CDFLIB and adjust time.

    Parameters
    ----------
    data_list : list-like
        List of xarray Datasets
    epoch_name : str
        Data key for epoch variable.  The epoch variable is expected to be an
        array of integer or float values denoting time elapsed from an origin
        specified by `epoch_origin` with units specified by `epoch_unit`. This
        epoch variable will be converted to a `DatetimeIndex` for consistency
        across GeospaceDataMangement instruments.

    Returns
    -------
    data : xr.Dataset or NoneType
        Dataset with a numpy.datetime64 time index or None if no data was loaded

    """
    if len(data_list) > 1:
        data = xr.combine_nested(data_list, epoch_name,
                                 combine_attrs='drop_conflicts')

        # Check and see if dimension dependence has changed
        for var in data.data_vars.keys():
            if data[var].dims != data_list[0][var].dims and (
                    epoch_name not in data_list[0][var].dims):
                # Ensure the value does not change with time
                if np.all(data[var].values == data_list[0][var].values):
                    # Remove the epoch depdendence
                    data[var] = data_list[0][var]

        # Ensure the data is increasing
        data = data.sortby([epoch_name])
    elif len(data_list) == 1:
        data = data_list[0]
    else:
        data = None

    return data


def download(date_array, data_path, tag='', inst_id='', mock_download_dir=None,
             supported_tags=None, remote_url='https://cdaweb.gsfc.nasa.gov'):
    """Download NASA CDAWeb data.

    Parameters
    ----------
    date_array : array-like
        Array of datetimes to download data for.
    data_path : str
        Path to data directory.
    tag : str
        Data product tag (default='')
    inst_id : str
        Instrument ID (default='')
    mock_download_dir : str or NoneType
        Directory where files have already been dowloaded or None to obtain
        from `remove_url` (default=None)
    supported_tags : dict
        dict of dicts. Keys are supported tag names for download. Value is
        a dict with 'remote_dir', 'fname'. Inteded to be pre-set with
        functools.partial then assigned to new instrument code.
        (default=None)
    remote_url : str
        Remote site to download data from
        (default='https://cdaweb.gsfc.nasa.gov')

    Examples
    --------
    ::

        # Download support added to cnofs_vefi.py using code below
        fn = 'cnofs_vefi_bfield_1sec_{year:4d}{month:02d}{day:02d}_v05.cdf'
        dc_b_tag = {'remote_dir': ''.join(('/pub/data/cnofs/vefi/bfield_1sec',
                                            '/{year:4d}/')),
                    'fname': fn}
        supported_tags = {'dc_b': dc_b_tag}

        download = functools.partial(nasa_cdaweb.download,
                                     supported_tags=supported_tags)

    """
    # Ensure the combination of Instrument information is valid
    inst_dict = try_inst_dict(inst_id, tag, supported_tags)

    # Naming scheme for files on the CDAWeb server
    remote_dir = inst_dict['remote_dir']

    # Get list of files from server
    remote_files = list_remote_files(tag=tag, inst_id=inst_id,
                                     remote_url=remote_url,
                                     supported_tags=supported_tags,
                                     start=date_array[0],
                                     stop=date_array[-1])

    # Create temproary directory if files need to be unzipped.
    # Use one temp dir for all files if needed.
    if 'zip_method' in inst_dict.keys():
        zip_method = inst_dict['zip_method']
        temp_dir = tempfile.TemporaryDirectory()
    else:
        zip_method = None

    # Download only requested files that exist remotely
    for dl_date, fname in remote_files.items():
        # Format files for specific dates and download location
        # Year and day found in remote_dir: day is assumed to be day of year
        date_kwargs = {'year': dl_date.year, 'hour': dl_date.hour,
                       'min': dl_date.minute, 'sec': dl_date.second}
        if 'day' in remote_dir and 'month' not in remote_dir:
            date_kwargs['day'] = dl_date.timetuple().tm_yday
        else:
            date_kwargs['day'] = dl_date.day
            date_kwargs['month'] = dl_date.month

        formatted_remote_dir = remote_dir.format(**date_kwargs)

        if mock_download_dir is None:
            remote_path = '/'.join((remote_url.strip('/'),
                                    formatted_remote_dir.strip('/'), fname))

            # Perform download
            gdm.logger.info(' '.join(('Attempting to download file for',
                                      dl_date.strftime('%d %B %Y'))))
            try:
                with requests.get(remote_path) as req:
                    if req.status_code != 404:
                        if zip_method:
                            _get_file(req.content, data_path, fname,
                                      temp_path=temp_dir.name,
                                      zip_method=zip_method)
                        else:
                            _get_file(req.content, data_path, fname)
                            gdm.logger.info(''.join(('Successfully downloaded ',
                                                     fname, '.')))
                    else:
                        gdm.logger.info(''.join((
                            'File not available for ',
                            dl_date.strftime('%d %B %Y'))))
            except requests.exceptions.RequestException as exception:
                gdm.logger.info(' '.join((str(exception),
                                          '- File not available for',
                                          dl_date.strftime('%d %B %Y'))))
            # Pause to avoid excessive pings to server
            sleep(0.2)
        else:
            zip_path = '' if zip_method is None else temp_dir.name
            success = general.mock_download(mock_download_dir, fname, data_path,
                                            zip_method, zip_path)
            if not success:
                gdm.logger.info(''.join([
                    "Data not downloaded for ", dl_date.strftime('%d %B %Y'),
                    ", date may be out of range for the database or data may ",
                    "have been saved to an unexpedted filename check the URL: ",
                    formatted_remote_dir, "or directory: ", mock_download_dir]))

    if zip_method:
        # Cleanup temporary directory
        temp_dir.cleanup()

    return


def cdas_download(date_array, data_path, tag='', inst_id='',
                  mock_download_dir=None, supported_tags=None):
    """Download NASA CDAWeb CDF data using cdasws.

    Parameters
    ----------
    date_array : array-like
        Array of datetimes to download data for.
    data_path : str
        Path to data directory.
    tag : str
        Data product tag (default='')
    inst_id : str
        Instrument ID (default='')
    mock_download_dir : str or NoneType
        Directory where files have already been dowloaded or None to obtain
        from `remove_url` (default=None)
    supported_tags : dict
        dict of dicts. Keys are supported tag names for download. Value is
        a dict with 'remote_dir', 'fname'. Inteded to be pre-set with
        functools.partial then assigned to new instrument code.
        (default=None)

    Notes
    -----
    Supported tags for this function use the cdaweb dataset naming convention.
    You can find the data set names on CDAWeb or you can use cdasws.

    Alternatively, you can visit https://cdaweb.gsfc.nasa.gov/. Select the
    observatory you want from the list and press submit. The following page will
    have a list of the data sets.  The bolded names are in the format that
    cdasws uses.

    Examples
    --------
    ::
        # Download support added to cnofs_vefi.py using code below
        download_tags = {'': {'dc_b': 'CNOFS_VEFI_BFIELD_1SEC'}}
        download = functools.partial(
            cdw.cdas_download, supported_tags=download_tags)

        # -----------------------------
        # To find datasets using CdasWs
        from cdasws import CdasWs
        cdas = CdasWs()

        # Get list of available observatories/platforms.
        cdas.get_observatories()

        # Once your observatory is located, list the available instruments.
        cdas.get_instruments(observatory=‘observatory_name’)

        # Now list the available data sets for one instrument.
        cdas.get_datasets(
            observatory=‘observatory_name’, instrument=‘instrument_name’)

        # You can also list all of the datasets for an observatory.
        cdas.get_datasets(observatory=‘observatory_name’)

    """
    # Get the list of remote files
    start = date_array[0]
    stop = date_array[-1]
    remote_files = cdas_list_remote_files(tag=tag, inst_id=inst_id,
                                          start=start, stop=stop,
                                          supported_tags=supported_tags,
                                          series_out=False)

    # Cycle through the list of desired remote files
    for rfile in remote_files:
        # Construct the local filename
        fname = rfile.split('/')[-1]

        if mock_download_dir is None:
            # Perform download
            gdm.logger.info(' '.join(('Attempting to download file: ',
                                      rfile)))
            saved_local_fname = os.path.join(data_path, fname)
            try:
                with requests.get(rfile) as req:
                    if req.status_code != 404:
                        with open(saved_local_fname, 'wb') as open_f:
                            open_f.write(req.content)
                        gdm.logger.info('Successfully downloaded {:}.'.format(
                            saved_local_fname))
                    else:
                        gdm.logger.info(' '.join(('File: "', rfile,
                                                  '" is not available')))
            except requests.exceptions.RequestException as exception:
                gdm.logger.info(' '.join((str(exception), '- File: "', rfile,
                                          '" Is not available')))

            # Pause to avoid excessive pings to server
            sleep(0.2)
        else:
            success = general.mock_download(mock_download_dir, fname, data_path,
                                            fname)
            if not success:
                gdm.logger.info(''.join([
                    "Data not downloaded, date may be out of range for the ",
                    "database or data may have been saved to an unexpected ",
                    "filename check the URL: ", rfile, "or directory: ",
                    mock_download_dir]))

    return


def list_remote_files(tag='', inst_id='', start=None, stop=None,
                      remote_url='https://cdaweb.gsfc.nasa.gov',
                      supported_tags=None, two_digit_year_break=None,
                      delimiter=None):
    """Retrieve the names of every file for chosen remote data set.

    Parameters
    ----------
    tag : str
        Data product tag (default='')
    inst_id : str
        Instrument ID (default='')
    start : dt.datetime or NoneType
        Starting time for file list. A None value will start with the first
        file found. (default=None)
    stop : dt.datetime or NoneType
        Ending time for the file list.  A None value will stop with the last
        file found. (default=None)
    remote_url : str
        Remote site to download data from
        (default='https://cdaweb.gsfc.nasa.gov')
    supported_tags : dict
        dict of dicts. Keys are supported tag names for download. Value is
        a dict with 'remote_dir', 'fname'. Inteded to be pre-set with
        `functools.partial` then assigned to new instrument code. (default=None)
    two_digit_year_break : int or NoneType
        If filenames only store two digits for the year, then '1900' will be
        added for years >= two_digit_year_break and '2000' will be added for
        years < two_digit_year_break. (default=None)
    delimiter : str or NoneType
        If filename is delimited, then provide delimiter alone e.g. '_'
        (default=None)

    Returns
    -------
    stored_list : GeospaceDataManagement.Files.from_os
        A class containing the verified available files

    Notes
    -----
    This routine is intended to be used by instrument modules supporting
    a particular NASA CDAWeb dataset.

    Examples
    --------
    ::

        fname = 'cnofs_vefi_bfield_1sec_{year:04d}{month:02d}{day:02d}_v05.cdf'
        supported_tags = {'dc_b': fname}
        list_remote_files = functools.partial(
            nasa_cdaweb.list_remote_files, supported_tags=supported_tags)

        fname = 'cnofs_cindi_ivm_500ms_{year:4d}{month:02d}{day:02d}_v01.cdf'
        supported_tags = {'': fname}
        list_remote_files = functools.partial(
            cdw.list_remote_files, supported_tags=supported_tags)

    """
    # Ensure the provided combination of tags are correct
    inst_dict = try_inst_dict(inst_id, tag, supported_tags)

    # Build the strings needed to construct the desired remote filenames
    format_str, format_dir, search_dir, targets = format_spdf_server_strs(
        inst_dict)

    # Build a list of potential SPDF URLs
    url_list = build_spdf_url_list(start, stop, remote_url, search_dir,
                                   format_dir)

    # Build a list of files using each filename target as a goal at the
    # remote data base
    full_files = scrape_spdf_file_list(url_list, search_dir, targets)

    # Parse remote filenames to get date information
    if delimiter is None:
        stored = utils.files.parse_fixed_width_filenames(full_files, format_str)
    else:
        stored = utils.files.parse_delimited_filenames(full_files, format_str,
                                                       delimiter)

    # Process the parsed filenames and return a properly formatted Series
    stored_list = utils.files.process_parsed_filenames(stored,
                                                       two_digit_year_break)

    # Downselect to user-specified dates, if needed
    if start is not None:
        # Limit to times begining at the start time
        mask = (stored_list.index >= start)

        if stop is not None:
            # Limit to times below the end point; assumes inclusivity of one day
            end_point = (stop + pds.DateOffset(days=1))
            mask = mask & (stored_list.index < end_point)

        stored_list = stored_list[mask]

    return stored_list


def cdas_list_remote_files(tag='', inst_id='', start=None, stop=None,
                           supported_tags=None, series_out=True, retry=5,
                           sleep_sec=10):
    """Return a list of every file for chosen remote data.

    Parameters
    ----------
    tag : str
        Data product tag (default='')
    inst_id : str
        Instrument ID (default='')
    start : dt.datetime or NoneType
        Starting time for file list. A None value will start with the first
        file found. (default=None)
    stop : dt.datetime or NoneType
        Ending time for the file list.  A None value will stop with the last
        file found.(default=None)
    supported_tags : dict
        dict of dicts. Keys are supported tag names for download. Value is
        a dict with 'remote_dir', 'fname'. Inteded to be pre-set with
        `functools.partial` then assigned to new instrument code. (default=None)
    series_out : bool
        boolean to determine output type. True for pandas series of file names,
        and False for a list of the full web address. (default=True)
    retry : int
        Number of retries for accessing CDAWeb (default=5)
    sleep_sec : int
        Number of seconds to sleep before retrying a CDAWeb call (default=10)

    Returns
    -------
    file_list : list
        A list containing the verified available files

    Notes
    -----
    Supported tags for this function use the cdaweb dataset naming convention.
    You can find the dataset names on cdaweb or you can use cdasws.

    Examples
    --------
    ::
        download_tags = {'': {'dc_b': 'CNOFS_VEFI_BFIELD_1SEC'}}
        list_remote_files = functools.partial(cdw.cdas_list_remote_files,
                                              supported_tags=download_tags)

        download_tags = {'': {'': 'CNOFS_CINDI_IVM_500MS'}}
        list_remote_files = functools.partial(cdw.cdas_list_remote_files,
                                              supported_tags=download_tags)

    """
    cdas = CdasWs()
    dataset = try_inst_dict(inst_id, tag, supported_tags)

    if start is None and stop is None:
        # Use the topmost directory without variables
        start = cdas.get_inventory(identifier=dataset)[0].start
        stop = cdas.get_inventory(identifier=dataset)[-1].end
    elif stop is None:
        stop = start + dt.timedelta(days=1)
    elif start == stop:
        stop = start + dt.timedelta(days=1)

    # Ensure that valid date types are used.
    start = utils.time.filter_datetime_input(start)
    stop = utils.time.filter_datetime_input(stop)

    # cdasws needs a time for the stop date.
    stop += dt.timedelta(seconds=86399)

    og_files = None
    emsg = ''
    for iretry in range(retry):
        try:
            og_files = cdas.get_original_files(dataset=dataset, start=start,
                                               end=stop)
            break
        except Exception as err:
            if iretry + 1 < retry:
                sleep(sleep_sec)
            emsg = str(err)

    if og_files is None:
        raise ValueError(''.join(['unable to connect to CDAS after ',
                                  '{:} tries: {:}'.format(retry, emsg)]))

    if og_files[1] is None:
        file_list = pds.Series(dtype=str) if series_out else []
    elif series_out:
        name_list = [os.path.basename(f['Name']) for f in og_files[1]]
        t_stamp = [pds.Timestamp(f['StartTime'][:10]) for f in og_files[1]]
        file_list = pds.Series(data=name_list, index=t_stamp)
    else:
        file_list = [f['Name'] for f in og_files[1]]

    return file_list


def format_spdf_server_strs(inst_dict):
    """Format the strings needed to construct a list of CDAWeb filenames.

    Parameters
    ----------
    inst_dict : dict
        dictionary containing file location in SPDF archive

    Returns
    -------
    format_str : str
        Formatting string for the filename
    format_dir : str
        Formatting string for the directory
    search_dir : dict
        An output dict with the following keys:
        - 'search_string' (format_str with data to be parsed replaced with ?)
        - 'keys' (keys for data to be parsed)
        - 'type' (type of data expected for each key to be parsed)
        - 'lengths' (string length for data to be parsed)
        - 'string_blocks' (the filenames are broken into fixed width segments).
    targets : list
        List of targets used to identify files

    """
    # Naming scheme for files on the SPDF CDAWeb server
    format_str = '/'.join((inst_dict['remote_dir'].strip('/'),
                           inst_dict['fname']))

    # Break string format into path and filename
    dir_split = os.path.split(format_str)

    # Parse the path to find the number of levels to search
    format_dir = dir_split[0]
    search_dir = utils.files.construct_searchstring_from_format(format_dir)

    # Only keep file portion of format
    format_str = dir_split[-1]

    # Generate list of targets to identify files
    search_dict = utils.files.construct_searchstring_from_format(format_str)
    targets = [x.strip('?') for x in search_dict['string_blocks'] if len(x) > 0]

    # Remove any additional '?' characters that the user may have supplied
    new_targets = []
    for target in targets:
        tstrs = target.split('?')
        for tstr in tstrs:
            if tstr != '':
                new_targets.append(tstr)
    targets = new_targets

    return format_str, format_dir, search_dir, targets


def build_spdf_url_list(start, stop, remote_url, search_dir, format_dir):
    """Construct a list of SPDF URLs to search for the desired files.

    Parameters
    ----------
    start : dt.datetime or NoneType
        Starting time
    stop : dt.datetime or NoneType
        Ending time, inclusive
    remote_url : str
        Top level URL
    search_dir : dict
        An output dict with the following keys:
        - 'search_string' (format_str with data to be parsed replaced with ?)
        - 'keys' (keys for data to be parsed)
        - 'type' (type of data expected for each key to be parsed)
        - 'lengths' (string length for data to be parsed)
        - 'string_blocks' (the filenames are broken into fixed width segments).
    format_dir : str
        Formatting string for the directory

    Returns
    -------
    url_list : list
        List of SPDF URLs

    """
    if start is None or 'year' not in search_dir['keys']:
        # Use the topmost directory without variables if there are not
        # enough time variable to construct a directory list
        url_list = ['/'.join((remote_url, search_dir['string_blocks'][0]))]

    elif 'year' in search_dir['keys']:
        # Initialize the output and stopping time
        url_list = []
        stop = dt.datetime.now() if (stop is None) else stop

        if 'month' in search_dir['keys']:
            search_times = pds.date_range(start,
                                          stop + pds.DateOffset(months=1),
                                          freq='ME')
            for time in search_times:
                subdir = format_dir.format(year=time.year, month=time.month)
                url_list.append('/'.join((remote_url, subdir)))
        else:
            if 'day' in search_dir['keys']:
                search_times = pds.date_range(start,
                                              stop + pds.DateOffset(days=1),
                                              freq='D')
            else:
                search_times = pds.date_range(start,
                                              stop + pds.DateOffset(years=1),
                                              freq='YE')
            for time in search_times:
                doy = int(time.strftime('%j'))
                subdir = format_dir.format(year=time.year, day=doy)
                url_list.append('/'.join((remote_url, subdir)))

    return url_list


def scrape_spdf_file_list(url_list, search_dir, targets):
    """Cycle through the SPDF remote directories for appropriate filenames.

    Parameters
    ----------
    url_list : list
        List of SPDF URLs
    search_dir : dict
        An output dict with the following keys:
        - 'search_string' (format_str with data to be parsed replaced with ?)
        - 'keys' (keys for data to be parsed)
        - 'type' (type of data expected for each key to be parsed)
        - 'lengths' (string length for data to be parsed)
        - 'string_blocks' (the filenames are broken into fixed width segments).
    targets : list
        List of targets used to identify files

    Parameters
    ----------
    full_files : list
        List of file URLs from SPDF

    Raises
    ------
    ConnectionError
        A requests exception for the connection failure.

    """
    # Build a list of potential remote directories
    lnum = len(search_dir['keys']) + 1
    remote_dirs = [[''] if level == 0 else [] for level in range(lnum)]

    # Build a list of files using each filename target as a goal at the
    # remote data base
    full_files = []
    try:
        for top_url in url_list:
            for level in range(lnum):
                for directory in remote_dirs[level]:
                    temp_url = '/'.join((top_url.strip('/'), directory))
                    soup = BeautifulSoup(requests.get(temp_url).content,
                                         "lxml")
                    links = soup.find_all('a', href=True)
                    for link in links:
                        # If there is room to go down, look for directories
                        if link['href'].count('/') == 1:
                            remote_dirs[level + 1].append(link['href'])
                        else:
                            # If at the endpoint, add matching files to list
                            add_file = True
                            for target in targets:
                                if link['href'].count(target) == 0:
                                    add_file = False
                            if add_file:
                                full_files.append(link['href'])
    except requests.exceptions.ConnectionError as merr:
        raise type(merr)(''.join((str(merr), ' GeospaceDataManagement -> ',
                                  'Request potentially exceeds the server ',
                                  'limit. Please try again using a smaller ',
                                  'data range.')))

    return full_files
