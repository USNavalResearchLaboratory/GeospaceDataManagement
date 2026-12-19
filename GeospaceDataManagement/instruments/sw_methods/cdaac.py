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
"""Provides default routines for CDAAC instruments."""

import netCDF4
import numpy as np
import os
import pandas as pds
import requests
import shutil
import tarfile
import tempfile
import xarray as xr

import GeospaceDataManagement as gdm


def download(date_array, tag, inst_id, supported_tags=None,
             data_path='', mock_download_dir=None, sub_path=False):
    """Download data from CDAAC https server.

    Parameters
    ----------
    date_array : array-like
        list of datetimes to download data for. The sequence of dates need not
        be contiguous.
    tag : str
        Tag identifier used for particular dataset.
    inst_id : str
        Instrument ID string identifier used for particular dataset.
    supported_tags : dict
        dict of dicts. Keys are supported tag names for download. Value is
        a dict with 'remote_dir', 'tar_name'. Intended to be pre-set with
        functools.partial then assigned to new instrument code.
        (default=None)
    data_path : str
        Path to directory to download data to. (default='')
    mock_download_dir : str or NoneType
        Local directory with downloaded files or None. If not None, will
        process any files with the correct name and date as if they were
        downloaded (default=None)
    sub_path : bool
        If True, break up data into further subdirectories based on date.
        (default=False)

    """

    # Set up temporary directory for tar files
    temp_dir = tempfile.TemporaryDirectory()

    inst_dict = supported_tags[inst_id][tag]

    for date in date_array:
        gdm.logger.info('Downloading COSMIC data for {:s}'.format(
            date.strftime('%D')))
        yr, day = gdm.utils.time.getyrdoy(date)
        yrdoystr = '{year:04d}/{day:03d}'.format(year=yr, day=day)

        if mock_download_dir is None:
            # Try re-processed data (preferred). Construct a path string for the
            # online file.
            dwnld = ''.join(("https://data.cosmic.ucar.edu/",
                             inst_dict['remote_dir'], inst_dict['tar_name']))
            dwnld = dwnld.format(year=yr, day=day)
            try:
                # Make online connection.
                with requests.get(dwnld) as req:
                    req.raise_for_status()
            except requests.exceptions.HTTPError:
                # If response is negative, try post-processed data. Construct
                # a path string for the online file
                if 'backup' in inst_dict.keys():
                    # If a backup exists, try alternate form
                    dwnld = dwnld.replace(inst_dict['backup'][0],
                                          inst_dict['backup'][1])
                    try:
                        # Make online connection
                        with requests.get(dwnld) as req:
                            req.raise_for_status()
                    except requests.exceptions.HTTPError as err:
                        estr = ''.join((str(err), '\n', 'Data not found'))
                        gdm.logger.info(estr)

            # Copy request info to tarball file with generated name in `fname`
            fname = os.path.join(temp_dir.name, inst_dict['tar_name'])
            fname = fname.format(year=yr, day=day)
            with open(fname, "wb") as local_file:
                local_file.write(req.content)
                local_file.close()
        else:
            # Copy the zip file to the temporary directory
            found_data = False
            fname = os.path.join(temp_dir.name, inst_dict['tar_name'])
            fname = fname.format(year=yr, day=day)

            zip_files = [inst_dict['tar_name']]
            if 'backup' in inst_dict.keys():
                zip_files.extend(inst_dict['backup'])

            for zip_file in zip_files:
                remote_file = os.path.join(mock_download_dir, zip_file)

                if os.path.isfile(remote_file):
                    shutil.copyfile(remote_file, fname)
                    found_data = True
                    break

            if not found_data:
                gdm.logger.info(''.join(['Tar file not found, data may have ',
                                         'been saved to an unexpected filename',
                                         '. Check directory: ',
                                         repr(mock_download_dir)]))

        if os.path.isfile(fname):
            try:
                # Uncompress files and remove tarball
                tar = tarfile.open(fname)
                if sub_path:
                    # Send to subdirectory.
                    tar.extractall(path=os.path.join(data_path, yrdoystr))
                else:
                    # Send to top level.
                    tar.extractall(path=data_path)
                tar.close()

            except tarfile.ReadError:
                # If file cannot be read as a tarfile, then data does not exist.
                # Skip this day since there is nothing left to do.
                pass

    # Remove the temporary directory (even if download fails)
    temp_dir.cleanup()

    return


def load_cosmic_files(files, tag=None, inst_id=None, coords=None):
    """Load COSMIC data files directly from a given list.

    Parameters
    ----------
    files : pds.Series
        Series of filenames
    tag : str or NoneType
        tag or None (default=None)
    inst_id : str or NoneType
        satellite id or None (default=None)
    coords : dict or NoneType
        Dict keyed by data variable name that stores the coordinate name that
        should be assigned when loading data. If a variable name not provided
        will default to 'RO'. (default=None)

    Returns
    -------
    output : xr.Dataset
        Object containing satellite data

    """
    output = [None] * len(files)
    drop_idx = []

    if coords is None:
        coords = {}

    # Dict to store information about each data variable and data lengths
    # from each file loaded.
    main_dict = {}
    main_dict_len = {}

    # List of all data variables in the file.
    data_var_keys = []

    # Iterate through files and load data
    for i, fname in enumerate(files):
        try:
            # Open file for access.
            data = netCDF4.Dataset(fname)

            # Get list of file attributes, which includes information about
            # where the profile is observed, and store.
            ncattrsList = data.ncattrs()
            file_attrs = {}
            for d in ncattrsList:
                file_attrs[d] = data.getncattr(d)

            # Get a list of all data variables from the first file only.
            if i == 0:
                for key in data.variables.keys():
                    data_var_keys.append(key)
                    main_dict[key] = []
                    main_dict_len[key] = []

            # Load all of the variables in the netCDF.
            for key in data_var_keys:
                # Grab data.
                t_list = data.variables[key][:]

                # Reverse byte order if needed and store.
                if t_list.dtype.byteorder != '=':
                    main_dict[key].append(t_list.byteswap().newbyteorder())
                else:
                    main_dict[key].append(t_list)

                # Store length of data for the file.
                main_dict_len[key].append(len(main_dict[key][-1]))

            output[i] = file_attrs
            data.close()

        except RuntimeError:
            # Some of the files have zero bytes, which causes a read error.
            # Store the index of these zero byte files so they can be dropped.
            drop_idx.append(i)

    # Drop anything that came from the zero byte files.
    drop_idx.reverse()
    for i in drop_idx:
        del output[i]

    # Each GPS occultation has a different number of data points.
    # Generate numpy arrays based upon the largest size.
    for key in main_dict_len.keys():
        main_dict_len[key] = np.max(main_dict_len[key])

    for key in main_dict.keys():
        data_arr = np.full((len(main_dict[key]), main_dict_len[key]), np.nan)
        for i in range(len(main_dict[key])):
            data_arr[i, 0:len(main_dict[key][i])] = main_dict[key][i]

        main_dict[key] = data_arr

    # Collect all simple variable output into a Dataset.
    output = pds.DataFrame(output).to_xarray()
    for key in main_dict:
        if key not in coords:
            coords[key] = 'RO'
        output[key] = (['index', coords[key]], main_dict[key])

    return output


def add_cosmic_time_index(data, tag, level, epoch_name='time'):
    """Add a datetime index for the COSMIC data to a dataset.

    Parameters
    ----------
    data : xr.Dataset
        COSMIC data
    tag : str
        String indicating COSMIC data type
    level : str
        String indicating COSMIC processing level
    epoch_name : str
        Desired epoch name for the time index (default='time')

    Returns
    -------
    data : xr.Dataset
        COSMIC data with updated dimensions

    """
    # Create datetime index.
    utsec = data.hour * 3600.0 + data.minute * 60.0 + data.second

    # Not all profiles are unique within a minute sampling, thus
    # we add a small time offset to ensure unique times. A more consistent
    # offset time could be obtained by parsing the filenames as is done
    # in list files however load isn't passed `format_str`, thus this
    # solution wouldn't work in all cases.
    if level == 'level2' or tag == 'ionphs':
        # Add 1E-5 seconds to time based upon occulting_inst_id and an
        # additional 1E-6 seconds added based upon COSMIC ID.
        # Get COSMIC satellite ID.
        c_id = np.array([snip.values.tolist()[3]
                         for snip in data.fileStamp]).astype(int)
        # Time offset
        if tag != 'ionphs':
            utsec += data.occulting_sat_id * 1.0e-5 + c_id * 1.0e-6
        else:
            utsec += data.occsatId * 1.0e-5 + c_id * 1.0e-6
    else:
        # Construct time out of three different parameters:
        #   duration must be less than 100,000
        #   prn_id is allowed two characters
        #   antenna_id gets one character
        # prn_id and antenna_id alone are not sufficient for a unique time.
        if np.nanmax(data.duration) >= 1.0e5:
            estr = ''.join(('Assumptions for the time shift calculation ',
                            'are not holding. Please contact ',
                            'GeospaceDataManagement developers.'))
            raise ValueError(estr)
        utsec += (data.prn_id * 1.0e-2 + data.duration.astype(int) * 1.0e-6
                  + data.antenna_id * 1.0e-7)

    # Create a time index from the date and time values
    time_index = gdm.utils.time.create_datetime_index(
        year=data.year.values, month=data.month.values,
        day=data.day.values, uts=utsec.values)

    # Ensure there are no conflicts with the epoch name.
    if epoch_name in data:
        # scnlv1 files already have a 2D time variable, it is a conflict.
        data = data.rename({epoch_name: 'profile_time'})

    # Add the time index to the data, using the correct dimension
    time_dim = [key for key in data.sizes if data.sizes[key] == len(time_index)]
    data = data.rename({time_dim[0]: epoch_name})
    data[epoch_name] = ((epoch_name), time_index)

    # Ensure time is increasing.
    data = data.sortby(epoch_name)
    return data


def bin_cosmic_by_alt(data, altitude_bin, altitude_bin_num=300):
    """Bin the COSMIC data by altitude.

    Parameters
    ----------
    data : xr.Dataset
        COSMIC data
    altitude_bin : int
        Number of kilometers to bin altitude profiles by when loading.
        Works for all files except tag='scnlv1', 'podtec', or 'ionphs' as
        `MSL_alt` is required in the file.
    altitude_bin_num : int
        Number of bins to use when binning profile altitude if
        `altitude_bin` is not None. (default=300)

    Returns
    -------
    new_set : xr.Dataset
        Updated dataset with new coordinates

    """
    # Technique depends upon altitude values being in sorted ascending order.
    # First, filter out negative altitudes.
    idx, _, = np.where(data['MSL_alt'] < 0)
    data['MSL_alt'] = data['MSL_alt'].where(data['MSL_alt'] >= 0, other=np.nan)

    # Get all variables/coordinates using same dimensions as MSL_alt and sort.
    msl_dims = data['MSL_alt'].dims
    var_labels = [var for var in data.data_vars if data[var].dims == msl_dims]
    coord_labels = [coord for coord in data.coords
                    if data[coord].dims == msl_dims]

    all_labels = list(var_labels)
    all_labels.extend(coord_labels)

    for var in all_labels:
        if data[var].dims == msl_dims:
            data[var] = (msl_dims, np.take_along_axis(data[var].values, idx,
                                                      axis=1))

    coord_labels.extend(['MSL_bin_alt'])
    all_labels.extend(['MSL_bin_alt'])

    # Normalize and floor actual altitude values by altitude_bin
    bin_alts = np.floor((data['MSL_alt'] / altitude_bin).values)

    # Reconstruct altitude from bin_alts value
    alts = bin_alts * altitude_bin

    # Create array for bounds of each bin that data will be grouped into.
    bin_arr = np.arange(altitude_bin_num + 1)

    # Indexing information mapping which altitude goes to which bin
    dig_bins = np.digitize(bin_alts, bin_arr)

    # Create arrays to store results
    new_coords = {}
    for label in all_labels:
        new_coords[label] = np.full((len(data['time']),
                                     len(bin_arr) - 1), np.nan)

    # Go through each profile and mean values in each altitude bin.
    # Solution inspired by
    # (https://stackoverflow.com/questions/38013778/
    # is-there-any-numpy-group-by-function)
    # However, unique didn't work how I wanted for multi-dimensional
    # array, thus the for loop.
    for i in range(len(data['time'])):
        ans = np.unique(dig_bins[i, :], return_index=True)

        for label in all_labels:
            if label == 'MSL_bin_alt':
                temp_calc = np.split(alts[i, :], ans[1][1:])
            else:
                temp_calc = np.split(data[label].values[i, :], ans[1][1:])
            # Average all values in each bin. Guard against first
            # realized bin being larger than first possible bin.
            ir = dig_bins[i, 0] - 1
            new_coords[label][i, ir:len(temp_calc) + ir] = [
                np.mean(temp_vals)
                for temp_vals in temp_calc][:len(bin_arr) - ir - 1]

    # Create new Dataset with binned data values. First, prep coordinate data.
    coords = {}
    data_vars = {}
    for key in coord_labels:
        coords[key] = (('time', 'RO'), new_coords[key])
    coords['time'] = data['time']

    # Create data_vars input dict
    for key in var_labels:
        data_vars[key] = (('time', 'RO'), new_coords[key])

    # Create new Dataset
    new_set = xr.Dataset(data_vars=data_vars, coords=coords)

    # Copy over other variables
    for key in data.data_vars:
        if key not in all_labels:
            new_set[key] = data[key]

    # Return the new data set
    return new_set


def add_cosmic_metadata(fnames, data, unit_label='units', name_label='name',
                        note_label='notes', fill_label='fill_val'):
    """Load and add meta data to an existing dataset.

    Parameters
    ----------
    fnames : list-like
        List of COSMIC filenames from which metadata may be obtained
    data : xr.Dataset
        Dataset with COSMIC satellite data
    unit_label : str
        Meta data label for units (default='units')
    name_label : str
        Meta data label for name (default='name')
    note_label : str
        Meta data label for notes (default='notes')
    fill_label : str
        Meta data label for fill values (default='fill_val')

    """
    # Use one of the files to pick out meta information
    ind = 0
    repeat = True

    while repeat:
        try:
            fdata = netCDF4.Dataset(fnames[ind])
            ncattrs_list = fdata.ncattrs()
            for dattr in ncattrs_list:
                data[dattr].attrs.update({unit_label: '', name_label: dattr})

            # Save meta data for each variable
            for key in fdata.variables.keys():
                # We don't need to save time meta-data, and this data
                # set may not have renamed it 'profile_time'
                var = 'profile_time' if key == 'time' else key

                if var in fdata.variables.keys():
                    # Save the desired meta data, if present
                    for label in [unit_label, name_label, fill_label]:
                        if label in fdata.variables[key].ncattrs():
                            data[var].attrs[label] = getattr(
                                fdata.variables[key], label)

            repeat = False
        except RuntimeError:
            # File was empty, try the next one by incrementing ind
            ind += 1

        # Leave loop if no files can be loaded
        if repeat and ind == len(fnames):
            repeat = False

    # Check if binning was used and port over metadata.
    if 'MSL_bin_alt' in data.coords:
        data['MSL_bin_alt'].attrs[
            note_label] = 'Binned by GeospaceDataManagement'

    return
