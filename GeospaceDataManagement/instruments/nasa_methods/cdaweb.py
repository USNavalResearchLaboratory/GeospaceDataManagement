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
import shutil
import tempfile
from time import sleep
import xarray as xr
import zipfile

from bs4 import BeautifulSoup
from cdasws import CdasWs
from cdflib.xarray import cdf_to_xarray

import GeospaceDataManagement as gdm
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
        # Use the pysat data directory.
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
        dictionary containing file location in spdf archive, or dataset ID for
        cdasws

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


def load(fnames, tag='', inst_id='', file_cadence=dt.timedelta(days=1),
         epoch_name='time', drop_dims=None, var_translation=None,
         meta_processor=None, meta_translation=None, drop_meta_labels=None):
    """Load NASA CDAWeb CDF files.

    Parameters
    ----------
    fnames : pandas.Series
        Series of filenames
    tag : str
        Data product tag (default='')
    inst_id : str
        Instrument ID (default='')
    file_cadence : dt.timedelta or pds.DateOffset
        pysat assumes a daily file cadence, but some instrument data files
        contain longer periods of time.  This parameter allows the specification
        of regular file cadences greater than or equal to a day (e.g., weekly,
        monthly, or yearly). (default=dt.timedelta(days=1))
    epoch_name : str or NoneType
        Data key for epoch variable.  The epoch variable is expected to be an
        array of integer or float values denoting time elapsed from an origin
        specified by `epoch_origin` with units specified by `epoch_unit`. This
        epoch variable will be converted to a `DatetimeIndex` for consistency
        across pysat instruments.  (default='time')
    drop_dims : list or NoneType
        List of variable dimensions that should be dropped. Applied
        to data as loaded from the file. Used only from xarray Dataset.
        (default=None)
    var_translation : dict or NoneType
        Variables that should be renamed. Applied to data as loaded
        from the file. Used only from xarray Dataset. (default=None)
    meta_processor : function or NoneType
        If not None, a dict containing all of the loaded metadata will be
        passed to `meta_processor` which should return a filtered version
        of the input dict. The returned dict is loaded into a pysat.Meta
        instance and returned as `meta`. (default=None)
    meta_translation : dict or NoneType
        Translation table used to map metadata labels in the file to
        those used by the returned `meta`. Keys are labels from file
        and values are labels in `meta`. Redundant file labels may be
        mapped to a single pysat label. If None, will use
        `default_from_netcdf_translation_table`. This feature
        is maintained for compatibility. To disable all translation,
        input an empty dict. (default={})
    drop_meta_labels : list or NoneType
        List of variable metadata labels that should be dropped. Applied
        to metadata as loaded from the file. (default=None)

    Returns
    -------
    data : xr.Dataset
        Object containing instrument data and meta data

    Notes
    -----
    This routine is intended to be used by GeospaceDataManagement instrument
    modules supporting a particular NASA CDAWeb dataset

    """
    data = load_xarray(fnames, tag=tag, inst_id=inst_id, epoch_name=epoch_name,
                       drop_dims=drop_dims, var_translation=var_translation,
                       file_cadence=file_cadence,
                       drop_meta_labels=drop_meta_labels)
    return data


def load_xarray(fnames, tag='', inst_id='', file_cadence=dt.timedelta(days=1),
                epoch_name='time', drop_dims=None, var_translation=None,
                meta_processor=None, meta_translation=None,
                drop_meta_labels=None):
    """Load NASA CDAWeb CDF files into an xarray Dataset.

    Parameters
    ----------
    fnames : pandas.Series
        Series of filenames
    tag : str
        Data product tag (default='')
    inst_id : str
        Instrument ID (default='')
    file_cadence : dt.timedelta or pds.DateOffset
        pysat assumes a daily file cadence, but some instrument data files
        contain longer periods of time.  This parameter allows the specification
        of regular file cadences greater than or equal to a day (e.g., weekly,
        monthly, or yearly). (default=dt.timedelta(days=1))
    epoch_name : str
        Data key for epoch variable.  The epoch variable is expected to be an
        array of integer or float values denoting time elapsed from an origin
        specified by `epoch_origin` with units specified by `epoch_unit`. This
        epoch variable will be converted to a `DatetimeIndex` for consistency
        across GeospaceDataMangement instruments.  (default='time')
    drop_dims : list or NoneType
        List of variable dimensions that should be dropped. Applied
        to data as loaded from the file. (default=None)
    var_translation : dict or NoneType
        Variables that should be renamed. Applied to data as loaded
        from the file. (default=None)
    drop_meta_labels : list or NoneType
        List of variable metadata labels that should be dropped. Applied
        to meta data as loaded from the file. (default=None)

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
        return xr.Dataset()
    else:
        # Using cdflib wrapper to load the CDF and format data and
        # metadata for pysat using some assumptions. Depending upon your needs
        # the resulting pandas DataFrame may need modification.
        ldata = []

        # Find unique files for monthly / yearly cadence.
        # Arbitrary timestamp needed for comparison.
        t0 = dt.datetime(2009, 1, 1)
        if (t0 + file_cadence) > (t0 + dt.timedelta(days=1)):
            lfnames = list(np.unique([fname[:-11] for fname in fnames]))
        else:
            lfnames = fnames

        for lfname in lfnames:
            temp_data = cdf_to_xarray(lfname, to_datetime=True)
            if drop_dims:
                temp_data = temp_data.drop_dims(drop_dims)
            if var_translation:
                temp_data = temp_data.rename(var_translation)
            ldata.append(temp_data)

        # Combine individual files together, concat along epoch
        if len(ldata) > 1:
            data = xr.combine_nested(ldata, epoch_name,
                                     combine_attrs='override')
        else:
            data = ldata[0]

    all_vars = utils.io.xarray_all_vars(data)

    # Drop metadata labels as desired
    if drop_meta_labels is None:
        drop_meta_labels = []
    else:
        drop_meta_labels = utils.files.listify(drop_meta_labels)

    for mkey in drop_meta_labels:
        for vkey in all_vars:
            if mkey in data[vkey].attrs.keys():
                del data[vkey].attrs[mkey]

    # Convert output epoch name to 'time' for consistency
    if epoch_name != 'time':
        if 'time' not in all_vars:
            if epoch_name in data.dims:
                data = data.rename({epoch_name: 'time'})
            elif epoch_name in all_vars:
                data = data.rename({epoch_name: 'time'})
                wstr = ''.join(['Epoch label: "', epoch_name, '"',
                                ' is not a dimension.'])
                gdm.logger.warning(wstr)
            else:
                estr = ''.join(['Epoch label: "', epoch_name, '"',
                                ' not found in loaded data, ',
                                repr(all_vars)])
                raise ValueError(estr)

        epoch_name = 'time'

    return data


def download(date_array, data_path, tag='', inst_id='', mock_download_dir=None,
             supported_tags=None, remote_url='https://cdaweb.gsfc.nasa.gov'):
    """Download NASA CDAWeb data.

    Parameters
    ----------
    date_array : array-like
        Array of datetimes to download data for. Provided by pysat.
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
        if 'day' in remote_dir and 'month' not in remote_dir:
            doy = dl_date.timetuple().tm_yday
            formatted_remote_dir = remote_dir.format(year=dl_date.year,
                                                     day=doy,
                                                     hour=dl_date.hour,
                                                     min=dl_date.minute,
                                                     sec=dl_date.second)
        else:
            formatted_remote_dir = remote_dir.format(year=dl_date.year,
                                                     month=dl_date.month,
                                                     day=dl_date.day,
                                                     hour=dl_date.hour,
                                                     min=dl_date.minute,
                                                     sec=dl_date.second)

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
            remote_file = os.path.join(mock_download_dir, fname)
            local_file = os.path.join(
                temp_dir.name if zip_method is None else data_path, fname)

            if os.path.isfile(remote_file):
                shutil.copyfile(remote_file, local_file)

                if zip_method == 'zip':
                    with zipfile.ZipFile(local_file, 'r') as open_zip:
                        open_zip.extractall(data_path)
                elif zip_method is not None:
                    gdm.logger.warning(
                        '{:} is not a recognized zip method'.format(zip_method))
            else:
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

    This routine is intended to be used by pysat instrument modules supporting
    a particular NASA CDAWeb dataset.

    Parameters
    ----------
    date_array : array-like
        Array of datetimes to download data for. Provided by pysat.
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

    Starting from scratch using cdasws
    ::
        from cdasws import CdasWs
        cdas = CdasWs()

        # Get list of available observatories/platforms.
        cdas.get_observatories()

        # Once your observatory is located, list the available instruments.
        cdas.get_instruments(observatory=‘observatory_name’)

        # Now list the available data sets for one instrument.
        cdas.get_datasets(observatory=‘observatory_name’,
                          instrument=‘instrument_name’)

        # You can also list all of the datasets for an observatory.
        cdas.get_datasets(observatory=‘observatory_name’)

    Alternatively
    ::
        Visit https://cdaweb.gsfc.nasa.gov/
        Select the observatory you want from the list and press submit.
        The following page will have a list of the data sets.
        The bolded names are in the format that cdasws uses.

    Examples
    --------
    ::
        # Download support added to cnofs_vefi.py using code below
        download_tags = {'': {'dc_b': 'CNOFS_VEFI_BFIELD_1SEC'}}
        download = functools.partial(cdw.cdas_download,
                                     supported_tags=download_tags)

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
        saved_local_fname = os.path.join(data_path, fname)

        if mock_download_dir is None:
            # Perform download
            gdm.logger.info(' '.join(('Attempting to download file: ',
                                      rfile)))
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
            remote_file = os.path.join(mock_download_dir, fname)

            if os.path.isfile(remote_file):
                shutil.copyfile(remote_file, saved_local_fname)
            else:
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
        list_remote_files = \
            functools.partial(nasa_cdaweb.list_remote_files,
                              supported_tags=supported_tags)

        fname = 'cnofs_cindi_ivm_500ms_{year:4d}{month:02d}{day:02d}_v01.cdf'
        supported_tags = {'': fname}
        list_remote_files = \
            functools.partial(cdw.list_remote_files,
                              supported_tags=supported_tags)

    """
    # Ensure the provided combination of tags are correct
    inst_dict = try_inst_dict(inst_id, tag, supported_tags)

    # Naming scheme for files on the CDAWeb server
    format_str = '/'.join((inst_dict['remote_dir'].strip('/'),
                           inst_dict['fname']))

    # Break string format into path and filename
    dir_split = os.path.split(format_str)

    # Parse the path to find the number of levels to search
    format_dir = dir_split[0]
    search_dir = utils.files.construct_searchstring_from_format(format_dir)
    n_layers = len(search_dir['keys'])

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

    remote_dirs = []
    for level in range(n_layers + 1):
        remote_dirs.append([])
    remote_dirs[0] = ['']

    # Build a list of files using each filename target as a goal
    full_files = []

    if start is None and stop is None:
        # Use the topmost directory without variables
        url_list = ['/'.join((remote_url,
                              search_dir['string_blocks'][0]))]
    elif start is not None:
        stop = dt.datetime.now() if (stop is None) else stop

        if 'year' in search_dir['keys']:
            url_list = []
            if 'month' in search_dir['keys']:
                search_times = pds.date_range(start,
                                              stop + pds.DateOffset(months=1),
                                              freq='ME')
                for time in search_times:
                    subdir = format_dir.format(year=time.year, month=time.month)
                    url_list.append('/'.join((remote_url, subdir)))
            else:
                if 'day' in search_dir['keys']:
                    search_times = pds.date_range(start, stop
                                                  + pds.DateOffset(days=1),
                                                  freq='D')
                else:
                    search_times = pds.date_range(start, stop
                                                  + pds.DateOffset(years=1),
                                                  freq='YE')
                for time in search_times:
                    doy = int(time.strftime('%j'))
                    subdir = format_dir.format(year=time.year, day=doy)
                    url_list.append('/'.join((remote_url, subdir)))
    try:
        for top_url in url_list:
            for level in range(n_layers + 1):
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
        mask = (stored_list.index >= start)
        if stop is not None:
            stop_point = (stop + pds.DateOffset(days=1))
            mask = mask & (stored_list.index < stop_point)
        stored_list = stored_list[mask]

    return stored_list


def cdas_list_remote_files(tag='', inst_id='', start=None, stop=None,
                           supported_tags=None, series_out=True):
    """Return a list of every file for chosen remote data.

    This routine is intended to be used by pysat instrument modules supporting
    a particular NASA CDAWeb dataset.

    Parameters
    ----------
    tag : str
        Data product tag (default='')
    inst_id : str
        Instrument ID (default='')
    start : dt.datetime or NoneType
        Starting time for file list. A None value will start with the first
        file found.
        (default=None)
    stop : dt.datetime or NoneType
        Ending time for the file list.  A None value will stop with the last
        file found.
        (default=None)
    supported_tags : dict
        dict of dicts. Keys are supported tag names for download. Value is
        a dict with 'remote_dir', 'fname'. Inteded to be
        pre-set with functools.partial then assigned to new instrument code.
        (default=None)
    series_out : bool
        boolean to determine output type. True for pandas series of file names,
        and False for a list of the full web address.

    Returns
    -------
    file_list : list
        A list containing the verified available files

    Note
    ----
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

    og_files = cdas.get_original_files(dataset=dataset, start=start, end=stop)

    if og_files[1] is None:
        file_list = pds.Series(dtype=str) if series_out else []
    elif series_out:
        name_list = [os.path.basename(f['Name']) for f in og_files[1]]
        t_stamp = [pds.Timestamp(f['StartTime'][:10]) for f in og_files[1]]
        file_list = pds.Series(data=name_list, index=t_stamp)
    else:
        file_list = [f['Name'] for f in og_files[1]]

    return file_list
