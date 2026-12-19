#!/usr/bin/env python
# Full license can be found in License.md
# Full author list can be found in CITATION.cff
#
# ----------------------------------------------------------------------------
# Original Authors: pysat development team (c) 2016, Russell Stoneback
#
# Modified 2026+
# This is a U.S. government work and not under copyright protection in the U.S.
#
# DISTRIBUTION STATEMENT A: Approved for public release. Distribution is
# unlimited.
# ----------------------------------------------------------------------------
"""Class for single instruments."""

import copy
import datetime as dt
import errno
import functools
import importlib
import inspect
import os
import types
import warnings
import weakref

import numpy as np
import pandas as pds
import xarray as xr

import GeospaceDataManagement as gdm


class Instrument(object):
    """Download, load, manage, modify and analyze science data.

    Parameters
    ----------
    platform : str or NoneType
        Name of instrument platform. If None and `name` is also None, creates an
        Instrument with empty `platform` and `name` attributes. (default=None)
    name : str or NoneType
        Name of instrument. If None and `platform` is also None, creates an
        Instrument with empty `platform` and `name` attributes. (default=None)
    tag : str
        Identifies particular subset of instrument data (default='')
    inst_id : str
        Secondary level of identification, such as spacecraft within a
        constellation platform (default='')
    clean_level : str or NoneType
        Level of data quality. If not provided, will default to the
        setting in `gdm.params['clean_level']`. (default=None)
    update_files : bool or NoneType
        If True, immediately query filesystem for instrument files and store.
        If False, the local files are presumed to be the same. By default,
        this setting will be obtained from `gdm.params` (default=None)
    pad : pandas.DateOffset, dict, or NoneType
        Length of time to pad the begining and end of loaded data for
        time-series processing. Extra data is removed after applying all
        custom functions. Dictionary, if supplied, is simply passed to
        pandas DateOffset. (default=None)
    inst_module : module or NoneType
        Provide instrument module directly, takes precedence over platform/name.
        (default=None)
    data_dir : str
        Directory without sub-directory variables that allows one to
        bypass the directories provided by gdm.params['data_dirs'].  Only
        applied if the directory exists. (default='')
    directory_format : str, function, or NoneType
        Sub-directory naming structure, which is expected to exist or be
        created within one of the `python.params['data_dirs']` directories.
        Variables such as `platform`, `name`, `tag`, and `inst_id` will be
        filled in as needed using python string formatting, if a string is
        supplied. The default directory structure, which is used if None is
        specified, is provided by gdm.params['directory_format'] and is
        typically '{platform}/{name}/{tag}/{inst_id}'. If a function is
        provided, it must take `tag` and `inst_id` as arguments and return an
        appropriate string. (default=None)
    file_format : str or NoneType
        File naming structure in string format.  Variables such as `year`,
        `month`, `day`, etc. will be filled in as needed using python
        string formatting.  The default file format structure is supplied
        in the instrument `list_files` routine. See
        `gdm.utils.files.parse_delimited_filenames` and
        `gdm.utils.files.parse_fixed_width_filenames` for more information.
        The value will be None if not specified by the user at instantiation.
        (default=None)
    temporary_file_list : bool
        If true, the list of Instrument files will not be written to disk
        (default=False)
    strict_time_flag : bool
        If true, gdm will check data to ensure times are unique and
        monotonically increasing (default=True)
    ignore_empty_files : bool
        Flag controling behavior for listing available files. If True, the list
        of files found will be checked to ensure the filesizes are greater than
        zero. Empty files are removed from the stored list of files.
        (default=False)
    custom : list or NoneType
        Input list containing dicts of inputs for `custom_attach` method inputs
        that may be applied or None (default=None)

    Attributes
    ----------
    platform
    name
    tag
    inst_id
    clean_level
    pad
    inst_module
    data_dir
    directory_format
    file_format
    temporary_file_list
    strict_time_flag
    bounds : tuple
        Tuple of datetime objects or filenames indicating bounds for loading
        data, or a tuple of NoneType objects. Users may provide as a tuple or
        tuple of lists (useful for bounds with gaps). The attribute is always
        stored as a tuple of lists for consistency.
    custom_functions : list
        List of functions to be applied by instrument nano-kernel
    custom_args : list
        List of lists containing arguments to be passed to particular
        custom function
    custom_kwargs : list
        List of dictionaries with keywords and values to be passed
        to a custom function
    data : xarray.Dataset
        Class object holding the loaded science data
    date : dt.datetime or NoneType
        Date and time for loaded data, None if no data is loaded
    doy : int or NoneType
        Day of year for loaded data, None if no data is loaded
    files : gdm.Files
        Class to hold and interact with the available instrument files
    kwargs : dict
        Keyword arguments passed to the standard Instrument routines
    kwargs_supported : dict
        Stores all supported keywords for user edification
    kwargs_reserved : dict
        Keyword arguments for reserved method arguments
    load_step : dt.timedelta
        The temporal increment for loading data, defaults to a timestep of one
        day
    meta_labels : list
        Metadata attribute keys present in the data
    today : dt.datetime
        Date and time for the current day in UT
    tomorrow : dt.datetime
        Date and time for tomorrow in UT
    variables : list
        List of loaded data variables
    yesterday : dt.datetime
        Date and time for yesterday in UT
    yr : int or NoneType
        Year for loaded data, None if no data is loaded

    Raises
    ------
    ValueError
        If platform and name are mixture of None and str, an unknown or reserved
         keyword is used, or if `file_format`, `custom`, or `pad` are improperly
         formatted

    Notes
    -----
    GeospaceDataManagement attempts to load the module platform_name.py located
    in the GeospaceDataManagement/instruments directory. This module provides
    the underlying functionality to download, load, and clean instrument data.
    Alternatively, the module may be supplied directly using keyword
    `inst_module`.

    Examples
    --------
    ::

        # 1-second mag field data
        vefi = gdm.Instrument(platform='cnofs', name='vefi', tag='dc_b')
        start = dt.datetime(2009, 1, 1)
        stop = dt.datetime(2009, 1, 2)
        vefi.download(start, stop)
        vefi.load(date=start)
        print(vefi['dB_mer'])

        # 1-second thermal plasma parameters
        ivm = gdm.Instrument(platform='cnofs', name='ivm')
        ivm.download(start, stop)
        ivm.load(2009, 1)
        print(ivm['ionVelmeridional'])

        # Ionosphere profiles from GPS occultation. Enable binning profile
        # data using a constant step-size. Feature provided by the underlying
        # COSMIC support code.
        cosmic = gdm.Instrument('cosmic', 'gps', 'ionprf', altitude_bin=3)
        cosmic.download(start, stop, user=user, password=password)
        cosmic.load(date=start)

        # Nano-kernel functionality enables instrument objects that are
        # 'set and forget'. The functions are always run whenever
        # the instrument load routine is called so instrument objects may
        # be passed safely to other routines and the data will always
        # be processed appropriately.

        # Define custom function to modify Instrument in place.
        def custom_func(inst, opt_param1=False, opt_param2=False):
            # perform calculations and store in new_data
            inst['new_data'] = new_data
            return

        inst = gdm.Instrument('gdm', 'testing')
        inst.custom_attach(custom_func, kwargs={'opt_param1': True})

        # Custom methods are applied to data when loaded.
        inst.load(date=date)

        print(inst['new_data2'])

        # Custom methods may also be attached at instantiation.
        # Create a dictionary for each custom method and associated inputs
        custom_func_1 = {'function': custom_func,
                         'kwargs': {'opt_param1': True}}
        custom_func_2 = {'function': custom_func, 'args'=[True, False]}
        custom_func_3 = {'function': custom_func, 'at_pos'=0,
                         'kwargs': {'opt_param2': True}}

        # Combine all dicts into a list in order of application and execution,
        # although this can be modified by specifying 'at_pos'. The actual
        # order these functions will run is: 3, 1, 2.
        custom = [custom_func_1, custom_func_2, custom_func_3]

        # Instantiate `gdm.Instrument`
        inst = gdm.Instrument(platform, name, inst_id=inst_id, tag=tag,
                              custom=custom)

    """

    # -----------------------------------------------------------------------
    # Define all magic methods

    def __init__(self, platform=None, name=None, tag='', inst_id='',
                 clean_level=None, update_files=None, pad=None,
                 inst_module=None, data_dir='', directory_format=None,
                 file_format=None, temporary_file_list=False,
                 strict_time_flag=True, ignore_empty_files=False, custom=None,
                 **kwargs):
        """Initialize `gdm.Instrument` object."""

        # Set default tag, inst_id, and Instrument module
        self.tag = tag.lower()
        self.inst_id = inst_id.lower()

        self.inst_module = inst_module

        if self.inst_module is None:
            self._assign_inst_module(platform, name)
        else:
            self._assign_platform_name(platform, name)

        # Look to supplied module for instrument functions and non-default
        # attribute values
        self._assign_attrs()

        # Store kwargs, passed to standard routines first
        self._assign_kwargs(kwargs)

        # More reasonable defaults for optional parameters
        self.clean_level = (clean_level.lower() if clean_level is not None
                            else gdm.params['clean_level'])

        # Assign `strict_time_flag`
        self.strict_time_flag = strict_time_flag

        # Assign directory format information, which tells gdm how to look in
        # sub-directories for files.
        if directory_format is not None:
            # `assign_func` sets some instrument defaults, but user inputs
            # take precedence
            self.directory_format = directory_format

        # The value provided by the user or the Instrument may be either
        # a string or a function
        if self.directory_format is not None:
            if callable(self.directory_format):
                self.directory_format = self.directory_format(tag, inst_id)
        else:
            # Value not provided by user or developer. Use stored value.
            self.directory_format = gdm.params['directory_format']

        # Assign the file format string, if provided by user. This enables
        # users to temporarily put in a new string template for files that may
        # not match the standard names obtained from the download routine.
        self._assign_file_format(file_format)

        # Assign an absolute path for files that may not be part of the
        # standard gdm directory structure
        if os.path.isdir(data_dir):
            self.data_dir = data_dir
        else:
            if len(data_dir) > 0:
                gdm.logger.warning("data directory doesn't exist: {:}".format(
                    data_dir))
            self.data_dir = None

        # Assign data to null data
        self._null_data = xr.Dataset(None)
        self._data_library = xr.Dataset
        self.data = self._null_data.copy()

        # Assign the custom functions that are applied on each load call.
        self._assign_custom(custom)

        # Create arrays to store data around loaded day. This enables padding
        # across day breaks with minimal loads
        self._next_data = self._null_data.copy()
        self._next_data_track = []
        self._prev_data = self._null_data.copy()
        self._prev_data_track = []
        self._curr_data = self._null_data.copy()

        # Initialize the padding
        self._assign_pad(pad)

        # Instantiate the Files class
        temporary_file_list = not temporary_file_list

        if ignore_empty_files is None:
            ignore_empty_files = gdm.params['ignore_empty_files']
        if update_files is None:
            update_files = gdm.params['update_files']

        self.files = gdm.Files(self, data_dir=self.data_dir,
                               directory_format=self.directory_format,
                               update_files=update_files,
                               file_format=self.file_format,
                               write_to_disk=temporary_file_list,
                               ignore_empty_files=ignore_empty_files)

        # Set bounds for iteration. `self.bounds` requires the Files class, and
        # setting bounds to (None, None) loads the default bounds.
        self.bounds = (None, None)
        self.date = None
        self._fid = None
        self.yr = None
        self.doy = None
        self._load_by_date = False

        # Start with a daily increment for loading
        self.load_step = dt.timedelta(days=1)

        # Run instrument init function, a basic pass function is used if the
        # user doesn't supply the init function
        self._init_rtn(**self.kwargs['init'])

        return

    def __eq__(self, other):
        """Perform equality check.

        Parameters
        ----------
        other : any
            Other object to compare for equality

        Returns
        -------
        bool
            True if objects are identical, False if they are not.

        """

        # Check if other is the same class (Instrument). Exit early if not.
        if not isinstance(other, self.__class__):
            return False

        # Both should be full or empty
        if self.empty != other.empty:
            return False

        # If data is the same, check other attributes. Partial functions
        # required their own path for equality, string comparisons!
        partial_funcs = ['_init_rtn', '_clean_rtn', '_preprocess_rtn',
                         '_list_files_rtn', '_download_rtn',
                         '_list_remote_files_rtn', '_load_rtn',
                         '_concat_data_rtn']

        # If the type is the same then check everything that is attached to
        # the Instrument object. Includes attributes, methods, variables, etc.
        checks = []
        key_check = list(other.__dict__.keys())
        for key in self.__dict__.keys():
            if key in key_check:
                key_check.pop(key_check.index(key))
                if key not in ['data', '_null_data', '_next_data',
                               '_curr_data', '_prev_data']:
                    if key in partial_funcs or isinstance(
                            self.__dict__[key], dict):
                        # Partial function and dict comparison doesn't work
                        # directly. Use a string comparison instead.
                        try:
                            checks.append(str(self.__dict__[key])
                                          == str(other.__dict__[key]))
                        except AttributeError:
                            # If an item missing a required attribute
                            return False

                    else:
                        checks.append(np.all(self.__dict__[key]
                                             == other.__dict__[key]))
                else:
                    # Data comparison area. Established earlier both have data.
                    checks.append(xr.Dataset.equals(self.data, other.data))
            else:
                # Both objects don't have the same attached objects
                return False

        # Confirm that other Instrument object doesn't have extra terms
        if len(key_check) > 0:
            return False

        # To be equal, all checks must pass
        return np.all(checks)

    def __repr__(self):
        """Print the basic Instrument properties."""

        # Create string for custom attached methods
        cstr = '['
        for func, arg, kwarg in zip(self.custom_functions, self.custom_args,
                                    self.custom_kwargs):
            tstr = "".join(("'function': {sfunc}, 'args': {sargs}, ",
                            "'kwargs': {kargs}"))
            tstr = tstr.format(sfunc=repr(func), sargs=repr(arg),
                               kargs=repr(kwarg))
            cstr = "".join((cstr, '{', tstr, '}, '))
        cstr += ']'

        # Deconstruct the kwargs
        in_kwargs = dict()

        for sort_key in self.kwargs.keys():
            in_kwargs.update(self.kwargs[sort_key])

        # Get the `inst_module` string
        if self.inst_module is None:
            istr = "None"
        else:
            istr = getattr(self.inst_module, "__name__")

        # Create string for other parts Instrument instantiation
        out_str = "".join([
            "GeospaceDataManagement.Instrument(platform='", self.platform,
            "', name='", self.name, "', tag='", self.tag, "', inst_id='",
            self.inst_id, "', clean_level='", self.clean_level,
            "', pad={:}, inst_module=".format(self.pad), istr,
            ", custom=", cstr, ", **{:}".format(repr(in_kwargs)), ")"])

        return out_str

    def __str__(self):
        """Descriptively print the basic Instrument properties."""

        # Get the basic Instrument properties
        output_str = 'GeospaceDataManagement Instrument object\n'
        output_str += '-----------------------\n'
        output_str += "Platform: '{:s}'\n".format(self.platform)
        output_str += "Name: '{:s}'\n".format(self.name)
        output_str += "Tag: '{:s}'\n".format(self.tag)
        output_str += "Instrument id: '{:s}'\n".format(self.inst_id)

        # Print out the data processing information
        output_str += '\nData Processing\n'
        output_str += '---------------\n'
        output_str += "Cleaning Level: '{:s}'\n".format(self.clean_level)
        output_str += 'Data Padding: {:s}\n'.format(self.pad.__str__())

        # Total kwargs passed to each routine.
        num_kwargs = sum([len(self.kwargs[routine].keys())
                          for routine in self.kwargs.keys()])
        if num_kwargs > 0:
            output_str += 'Keyword Arguments Passed: \n'

            for routine in self.kwargs.keys():
                # Only output for routine if kwargs are present.
                if len(self.kwargs[routine].keys()) > 0:
                    output_str += "  To {:s}: \n".format(routine)
                    for key in self.kwargs[routine].keys():
                        output_str += "    '{:s}': {:s}\n".format(
                            key, str(self.kwargs[routine][key]))

        num_funcs = len(self.custom_functions)
        output_str += "Custom Functions: {:d} applied\n".format(num_funcs)
        if num_funcs > 0:
            for i, func in enumerate(self.custom_functions):
                output_str += "    {:d}: {:}\n".format(i, func.__repr__())
                if len(self.custom_args[i]) > 0:
                    ostr = "     : Args={:}\n".format(self.custom_args[i])
                    output_str += ostr
                if len(self.custom_kwargs[i]) > 0:
                    ostr = "     : Kwargs={:}\n".format(self.custom_kwargs[i])
                    output_str += ostr
        output_str += '\n'

        # Print the local file information
        output_str += self.files.__str__()

        # Display loaded data
        output_str += '\n\nLoaded Data Statistics\n'
        output_str += '----------------------\n'
        if not self.empty:
            output_str += 'Date: ' + self.date.strftime('%d %B %Y') + '\n'
            output_str += 'DOY: {:03d}\n'.format(self.doy)
            output_str += 'Time range: '
            output_str += self.index[0].strftime('%d %B %Y %H:%M:%S')
            output_str += ' --- '
            output_str += self.index[-1].strftime('%d %B %Y %H:%M:%S\n')
            output_str += 'Number of Times: {:d}\n'.format(len(self.index))
            output_str += 'Number of variables: {:d}\n'.format(
                len(self.variables))

            output_str += '\nVariable Names:\n'
            output_str += gdm.utils._core.fmt_output_in_cols(self.variables)
        else:
            output_str += 'No loaded data.\n'

        return output_str

    def __getitem__(self, key, data=None):
        """Access data in `gdm.Instrument` object with `xarray.Dataset`.

        Parameters
        ----------
        key : str, tuple, or dict
            Data variable name, tuple with a slice, or dict used to locate
            desired data
        data : xr.Dataset or NoneType
            Desired data object to select from or None to use `data` attribute

        Returns
        -------
        xr.Dataset
            Dataset of with only the desired values

        Raises
        ------
        ValueError
            Data access issues, passed from underlying xarray library, or a
            mismatch of indices and dimensions

        Notes
        -----
        inst['name'] is `inst.data.name`

        Examples
        --------
        ::

            # By name
            inst['name']

            # By position
            inst[row_index, 'name']

            # Slicing by row
            inst[row1:row2, 'name']

            # By Date
            inst[datetime, 'name']

            # Slicing by date, inclusive
            inst[datetime1:datetime2, 'name']

        """
        if data is None:
            data = self.data

        # Find the standard epoch index name(s)
        epoch_names = self._get_epoch_name_from_data(data=data)
        if len(epoch_names) == 0:
            return xr.Dataset(None)

        # Find secondary time indexes that may need to be sliced
        if len(data.indexes) > 1:
            for ind in data.indexes.keys():
                if all([ind != epoch_names[0],
                        data.indexes[ind].dtype
                        == data.indexes[epoch_names[0]].dtype]):
                    epoch_names.append(ind)

        if isinstance(key, tuple):
            if len(key) == 2:
                # Support slicing time, variable name.
                # First, extract just the desired variable(s) before epoch
                # selection.
                if isinstance(key[1], slice):
                    data_subset = data[self.variables[key[1]]]
                else:
                    data_subset = data[key[1]]

                # Build the key indexers, only allowing coordinates to be
                # treated independently.
                # If the input is a tuple, `key[0]` must be linked to the epoch.
                key_dict = {'indexers': {epoch_name: key[0]
                                         for epoch_name in epoch_names}}

                try:
                    # Assume key[0] is an integer
                    return data_subset.isel(**key_dict)
                except (KeyError, TypeError):
                    # Since `key[0]` is not an integer, use the `sel` method.
                    # KeyError raised when key is single datetime.
                    # TypeError raised when key is slice of datetimes.
                    return data_subset.sel(**key_dict)
                except ValueError as verr:
                    # This may be multidimensional indexing, where the
                    # multiple dimensions are contained within an iterable
                    # object.
                    var_name = key[-1]

                    # If this is not true, raise the original error
                    if len(key[0]) != len(self[var_name].dims):
                        raise ValueError(verr)

                    # Construct a dictionary with dimensions as keys and the
                    # indexes to select for each dimension as values
                    indict = dict()
                    for i, dim in enumerate(self[var_name].dims):
                        indict[dim] = key[0][i]

                    return data[var_name][indict]
            else:
                # Multidimensional indexing where the multiple dimensions are
                # not contained within another object
                var_name = key[-1]

                # Ensure the dimensions are appropriate
                if len(key) - 1 != len(self[var_name].dims):
                    raise ValueError("indices don't match data dimensions")

                # Construct a dictionary with dimensions as keys and the
                # indexes to select for each dimension as values
                indict = dict()
                for i, dim in enumerate(self[var_name].dims):
                    indict[dim] = key[i]

                return data[var_name][indict]
        else:
            try:
                # Grab a particular variable by name
                return data[key]
            except (TypeError, KeyError, ValueError):
                # If that didn't work, likely need to use `isel` or `sel`
                # Link key to the epoch.
                key_dict = {'indexers': {epoch_name: key
                                         for epoch_name in epoch_names}}
                try:
                    # Try to get all data variables, but for a subset of time
                    # using integer indexing
                    return data.isel(**key_dict)
                except (KeyError, TypeError):
                    # Try to get a subset of time, using label based indexing
                    try:
                        return data.sel(**key_dict)
                    except KeyError as kerr:
                        if str(kerr).find('Timestamp') >= 0 and len(
                                epoch_names) > 0:
                            # The problem is probably coming from a limited
                            # time range in the ancillery epochs, remove them
                            # from selection
                            gdm.logger.warning(
                                ''.join(['Removing ', repr(epoch_names[1:]),
                                         ' dimensions from data selection']))
                            key_dict = {'indexers': {epoch_names[0]: key}}
                            return data.sel(**key_dict)
                        else:
                            raise kerr

    def __setitem__(self, key, new_data):
        """Set data in `gdm.Instrument` object.

        Parameters
        ----------
        key : str, tuple, dict
            String label, or dict or tuple of indices for new data
        new_data : dict, pandas.DataFrame, or xarray.Dataset
            New data as a dict (assigned with key 'data'), DataFrame, or
            Dataset

        Examples
        --------
        ::

            # Simple assignment
            inst['name'] = newData

            # Assignment with Metadata
            inst['name'] = {'data':new_data,
                            'long_name':long_name,
                            'units':units}

        Raises
        ------
        ValueError
            If underlying data's datetime index not stored as `Epoch` or `time`.
            If tuple not used when assigning dimensions for new multidimensional
            data.

        Warnings
        --------
        If a single new value is set, the value will be broadcast over time.

        """
        new = copy.deepcopy(new_data)

        # xarray format chosen for Instrument object
        if not isinstance(new, dict):
            new = {'data': new}
        in_data = new.pop('data')

        epoch_names = self._get_epoch_name_from_data()
        if len(epoch_names) == 0:
            bad_name = repr(self.index.name) if hasattr(
                self.index, 'name') else "index name not set"
            raise ValueError(''.join((
                'Unsupported time index name [', bad_name,
                '], expects "Epoch" or "time".')))
        else:
            if len(epoch_names) > 1:
                gdm.logger.error("".join(["Multiple standard time index ",
                                          "names found, defaulting to ",
                                          epoch_names[0]]))
            epoch_name = epoch_names[0]

        if isinstance(key, tuple):
            # User provided more than one thing in assignment location
            # something like, index integers and a variable name,
            # self[idx, 'variable'] = stuff
            # or, self[idx1, idx2, idx3, 'variable'] = stuff.
            var_key = key[-1]
            ind_keys = key[:-1]

            # Construct dictionary of dimensions and locations for
            # xarray standards.
            indict = {}
            for i, dim in enumerate(self[var_key].dims):
                if i < len(ind_keys):
                    indict[dim] = ind_keys[i]

            # Try loading using two different methods, using a catch
            try:
                # Try loading as values
                self.data[var_key].loc[indict] = in_data
            except (TypeError, KeyError, IndexError, ValueError):
                # Attempt to use loc, which will currently fail for Python 3.14
                sel_dict = {
                    self.data[var_key].dims[i]: self.data[var_key][
                        self.data[var_key].dims[i]].values[kind]
                    for i, kind in enumerate(ind_keys)}

                try:
                    self.data[var_key].loc[sel_dict] = in_data
                except (ValueError, KeyError, IndexError, TypeError):
                    # Input is probably an integer, get the desired data
                    # through array assignment.  Because the original behaviour
                    # used indices for each dimension instead of paired indices,
                    # we invoke meshgrid to get the full range of index
                    # combinations
                    if np.any([len(gdm.utils.listify(ikeys)) > 0
                               for ikeys in ind_keys]):
                        # Only update if there is something to update
                        sel_dat = self.data[var_key].values.copy()
                        sel_ind = np.meshgrid(ind_keys)
                        sel_dat[sel_ind] = in_data
                        self.data[var_key].values = sel_dat

            # Finish updating by adding meta data
            self.data[var_key].attrs.update(new)

            return
        elif isinstance(key, str):
            # Assigning basic variables
            if isinstance(in_data, (xr.DataArray, tuple)):
                # If xarray or tuple input, take as is
                self.data[key] = in_data
            elif isinstance(in_data, pds.DataFrame):
                # If pandas, convert into xarray
                self.data[key] = in_data.to_xarray()
            elif len(np.shape(in_data)) <= 1:
                # If not an xarray input, but still iterable, then we
                # go through to process the input
                if key in self.variables and (
                        np.shape(in_data) == np.shape(self.data[key])):
                    # The ND input has the same shape as the current data
                    # and can be assigned directly without adjusting the
                    # dimensions. Only works with existing data.
                    self.data[key] = (self.data[key].dims, in_data)
                elif np.shape(in_data) == np.shape(self.index):
                    # 1D input has the correct length for storage along
                    # 'Epoch'.
                    self.data[key] = (epoch_name, in_data)
                elif len(np.shape(in_data)) == 0 or len(in_data) == 1:
                    # Only a single number, or single in iterable.
                    if key in self.variables:
                        # If it already exists, assign as defined.
                        in_data = np.squeeze(in_data)
                        if np.shape(self.data[key]) == np.shape(in_data):
                            self.data[key] = in_data
                        else:
                            raise ValueError(' '.join(('Shape of input',
                                                       'does not match',
                                                       'existing shape of',
                                                       key)))
                    else:
                        # Otherwise broadcast over time.
                        warnings.warn(' '.join(('Input for {:}'.format(key),
                                                'is a single value.',
                                                'Broadcast over epoch.')))
                        in_data = gdm.utils.listify(in_data)
                        self.data[key] = (epoch_name,
                                          in_data * len(self.index))
                elif len(in_data) == 0:
                    # Provided an empty iterable, make everything NaN
                    warnings.warn(' '.join(('Input for {:} is'.format(key),
                                            'empty. Setting to broadcast',
                                            'as NaN over epoch.')))
                    self.data[key] = (epoch_name,
                                      [np.nan] * len(self.index))
                else:
                    raise ValueError(' '.join(('Input for {:}'.format(key),
                                               'does not match expected',
                                               'dimensions. Value not',
                                               'set.')))
            else:
                # Multidimensional input that is not an xarray.  The user
                # needs to provide everything that is required for success.
                # Passes the data through to get appropriate error from
                # xarray.
                self.data[key] = in_data

        elif hasattr(key, '__iter__'):
            # Multiple input strings (keys) are provided, but not in tuple
            # form. Recurse back into this function, setting each input
            # individually.
            for keyname in key:
                self.data[keyname] = in_data[keyname]

        # Attach meta data, if it exists
        if len(new) > 0:
            self.data[key].attrs.update(new)

        return

    def __delitem__(self, key):
        """Delete a key by calling `drop` method.

        Parameters
        ----------
        key : str or list-like
            A data variable, label, or attribute; which are considered in that
            order.

        Raises
        ------
        KeyError
            If all key values are unavailable

        """
        self.drop(key)
        return

    def __iter__(self):
        """Load data for subsequent days or files.

        Default bounds are the first and last dates from files on local system

        Notes
        -----
        Limits of iteration, and iteration type (date/file) set by `bounds`
        attribute

        Examples
        --------
        ::

            inst = gdm.Instrument(platform=platform, name=name, tag=tag)
            start = dt.datetime(2009, 1, 1)
            stop = dt.datetime(2009, 1, 31)
            inst.bounds = (start, stop)
            for loop_inst in inst:
                print('Another day loaded ', loop_inst.date)

        """

        if self._iter_type == 'file':
            width = self._iter_width
            for fname in self._iter_list:
                # Without a copy, a = [inst for inst in inst] leads to
                # every item being the last day loaded.
                # With the copy, behavior is as expected. Making a copy
                # of an empty object is going to be faster than a full one.
                self.data = self._null_data
                local_inst = self.copy()

                # Load range of files. Get location for second file,
                # width of 1 loads only one file.
                nfid = self.files.get_index(fname) + width - 1
                local_inst.load(fname=fname, stop_fname=self.files[nfid])
                yield local_inst

        elif self._iter_type == 'date':
            # Iterate over dates. A list of dates is generated whenever
            # bounds are set.

            if len(self._iter_list) == 0:
                raise IndexError('No dates to iterate over, check bounds')

            for date in self._iter_list:
                # Use a copy trick, starting with null data in object
                self.data = self._null_data
                local_inst = self.copy()

                # Set the user-specified range of dates
                end_date = date + self._iter_width

                # Load the range of dates
                local_inst.load(date=date, end_date=end_date)
                yield local_inst

        # Add last loaded data from local_inst into the original object. Make a
        # copy here to ensure there are no left over references to the
        # `local_inst` object in the loop that would interfere with garbage
        # collection. We don't want to make a copy of underlying data.
        local_inst_data = local_inst.data
        local_inst.data = local_inst._null_data
        self.data = local_inst_data

    # -----------------------------------------------------------------------
    # Define all hidden methods

    def _get_epoch_name_from_data(self, data=None):
        """Get the standard epoch name used in this data object.

        Parameters
        ----------
        data : pds.DataFrame, xr.Dataset, or NoneType
            Desired data object to select from or None to use `data` attribute

        Returns
        -------
        epoch_names : list
            List of standard epoch names included in the data indexes

        """
        # Initalize output
        epoch_names = []

        # If no data is provided, use the Instrument attribute
        if data is None:
            data = self.data

        if hasattr(data, 'indexes'):
            for ind_name in data.indexes:
                if ind_name.lower() in ['epoch', 'time']:
                    epoch_names.append(ind_name)

        return epoch_names

    def _empty(self, data=None):
        """Determine whether or not data has been loaded.

        Parameters
        ----------
        data : NoneType, pds.DataFrame, or xr.Dataset
            Data object. If None, will use `self.data`.

        Returns
        -------
        bool
            True if there is no Instrument data, False if there is data

        """

        # Support easy application to `self.data`
        if data is None:
            if hasattr(self, 'data'):
                data = self.data
            else:
                return True

        if len(data.indexes.keys()) > 0:
            # Check if all of the present keys are empty
            key_empty = []
            for key in data.indexes.keys():
                key_empty.append(len(data.indexes[key]) == 0)
            return all(key_empty)
        else:
            # No keys, therefore empty
            return True

    def _index(self, data=None):
        """Retrieve the time index for the loaded data.

        Parameters
        ----------
        data : NoneType or xr.Dataset
            Data object. If None, use `self.data`.

        Returns
        -------
        index : pds.Series
            Series containing the time indices for the Instrument data

        """
        # Support easy application to `self.data`
        if data is None:
            data = self.data

        epoch_names = self._get_epoch_name_from_data(data=data)

        if len(epoch_names) == 0:
            index = pds.Index([])
        else:
            # Xarray preferred epoch name order is opposite
            index = data.indexes[epoch_names[-1]]

        return index

    def _meta_labels(self, data=None):
        """List of meta data labels assigned to the data variables.

        Parameters
        ----------
        data : NoneType or xr.Dataset
            Data object. If None, will use `self.data`.

        Returns
        -------
        label_list : list
            List of meta labels assigned to data variables, which are not
            required to be assigned to all data variables.

        """
        # Initialize the output
        label_list = list()

        # Support easy application to `self.data`
        if data is None:
            if hasattr(self, 'data'):
                data = self.data
            else:
                return label_list

        # Cycle through all data variable keys
        for dvar in list(data.variables.keys()):
            for akey in list(data[dvar].attrs.keys()):
                if akey not in label_list:
                    label_list.append(akey)

        return label_list

    def _pass_method(*args, **kwargs):
        """Empty default method for updatable Instrument methods."""
        pass

    def _assign_attrs(self):
        """Assign all external instrument attributes to the Instrument object.

        Raises
        ------
        KeyError
            If unknown platform or name supplied
        ImportError
            If there was an error importing the instrument module
        AttributeError
            If a required Instrument method is missing

        Notes
        -----
        methods include:
            init, preprocess, and clean
        functions include:
            load, list_files, download, and list_remote_files, concat_data
        attributes include:
            directory_format, file_format, and multi_file_day
        test attributes include:
            _test_download, _test_download_ci, _new_tests, _password_req, and
            _test_mock_download

        """
        # Declare the standard Instrument methods and attributes
        inst_methods = {'required': ['init', 'clean'],
                        'optional': ['preprocess', 'concat_data']}
        inst_funcs = {'required': ['load', 'list_files', 'download'],
                      'optional': ['list_remote_files']}
        inst_attrs = {'directory_format': None, 'file_format': None,
                      'multi_file_day': False}
        test_attrs = {'_test_download': True, '_test_download_ci': True,
                      '_new_tests': True, '_password_req': False,
                      '_test_mock_download': False}

        # Set method defaults
        self._assign_methods(inst_methods, 'method')

        # Set function defaults
        self._assign_methods(inst_funcs, 'function')

        # Set attribute defaults
        for iattr in inst_attrs.keys():
            setattr(self, iattr, inst_attrs[iattr])

        # Set test defaults
        for iattr in test_attrs.keys():
            setattr(self, iattr, test_attrs[iattr])

        # With no module, the default pass functions are desired and have been
        # assigned already
        if self.inst_module is None:
            return

        # Check if `tag` and `inst_id` are appropriate for the module
        if self.inst_id not in self.inst_module.inst_ids.keys():
            inst_id_str = ', '.join([ikey.__repr__() for ikey
                                     in self.inst_module.inst_ids.keys()])
            estr = ''.join(("'", self.inst_id, "' is not one of the supported ",
                            'inst_ids. Supported inst_ids are: ',
                            inst_id_str, '.'))
            raise ValueError(estr)

        if self.tag not in self.inst_module.inst_ids[self.inst_id]:
            tag_id_str = repr(self.inst_module.inst_ids[self.inst_id]).replace(
                "{", "'inst ID': ['tag'] combinations are: ")
            tag_id_str = tag_id_str.replace("}", "")
            estr = ''.join(("'", self.tag, "' is not one of the supported ",
                            "tags for inst ID ['", self.inst_id, "']. ",
                            'Supported ', tag_id_str))
            raise ValueError(estr)

        # Look for instrument default parameters
        missing = list()
        for iattr in inst_attrs.keys():
            if hasattr(self.inst_module, iattr):
                setattr(self, iattr, getattr(self.inst_module, iattr))
            else:
                missing.append(iattr)

        if len(missing) > 0:
            gdm.logger.debug(''.join(['These Instrument attributes kept ',
                                      'their default values: ', repr(missing)]))

        # Update and check the test suite flags
        self._check_test_attrs(test_attrs)

        return

    def _assign_inst_module(self, platform, name):
        """Assign and import the Instrument sub-module.

        Parameters
        ----------
        platform : str
            String denoting instrument platform
        name : str
            String denoting instrument name

        Raises
        ------
        ImportError
            If instrument sub-module cannot be imported
        KeyError, ValueError
            If an unknown `platform` and `name` combination are supplied

        """
        # Use strings to look up module name
        if (platform is None) and (name is None):
            # Creating "empty" Instrument object with this path
            self.name = ''
            self.platform = ''
            self.inst_module = None
        elif hasattr(platform, 'lower') and hasattr(name, 'lower'):
            self.platform = platform.lower()
            self.name = name.lower()

            if len(self.platform) > 0:
                # Load the module
                try:
                    # Look within GeospaceDataManagement
                    self.inst_module = importlib.import_module(
                        ''.join(('.', self.platform, '_', self.name)),
                        package='GeospaceDataManagement.instruments')
                except ImportError:
                    # Not a native gdm.Instrument. First, get the supporting
                    # instrument module from the gdm registry.
                    user_modules = gdm.params['user_modules']
                    if self.platform not in user_modules.keys():
                        raise KeyError('unknown platform supplied: {:}'.format(
                            self.platform))

                    if self.name not in user_modules[self.platform].keys():
                        raise KeyError(''.join([
                            'unknown name supplied: ', self.name,
                            ' not assigned to the ', self.platform,
                            ' platform']))

                    mod = user_modules[self.platform][self.name]

                    # Import the registered module. Though modules are checked
                    # to ensure they may be imported when registered, something
                    # may have changed on the system since it was originally
                    # checked.
                    try:
                        self.inst_module = importlib.import_module(mod)
                    except ImportError as ierr:
                        estr = ''.join(('unable to locate or import module for',
                                        ' platform ', self.platform, ', name ',
                                        self.name))
                        gdm.logger.error(estr)
                        raise ImportError(ierr)
            else:
                # Assign defaults since string is empty
                self.inst_module = None
        else:
            raise ValueError(' '.join(('Inputs platform and name must both',
                                       'be strings, or both None.')))
        return

    def _assign_methods(self, func_dict, pass_type):
        """Assign functions from a sub-module as Instrument methods.

        Parameters
        ----------
        func_dict : dict
            Dict with keys 'required' and 'optional' and values as a list
            of the function names to assign.
        pass_type : str
            String specifying 'function' or 'method'

        Raises
        ------
        KeyError
            If unknown platform or name supplied
        ImportError
            If there was an error importing the instrument module
        AttributeError
            If a required Instrument method is missing

        """
        # Set method defaults
        for mname in [mm for val in func_dict.values() for mm in val]:
            local_name = _kwargs_keys_to_func_name(mname)
            setattr(self, local_name, self._pass_method
                    if pass_type.lower() == 'method' else _pass_func)

        # With no module, the default pass functions are desired and have been
        # assigned already
        if self.inst_module is None:
            return

        # Assign the Instrument methods
        missing = list()
        for mstat in func_dict.keys():
            for mname in func_dict[mstat]:
                if hasattr(self.inst_module, mname):
                    local_name = _kwargs_keys_to_func_name(mname)

                    if pass_type.lower() == 'method':
                        # Remote functions are not attached as methods unless
                        # cast that way, specifically
                        # https://stackoverflow.com/questions/972/
                        #         adding-a-method-to-an-existing-object-instance
                        local_method = types.MethodType(
                            getattr(self.inst_module, mname), self)
                    else:
                        local_method = getattr(self.inst_module, mname)

                    # Both methods and functions may now be attached
                    setattr(self, local_name, local_method)
                else:
                    missing.append(mname)
                    if mstat == "required":
                        raise AttributeError("".join([
                            'A `', mname, '` ', pass_type,
                            ' is required for every Instrument']))

        if len(missing) > 0:
            gdm.logger.debug('Missing Instrument {:}: {:}'.format(
                pass_type, missing))

        return

    def _assign_pad(self, pad):
        """Assign the pad attribute using the supplied input.

        Parameters
        ----------
        pad :  pds.DateOffset, dict, or NoneType
            Length of time to pad the begining and end of loaded data for
            time-series processing. Extra data is removed after applying all
            custom functions. Dictionary, if supplied, is simply passed to
            pds.DateOffset.

        Raises
        ------
        TypeError
            If the input is of an unsupported type

        """
        if isinstance(pad, (dt.timedelta, pds.DateOffset)) or pad is None:
            self.pad = pad
        elif isinstance(pad, dict):
            self.pad = pds.DateOffset(**pad)
        else:
            raise TypeError(' '.join(['pad must be a dict, NoneType,',
                                      'datetime.timedelta, or',
                                      'pandas.DateOffset instance.']))
        return

    def _assign_platform_name(self, platform, name):
        """Assign the platform and name using the instrument module.

        Parameters
        ----------
        platform : str
            String denoting instrument platform
        name : str
            String denoting instrument name

        Raises
        ------
        AttributeError
            If the Instrument module is missing `platform` or `name`

        """
        # User has provided a module, assign platform and name here
        for iattr in ['platform', 'name']:
            if hasattr(self.inst_module, iattr):
                setattr(self, iattr,
                        getattr(self.inst_module, iattr).lower())
            else:
                raise AttributeError(
                    ''.join(['Supplied module {:}'.format(self.inst_module),
                             ' is missing required attribute: ', iattr]))

        # Check for consistency if user supplied a platform or name
        if isinstance(platform, str) and platform.lower() != self.platform:
            warnings.warn("".join(("inst_module supplied along with platform. ",
                                   "Defaulting to inst_module specification: ",
                                   "platform = ", self.inst_module.platform,
                                   ", not platform = ", platform)),
                          stacklevel=2)

        if isinstance(name, str) and name.lower() != self.name:
            warnings.warn("".join(("inst_module supplied along with name. ",
                                   "Defaulting to inst_module specification: ",
                                   "name = ", self.inst_module.name,
                                   ", not name =", name)), stacklevel=2)

        return

    def _assign_kwargs(self, kwargs):
        """Assign the standard and custom kwargs to the Instrument.

        Parameters
        ----------
        kwargs : dict
            Keyword arguments passed to the Instrument upon instantiation

        Raises
        ------
        ValueError
            If a reserved or unknown kwarg is supplied

        """
        # Store kwargs, passed to standard routines first
        self.kwargs = {}
        self.kwargs_supported = {}
        self.kwargs_reserved = _reserved_keywords.copy()
        saved_keys = []

        # Expected function keywords
        exp_keys = ['list_files', 'load', 'preprocess', 'download',
                    'list_remote_files', 'clean', 'init', 'concat_data']
        for fkey in exp_keys:
            func_name = _kwargs_keys_to_func_name(fkey)
            func = getattr(self, func_name)

            # Get dict of supported keywords and values
            default_kwargs = _get_supported_keywords(func)

            # Confirm there are no reserved keywords present
            for kwarg in kwargs.keys():
                if kwarg in self.kwargs_reserved:
                    estr = ''.join(('Reserved keyword "', kwarg, '" is not ',
                                    'allowed at instantiation.'))
                    raise ValueError(estr)

            # Check if kwargs are in list
            good_kwargs = [ckey for ckey in kwargs.keys()
                           if ckey in default_kwargs]

            # Store appropriate user supplied keywords for this function
            self.kwargs[fkey] = {gkey: kwargs[gkey] for gkey in good_kwargs}

            # Store all supported keywords for user edification
            self.kwargs_supported[fkey] = default_kwargs

            # Store keys to support check that all user supplied
            # keys are used.
            saved_keys.extend(default_kwargs.keys())

        # Test for user supplied keys that are not used
        missing_keys = []
        for custom_key in kwargs:
            if custom_key not in saved_keys and (custom_key not in exp_keys):
                missing_keys.append(custom_key)

        if len(missing_keys) > 0:
            raise ValueError('unknown keyword{:s} supplied: {:}'.format(
                '' if len(missing_keys) == 1 else 's', missing_keys))

        return

    def _assign_file_format(self, file_format):
        """Assign the file format.

        Parameters
        ----------
        file_format : str or NoneType
            File naming structure in string format.  Variables such as `year`,
            `month`, `day`, etc. will be filled in as needed using python
            string formatting.  The default file format structure is supplied
            in the instrument `list_files` routine. See
            `gdm.utils.files.parse_delimited_filenames` and
            `gdm.utils.files.parse_fixed_width_filenames` for more information.

        Raises
        ------
        ValueError
            If the supplied string is the wrong format.

        """
        # Assign the file format string, if provided by user. This enables
        # users to temporarily put in a new string template for files that may
        # not match the standard names obtained from the download routine.
        if file_format is not None:
            self.file_format = file_format

            # Check to make sure value is reasonable and is an iterable string
            if isinstance(self.file_format, str):
                if any([self.file_format.find("{") < 0,
                        self.file_format.find("}") < 0]):
                    raise ValueError(''.join(['Supplied format string must be ',
                                              'iterable string with key ',
                                              'formatting [{',
                                              self.file_format, '}]']))
            else:
                raise ValueError(''.join(['Supplied format string must be ',
                                          'iterable string',
                                          '[{:}]'.format(self.file_format)]))
        return

    def _assign_custom(self, custom):
        """Assign the custom functions, args, and kwargs.

        Parameters
        ----------
        custom : list or NoneType
            Input list containing dicts of inputs for `custom_attach` method
            inputs that may be applied or None

        """
        # Initialize the list of custom functions, args, and kwargs
        self.custom_functions = []
        self.custom_args = []
        self.custom_kwargs = []

        # Process provided user input for custom methods, if provided.
        if custom is not None:
            # Required keys.
            req_key = 'function'

            for cust in custom:
                # Check if required keys present in input.
                if req_key not in cust:
                    estr = ''.join(('Input dict to custom is missing the ',
                                    'required key: ', req_key))
                    raise ValueError(estr)

                # Set the custom kwargs
                cust_kwargs = {ckey: cust[ckey] for ckey in cust.keys()
                               if ckey != req_key}

                # Inputs have been checked, add to Instrument object.
                self.custom_attach(cust['function'], **cust_kwargs)
        return

    def _check_test_attrs(self, test_attrs):
        """Update the assigned test attributes to have the desired flags.

        Parameters
        ----------
        test_attrs : dict
            Dictionary with hidden Instrument attributes used in the test suite

        """
        missing = list()
        for iattr in test_attrs.keys():
            # Check and see if this instrument has the desired test flag
            if hasattr(self.inst_module, iattr):
                local_attr = getattr(self.inst_module, iattr)

                # Test to see that this attribute is set for the desired
                # `inst_id` and `tag`
                if self.inst_id in local_attr.keys():
                    if self.tag in local_attr[self.inst_id].keys():
                        # Update the test attribute value
                        setattr(self, iattr, local_attr[self.inst_id][self.tag])
                    else:
                        missing.append(iattr)
                else:
                    missing.append(iattr)
            else:
                missing.append(iattr)

        if len(missing) > 0:
            gdm.logger.debug(''.join(['These Instrument test attributes',
                                      'kept their default values: ',
                                      repr(missing)]))
        return

    def _concat_data(self, new_data, fill_label='fill_val', **kwargs):
        """Concatonate Datasets using the standard method.

        Parameters
        ----------
        new_data : xarray.Dataset or list-like of such objects
            New data objects to be concatonated
        fill_label : str
            Meta data label for fill values (default='fill_val')
        **kwargs : dict
            Optional keyword arguments passed to xr.concat

        """
        # There is no custom concat function, use the GeospaceDataManagement
        # standard method. Start by ensuring the dimensions are equal.
        equal_dims = True
        idat = 0
        while idat < len(new_data) - 1 and equal_dims:
            if new_data[idat].sizes != new_data[idat + 1].sizes:
                equal_dims = False
            idat += 1

        if not equal_dims:
            # Update the dimensions, padding data where necessary
            new_data = gdm.utils.coords.expand_xarray_dims(
                new_data, exclude_dims=[self.index.name],
                fill_label=fill_label)

        # Specify the dimension, if not otherwise specified
        if 'dim' not in kwargs:
            kwargs['dim'] = self.index.name

        # Assign the concatenated data to the instrument
        self.data = xr.concat(new_data, **kwargs)
        return

    def _load_data(self, date=None, fid=None, inc=None, load_kwargs=None):
        """Load data for an instrument on given date or filename index.

        Parameters
        ----------
        date : dt.datetime or NoneType
            File date (default=None)
        fid : int or NoneType
            Filename index value (default=None)
        inc : dt.timedelta, int, or NoneType
            Increment of files or dates to load, starting from the
            root date or fid (default=None)
        load_kwargs : dict or NoneType
            Dictionary of keywords that may be options for specific instruments.
            If None, uses `self.kwargs['load']`. (default=None)

        Returns
        -------
        data : pds.DataFrame or xr.Dataset
            Data, optionally with meta data

        Raises
        ------
        ValueError
            If both `date` and `fid` are None, or if `inc` left unspecified

        """
        # Set default `load_kwargs`
        if load_kwargs is None:
            load_kwargs = copy.deepcopy(self.kwargs['load'])

        if inc is None:
            raise ValueError('Must supply value for `inc`.')

        date = gdm.utils.time.filter_datetime_input(date)

        # Get the filenames that should be loaded
        if fid is not None:
            # Get filename based off of index value. Inclusive loading on
            # filenames per construction below.
            fname = self.files[fid:(fid + inc + 1)]
        elif date is not None:
            fname = self.files[date:(date + inc)]
        else:
            raise ValueError('Must supply either a date or file id number.')

        # If there are files to load, do it here
        if len(fname) > 0:
            load_fname = [os.path.join(self.files.data_path, f) for f in fname]
            try:
                data = self._load_rtn(load_fname, tag=self.tag,
                                      inst_id=self.inst_id, **load_kwargs)
                bad_datetime = False
            except pds.errors.OutOfBoundsDatetime:
                bad_datetime = True
                data = self._null_data.copy()
        else:
            bad_datetime = False
            data = self._null_data.copy()

        # Check the loaded data and ensure it is the correct type
        data = self._check_loaded_data(data, fname, date, bad_datetime)
        return data

    def _check_loaded_data(self, data, fname, date, bad_datetime):
        """Check the data type after it is loaded.

        Parameters
        ----------
        data : pds.DataFrame or xr.Dataset
            Data, optionally with meta data
        fname : pds.DataFrame
            DataFrame of filenames
        date : dt.datetime or NoneType
            File date (default=None)
        bad_datetime : bool
            Flag indicating whether or not the timestamps are good

        Returns
        -------
        data : xr.Dataset
            Data, optionally with meta data

        Raises
        ------
        TypeError
            If the loaded data cannot be coerced into the desired type

        """
        # Initialize the logging output string
        output_str = '{platform} {name} {tag} {inst_id}'
        output_str = output_str.format(platform=self.platform, name=self.name,
                                       tag=self.tag, inst_id=self.inst_id)

        # Check that data are the data types we expect
        if not isinstance(data, self._data_library) and hasattr(
                data, 'to_xarray'):
            # If possible, try to convert to xarray
            data = data.to_xarray()

        if not isinstance(data, self._data_library):
            raise TypeError(' '.join(('Data returned by instrument load',
                                      'routine must be a',
                                      repr(self._data_library),
                                      'and not', repr(type(data)))))

        # Let user know whether or not data was returned
        if len(data.indexes) > 0:
            if date is not None:
                output_str = ' '.join(('Returning', output_str, 'data for',
                                       date.strftime('%d %B %Y')))
            else:
                output_str = ' '.join(('Returning', output_str, 'data from',
                                       fname.iloc[0]))
                if len(fname) > 1:
                    output_str = ' '.join((output_str, '::', fname.iloc[-1]))
        else:
            # There was no data signal
            if date is not None:
                if bad_datetime:
                    output_str = ' '.join(('Bad datetime for', output_str,
                                           date.strftime('%d %B %Y')))
                else:
                    output_str = ' '.join(('No', output_str, 'data for',
                                           date.strftime('%d %B %Y')))
            else:
                output_str = ' '.join(('No', output_str))
                if len(fname) == 0:
                    output_str = ' '.join((output_str, 'valid filenames found'))
                else:
                    output_str = ' '.join((output_str, 'data for', fname[0]))
                    if len(fname) > 1:
                        output_str = ' '.join((output_str, '::', fname[-1]))

        # Remove extra spaces, if any are present
        output_str = " ".join(output_str.split())
        gdm.logger.info(output_str)

        return data

    def _load_next(self, load_kwargs=None):
        """Load the next days data (or file) without incrementing the date.

        Parameters
        ----------
        load_kwargs : dict or NoneType
            Dictionary of keywords that may be options for specific instruments.
            If None, uses `self.kwargs['load']`. (default=None)

        Returns
        -------
        data : pds.DataFrame or xr.Dataset
            gdm data

        Notes
        -----
        Repeated calls will not advance date/file and will produce the same
        data.

        Uses info stored in object to either increment the date,
        or the file. Looks for `self._load_by_date` flag.

        """
        load_data_kwargs = {'inc': self.load_step, 'load_kwargs': load_kwargs}

        if self._load_by_date:
            load_data_kwargs['date'] = self.date + self.load_step
        else:
            load_data_kwargs['fid'] = self._fid + self.load_step + 1

        return self._load_data(**load_data_kwargs)

    def _load_prev(self, load_kwargs=None):
        """Load the previous days data (or file) without decrementing the date.

        Parameters
        ----------
        load_kwargs : dict or NoneType
            Dictionary of keywords that may be options for specific instruments.
            If None, uses `self.kwargs['load']`. (default=None)

        Returns
        -------
        data : pds.DataFrame or xr.Dataset
            gdm data

        Notes
        -----
        Repeated calls will not decrement date/file and will produce the same
        data

        Uses info stored in object to either decrement the date,
        or the file. Looks for `self._load_by_date` flag.

        """
        load_data_kwargs = {'inc': self.load_step, 'load_kwargs': load_kwargs}

        if self._load_by_date:
            load_data_kwargs['date'] = self.date - self.load_step
        else:
            load_data_kwargs['fid'] = self._fid - self.load_step - 1

        return self._load_data(**load_data_kwargs)

    def _next_date(self, verify_pad=False):
        """Iterate forward through the data loaded in Instrument object by date.

        Parameters
        ----------
        verify_pad : bool
            Passed to `self.load()`. If True, then padded data within
            the load method will be retained. (default=False)

        Notes
        -----
        If there were no previous calls to load then the first day will be
        loaded. The bounds of iteration are set by the `bounds` attribute.

        """
        if self.date is not None:
            # Data is already loaded in `.data`
            idx, = np.where(self.date == self._iter_list)
            if len(idx) == 0:
                estr = ''.join(('Unable to find loaded date in the supported ',
                                'iteration list. Please check the Instrument ',
                                'bounds, `self.bounds` for supported iteration',
                                'ranges.'))
                raise StopIteration(estr)
            elif idx[-1] >= len(self._iter_list) - 1:
                # Gone too far!
                raise StopIteration('Outside the set date boundaries.')
            else:
                # Not going past the last day, safe to move forward
                date = self._iter_list[idx[0] + 1]
                end_date = date + self._iter_width
        else:
            # No data currently loaded, start at the beginning
            date = self._iter_list[0]
            end_date = date + self._iter_width

        # Perform load
        self.load(date=date, end_date=end_date, verifyPad=verify_pad)
        return

    def _next_file(self, verify_pad=False):
        """Iterate forward through the data loaded in Instrument object by file.

        Parameters
        ----------
        verify_pad : bool
            Passed to `self.load()`. If True, then padded data within
            the load method will be retained. (default=False)

        Notes
        -----
        If there were no previous calls to load then the first file will be
        loaded. The bounds of iteration are set by the `bounds` attribute.

        """
        if self._fid is not None:
            # Data already loaded in `.data`. Step size is always accounted
            # for in the list of files. Get location of current file in
            # iteration list.
            idx = None
            fname = self.files[self._fid]
            for i, name in enumerate(self._iter_list):
                if name == fname:
                    idx = i
                    break

            if idx is None:
                estr = ''.join(('Unable to find loaded filename in the ',
                                'supported iteration list. Please check the ',
                                'Instrument bounds, `self.bounds` for ',
                                'supported iteration ranges.'))
                raise StopIteration(estr)
            elif idx >= len(self._iter_list) - 1:
                raise StopIteration('Outside the set file boundaries.')

            fname = self._iter_list[idx + 1]
        else:
            # No data loaded yet, start with the first file
            fname = self._iter_list[0]

        # Get location for second file. Note a width of 1 loads single file.
        # Load range of files.
        nfid = self.files.get_index(fname) + self._iter_width - 1
        self.load(fname=fname, stop_fname=self.files[nfid],
                  verifyPad=verify_pad)
        return

    def _prev_date(self, verify_pad=False):
        """Iterate backwards through the data in Instrument object by date.

        Parameters
        ----------
        verify_pad : bool
            Passed to `self.load()`. If True, then padded data within
            the load method will be retained. (default=False)

        Notes
        -----
        If there were no previous calls to load then the first day will be
        loaded. Bounds of iteration and iteration type are set by `self.bounds`.

        """
        if self.date is not None:
            # Some data has already been loaded in `self.data`
            idx, = np.where(self._iter_list == self.date)
            if len(idx) == 0:
                estr = ''.join(('Unable to find loaded date in the supported ',
                                'iteration list. Please check the Instrument ',
                                'bounds, `self.bounds` for supported iteration',
                                'ranges.'))
                raise StopIteration(estr)
            elif idx[0] == 0:
                # We have gone too far!
                raise StopIteration('Outside the set date boundaries.')
            else:
                # Not on first day, safe to move backward
                date = self._iter_list[idx[0] - 1]
                end_date = self._iter_list[idx[0] - 1] + self._iter_width
                self.load(date=date, end_date=end_date, verifyPad=verify_pad)
        else:
            # No data currently loaded, start at the end
            end_date = self._iter_list[-1] + self._iter_width
            date = self._iter_list[-1]
            self.load(date=date, end_date=end_date, verifyPad=verify_pad)

        return

    def _prev_file(self, verify_pad=False):
        """Iterate backwards through the data in Instrument object by file.

        Parameters
        ----------
        verify_pad : bool
            Passed to `self.load()`. If True, then padded data within
            the load method will be retained. (default=False)

        Notes
        -----
        If there were no previous calls to load then the first file will be
        loaded. Bounds of iteration and iteration type are set by `self.bounds`.

        """
        if self._fid is not None:
            # Find location of the desired file, recall that step size is
            # already accounted for when createing the iteration file list
            idx = None
            fname = self.files[self._fid]
            for i, name in enumerate(self._iter_list):
                if name == fname:
                    idx = i
                    break

            if idx is None:
                estr = ''.join(('Unable to find loaded filename in the ',
                                'supported iteration list. Please check the ',
                                'Instrument bounds, `self.bounds` for',
                                ' supported iteration ranges.'))
                raise StopIteration(estr)
            elif idx == 0:
                raise StopIteration('Outside the set file boundaries.')

            fname = self._iter_list[idx - 1]
        else:
            fname = self._iter_list[-1]

        nfid = self.files.get_index(fname) + self._iter_width - 1
        self.load(fname=fname, stop_fname=self.files[nfid],
                  verifyPad=verify_pad)

        return

    def _set_load_parameters(self, date=None, fid=None):
        """Set the necesssary load attributes.

        Sets `self._load_by_date`, `self.date`, `self._fid`, `self.yr`, and
        `self.doy`

        Parameters
        ----------
        date : dt.datetime.date or NoneType
            File date (default=None)
        fid : int or NoneType
            Filename index value (default=None)

        """
        # Filter supplied data so that it is only year, month, and day and
        # then store as part of instrument object.  Filtering is performed
        # by the class property `self.date`.
        self.date = date
        self._fid = fid

        if date is not None:
            year, doy = gdm.utils.time.getyrdoy(date)
            self.yr = year
            self.doy = doy
            self._load_by_date = True
        else:
            self.yr = None
            self.doy = None
            self._load_by_date = False
        return

    def _get_var_type_code(self, coltype):
        """Determine the two-character type code for a given variable type.

        Parameters
        ----------
        coltype : type or np.dtype
            The type of the variable

        Returns
        -------
        str
            The variable type code for the given type

        Raises
        ------
        TypeError
            When coltype is unknown

        Notes
        -----
        Understands np.dtype, numpy int, uint, and float variants, and
        str subclasses

        """
        # Define the type information
        var_types = {np.int64: 'i8', np.int32: 'i4', np.int16: 'i2',
                     np.int8: 'i1', np.uint64: 'u8', np.uint32: 'u4',
                     np.uint16: 'u2', np.uint8: 'u1', np.float64: 'f8',
                     np.float32: 'f4', np.datetime64: 'i8'}

        try:
            str_types = [str, np.str_, np.bytes_, np.dtypes.StrDType,
                         np.dtypes.StringDType, np.dtypes.BytesDType,
                         pds.StringDtype]
        except AttributeError:
            # TODO(#1) np.dtypes not introduced until somewhere around
            #  numpy version 1.25
            str_types = [str, np.str_, np.bytes_, pds.StringDtype]

        if isinstance(coltype, np.dtype):
            var_type = coltype.kind + str(coltype.itemsize)
            return var_type
        else:
            if coltype in var_types.keys():
                return var_types[coltype]
            elif coltype in str_types or (hasattr(coltype, 'type')
                                          and coltype.type in str_types):
                return 'S1'
            elif issubclass(coltype, str):
                return 'S1'
            else:
                raise TypeError('Unknown Variable Type {:}'.format(
                    repr(coltype)))

    def _get_data_info(self, data):
        """Support file writing by determining data type and other options.

        Parameters
        ----------
        data : pandas object
            Data to be written

        Returns
        -------
        data : pandas object
            Data that was supplied, reformatted if necessary
        data_type : type or dtype
            Type for data values
        datetime_flag : bool
            True if data is np.datetime64, False otherwise

        """
        # Get the data type
        data_type = data.dtype

        # Check for object type
        if data_type != np.dtype('O'):
            # Simple data, not an object
            if data_type == np.dtype('<M8[ns]'):
                data_type = np.int64
                datetime_flag = True
            elif data_type == np.dtype('<U4'):
                data_type = str
                datetime_flag = False
            elif hasattr(data_type, 'type'):
                data_type = data_type.type
                datetime_flag = False
            else:
                datetime_flag = False
        else:
            # We're dealing with a more complicated object. Iterate
            # over elements until we hit something that is something,
            # and not NaN.
            data_type = type(data.iloc[0])
            for i in np.arange(len(data)):
                if len(data.iloc[i]) > 0:
                    data_type = type(data.iloc[i])
                    if not isinstance(data_type, float) \
                            or (not isinstance(data_type, np.floating)):
                        break
            datetime_flag = False

        return data, data_type, datetime_flag

    def _get_file_freq(self):
        """Calculate the desired file frequency based on the index."""
        # Start with the default
        file_freq = '1D'

        # If a file frequency is specified, try and use that instead
        if hasattr(self.files.files.index, "freqstr"):
            if self.files.files.index.freqstr is None:
                if len(self.files.files.index) > 1:
                    # The frequency needs to be calculated
                    file_freq = gdm.utils.time.calc_freq(
                        self.files.files.index)
            else:
                # Update using a valid frequency string
                file_freq = self.files.files.index.freqstr

            # Force minimum file frequency to be 1D
            common_dt = pds.to_datetime("2000-01-01")
            min_freq_dt = common_dt + pds.tseries.frequencies.to_offset('1D')
            file_freq_dt = common_dt + pds.tseries.frequencies.to_offset(
                file_freq)
            if file_freq_dt < min_freq_dt:
                file_freq = '1D'

        return file_freq

    def _set_bounds_no_times(self, file_freq):
        """Set the bounds attributes without any time constraints.

        Parameters
        ----------
        file_freq : str
            String in pandas format specifying the file frequency.

        """
        # Set default using first and last file date
        self._iter_start = [self.files.start_date]
        self._iter_stop = [self.files.stop_date]
        self._iter_type = 'date'

        # Set the hidden iteration parameters if not specified
        if self._iter_step is None:
            self._iter_step = file_freq

        if self._iter_width is None:
            self._iter_width = pds.tseries.frequencies.to_offset(file_freq)

        if self._iter_start[0] is not None:
            # There are files. Use those dates.
            ustops = [istop - self._iter_width
                      + pds.tseries.frequencies.to_offset(self._iter_step)
                      for istop in self._iter_stop]
            ufreq = self._iter_step
            self._iter_list = gdm.utils.time.create_date_range(
                self._iter_start, ustops, freq=ufreq)
        else:
            # Instrument has no files
            self._iter_list = []

        return

    def _set_bounds_times(self, start, stop):
        """Set the bounds start and stop attributes with time constraints.

        Parameters
        ----------
        start : value-like or list-like
            Provided start values
        stop : value-like or list-like
            Provided paired stop values

        Raises
        ------
        ValueError
            If `start` and `stop` don't have the same number of elements and
            the same types

        """
        # User provided some inputs, ensure always a 1D list
        self._iter_start = gdm.utils.listify(start)
        self._iter_stop = gdm.utils.listify(stop)

        # Check equal number of elements
        if len(self._iter_start) != len(self._iter_stop):
            raise ValueError(
                'Both start and stop must have the same number of elements')

        # Check everything is the same type
        for lstart, lstop in zip(self._iter_start, self._iter_stop):
            if not isinstance(lstart, type(lstop)) or not isinstance(
                    lstart, type(self._iter_start[0])):
                # Method allows for inputs like inst.bounds = (start, None)
                # and bounds will fill the `None` with actual start or stop.
                # Allow for a Nonetype only if length is one.
                if len(self._iter_start) == 1 and (start is None):
                    # We are good on type change, start is None, no error
                    break
                elif len(self._iter_stop) == 1 and (stop is None):
                    # We are good on type change, stop is None, no error
                    break
                raise ValueError(
                    'Start and stop items must all be of the same type')

        return

    def _set_bounds_file(self, file_freq):
        """Set the bounds attributes using file names.

        Parameters
        ----------
        file_freq : str
            String in pandas format specifying the file frequency.

        Raises
        ------
        ValueError
            If boundary starting and stoping files are not in increasing time
            order

        """
        # One of the inputs is a string
        self._iter_type = 'file'

        # The starting and stoping values may either be a string with a filename
        # or None. Replace any NoneTypes with the first or last filename, as
        # appropriate.
        if self._iter_start[0] is None:
            self._iter_start = [self.files[0]]

        if self._iter_stop[0] is None:
            self._iter_stop = [self.files[-1]]

        # Default step size
        if self._iter_step is None:
            self._iter_step = 1

        if type(self._iter_step) not in [int, np.int32, np.int64]:
            # Convert from a frequency string to an index
            soff = pds.tseries.frequencies.to_offset(self._iter_step)
            foff = pds.tseries.frequencies.to_offset(file_freq)
            self._iter_step = int(soff.n / foff.n)

        # Default window size
        if self._iter_width is None:
            self._iter_width = 1

        self._iter_list = []
        for istart, istop in zip(self._iter_start, self._iter_stop):
            # Ensure istart begins before istop. Get the index of
            # the file start/stop times from main file list.
            start_idx = self.files.get_index(istart)
            stop_idx = self.files.get_index(istop)
            if stop_idx < start_idx:
                estr = ''.join(('Bounds must be in increasing date order. ',
                                istart, ' occurs after ', istop))
                raise ValueError(estr)

            # Account for width of load. Don't extend past bound.
            stop_idx = stop_idx - self._iter_width + 1

            # Stop index is exclusive when called this way, pad by 1
            itemp = self.files.files.values[start_idx:(stop_idx + 1)]

            # Downselect based on step size
            itemp = itemp[::self._iter_step]
            self._iter_list.extend(itemp)

        return

    def _set_bounds_date(self, file_freq):
        """Set the bounds attributes using dates.

        Parameters
        ----------
        file_freq : str
            String in pandas format specifying the file frequency.

        Raises
        ------
        ValueError
            If any start dates occur after a paired stop date.

        """
        self._iter_type = 'date'

        # Start and stop dates on `self.files` are already filtered to
        # include only year, month, and day
        if self._iter_start[0] is None:
            self._iter_start = [self.files.start_date]

        if self._iter_stop[0] is None:
            self._iter_stop = [self.files.stop_date]

        # Default step size
        if self._iter_step is None:
            self._iter_step = file_freq

        # Default window size
        if self._iter_width is None:
            self._iter_width = pds.tseries.frequencies.to_offset(file_freq)

        # Identify start/stop pairings that lie outside of the file list
        good_bounds = list()
        for i, start in enumerate(self._iter_start):
            # Check that the inputs are in a reasonable order
            if start > self._iter_stop[i]:
                estr = ''.join(('Bounds must be set in increasing date order. ',
                                start.strftime('%d %B %Y'), ' is later than ',
                                self._iter_stop[i].strftime('%d %B %Y')))
                raise ValueError(estr)

            # Ensure there are files
            if self.files.stop_date is not None:
                # Ensure the start and stop times intersect with the file list
                if all([start <= self.files.stop_date,
                        self._iter_stop[i] >= self.files.start_date]):
                    good_bounds.append(i)

        if len(good_bounds) > 0:
            # Create list-like of dates for iteration
            self._iter_start = list(gdm.utils.time.filter_datetime_input(
                np.array(self._iter_start)[good_bounds]))
            self._iter_stop = list(gdm.utils.time.filter_datetime_input(
                np.array(self._iter_stop)[good_bounds]))
            file_inc = pds.tseries.frequencies.to_offset(file_freq)

            # Account for width of load. Don't extend past bound. To avoid
            # pandas shenanigans, only perform adjustments to the stop time if
            # the file width and file increment are unequal
            ustops = [stop if self._iter_width == file_inc else stop
                      - self._iter_width + file_inc for stop in self._iter_stop]

            # Date range is inclusive, no need to pad.
            self._iter_list = pds.DatetimeIndex(
                gdm.utils.time.create_date_range(self._iter_start, ustops,
                                                 freq=self._iter_step))
        else:
            self._iter_list = pds.DatetimeIndex([])

        return

    def _update_default_bounds(self):
        """After downloading files update the bounds to the new range."""

        if len(self.bounds[0]) == 1:
            # Get current bounds
            curr_bound = self.bounds
            if self._iter_type == 'date':
                if all([curr_bound[0][0] == self.files.start_date,
                        curr_bound[1][0] == self.files.stop_date]):
                    gdm.logger.info('Updating instrument object bounds by date')
                    self.bounds = (self.files.start_date, self.files.stop_date,
                                   curr_bound[2], curr_bound[3])
            elif self._iter_type == 'file':
                # Account for the fact the file datetimes may not land exactly
                # at the start or end of a day.
                dsel1 = slice(self.files.start_date, self.files.start_date
                              + dt.timedelta(hours=23, minutes=59, seconds=59))
                dsel2 = slice(self.files.stop_date, self.files.stop_date
                              + dt.timedelta(hours=23, minutes=59, seconds=59))
                if all([curr_bound[0][0] == self.files[dsel1].iloc[0],
                        curr_bound[1][0] == self.files[dsel2].iloc[-1]]):
                    gdm.logger.info('Updating instrument object bounds by file')
                    dsel1 = slice(self.files.start_date, self.files.start_date
                                  + dt.timedelta(hours=23, minutes=59,
                                                 seconds=59))
                    dsel2 = slice(self.files.stop_date, self.files.stop_date
                                  + dt.timedelta(hours=23, minutes=59,
                                                 seconds=59))
                    self.bounds = (self.files[dsel1].iloc[0],
                                   self.files[dsel2].iloc[-1],
                                   curr_bound[2], curr_bound[3])
        else:
            gdm.logger.info(''.join(['Custom bounds detected, not updating ',
                                     'bounds to reflect new data coverage']))
        return

    def _update_load_parameters(self, yr=None, doy=None, end_yr=None,
                                end_doy=None, date=None, end_date=None,
                                fname=None, stop_fname=None):
        """Update the Instrument parameters needed for the `load` method.

        Parameters
        ----------
        yr : int or NoneType
            Year for desired data. gdm will load all files with an
            associated date between `yr`, `doy` and `yr`, `doy` + 1.
            (default=None)
        doy : int or NoneType
            Day of year for desired data. Must be present with `yr` input.
            (default=None)
        end_yr : int or NoneType
            Used when loading a range of dates, from `yr`, `doy` to `end_yr`,
            `end_doy` based upon the dates associated with the Instrument's
            files. Date range is inclusive for `yr`, `doy` but exclusive for
            `end_yr`, `end_doy`. (default=None)
        end_doy : int or NoneType
            Used when loading a range of dates, from `yr`, `doy` to `end_yr`,
            `end_doy` based upon the dates associated with the Instrument's
            files. Date range is inclusive for `yr`, `doy` but exclusive for
            `end_yr`, `end_doy`. (default=None)
        date : dt.datetime or NoneType
            Date to load data. gdm will load all files with an associated
            date between `date` and `date` + 1 day. (default=None)
        end_date : dt.datetime or NoneType
            Used when loading a range of data from `date` to `end_date` based
            upon the dates associated with the Instrument's files. Date range
            is inclusive for `date` but exclusive for `end_date`. (default=None)
        fname : str or NoneType
            Filename to be loaded (default=None)
        stop_fname : str or NoneType
            Used when loading a range of filenames from `fname` to `stop_fname`,
            inclusive. (default=None)

        Returns
        -------
        curr : dt.datetime or int
            Current date or file ID for loading

        Raises
        ------
        TypeError
            For incomplete or incorrect input
        ValueError
            For input incompatible with Instrument set-up

        """
        if yr is not None and doy is not None:
            # Verify arguments make sense, in context
            gdm.utils.time.eval_doy(doy)
            _check_load_arguments_none([fname, stop_fname, date, end_date],
                                       raise_error=True)

            # Convert yr/doy to a date
            date = dt.datetime.strptime("{:.0f} {:.0f}".format(yr, doy),
                                        "%Y %j")
            self._set_load_parameters(date=date, fid=None)

            if end_yr is None and end_doy is None:
                # Increment end by a day if none supplied
                self.load_step = dt.timedelta(days=1)
            elif end_yr is not None and end_doy is not None:
                gdm.utils.time.eval_doy(end_doy)

                # Set the ending date, datetime will roll over if not leap year
                end_date = dt.datetime.strptime(
                    "{:.0f} {:.0f}".format(end_yr, end_doy), "%Y %j")
                self.load_step = end_date - date
            else:
                estr = 'Both end_yr and end_doy must be set, or neither.'
                raise ValueError(estr)

            curr = self.date

        elif date is not None:
            # Verify arguments make sense, in context
            _check_load_arguments_none([fname, stop_fname, yr, doy, end_yr,
                                        end_doy], raise_error=True)

            # Ensure date portion from user is only year, month, day
            self._set_load_parameters(date=date, fid=None)
            date = gdm.utils.time.filter_datetime_input(date)

            # Increment after determining the desired step size
            self.load_step = dt.timedelta(days=1) if end_date is None else (
                end_date - date)
            curr = date

        elif fname is not None:
            # Verify arguments make sense, in context
            _check_load_arguments_none([yr, doy, end_yr, end_doy, date,
                                        end_date], raise_error=True)

            # Date will have to be set later by looking at the data
            self._set_load_parameters(date=None,
                                      fid=self.files.get_index(fname))

            # Check for loading by file range
            if stop_fname is None:
                # Increment one file at a time
                self.load_step = 0
            else:
                # Get index for both files so the delta may be computed
                self.load_step = self.files.get_index(
                    stop_fname) - self.files.get_index(fname)

                if self.load_step < 0:
                    estr = ''.join(('`stop_fname` must occur at a later date ',
                                    'than `fname`. Swapping filename inputs ',
                                    'will resolve the error.'))
                    raise ValueError(estr)

            curr = self._fid.copy()

        elif _check_load_arguments_none([yr, doy, end_yr, end_doy, date,
                                         end_date, fname, stop_fname]):
            # Empty call, treat as if all data requested
            if self.multi_file_day:
                estr = ''.join(('`load()` is not supported with multi_file_day',
                                '=True.'))
                raise ValueError(estr)

            if self.pad is not None:
                estr = ' '.join(('`load()` is not supported with data padding',
                                 'enabled.'))
                raise ValueError(estr)

            date = self.files.files.index[0]
            end_date = self.files.files.index[-1] + dt.timedelta(days=1)

            self._set_load_parameters(date=date, fid=None)
            curr = date
            self.load_step = end_date - date
        else:
            estr = 'Unknown or incomplete input combination.'
            raise TypeError(estr)

        return curr

    def _enforce_monotonically_increasing(self, data, sort_method="sortby"):
        """Enforce a monotoncally increasing temporal cadence on data.

        Parameters
        ----------
        data : xr.Dataset
            A data set with optional meta data
        sort_method : str
            Sort method attribute (default='sortby')

        Returns
        -------
        data : xr.Dataset
            Potentially sorted data with optional meta data

        """
        # Only sort data if necessary
        if not self._index(data).is_monotonic_increasing:
            # Actively discover the time index name for sorting
            sort_args = self._get_epoch_name_from_data(data=data)

            # Retrieve the sorting function and apply it to the data
            data = getattr(data, sort_method)(*sort_args)

        return data

    def _increment_load_track(self, curr):
        """Increment the loading track based on load type.

        Parameters
        ----------
        curr : dt.datetime or int
            Current date or file ID for loading

        """
        # Make tracking indexes consistent with new loads, as date loading and
        # file loading have to be treated differently due to change in inclusive
        # or exclusive range end treatment. Loading by file is inclusive.
        if self._load_by_date:
            # Arithmetic uses datetime or DateOffset objects
            self._next_data_track = curr + self.load_step
            self._prev_data_track = curr - self.load_step
        else:
            # Arithmetic uses integers
            self._next_data_track = curr + self.load_step + 1
            self._prev_data_track = curr - self.load_step - 1

        return

    def _get_pad_loop(self, curr):
        """Determine the pad value for looping data and verify its correctness.

        Parameters
        ----------
        curr : dt.datetime or int
             Current date or file ID

        Returns
        -------
        loop_pad : dt.timedelta
            A time increment

        """
        # If `pad` or `multi_file_day` is True, need to load three days/files
        loop_pad = self.pad if self.pad is not None else dt.timedelta(seconds=0)

        # Check for consistency between loading range and data padding, if any
        if self.pad is not None:
            if self._load_by_date:
                if curr + self.load_step < curr + loop_pad:
                    estr = ''.join(('Data padding window must be shorter than ',
                                    'data loading window. Load a greater ',
                                    'range of data or shorten the padding.'))
                    raise ValueError(estr)
            else:
                # Loading by file
                wstr = ''.join(('Using a data padding window when loading by ',
                                'file can produce unexpected results whenever',
                                ' the padding window is longer than the range',
                                ' of data in a file.'))
                gdm.logger.warning(wstr)

        return loop_pad

    def _concat_slice_multiday_load(self, first_pad, last_pad, want_last_pad):
        """Concatonate and slice the multi-day data loaded in.

        Paramters
        ---------
        first_pad : dt.datetime
            Time that the padding should begin
        last_pad : dt.datetime
            Time that the padding should end
        want_last_pad : bool
            We want the data from the pad for the full load

        """
        # Pad data based upon passed parameter
        cdata = list()
        include = None
        if not self._empty(self._prev_data) and not self.empty:
            # __getitem__ is used to handle data slicing
            pdata = self.__getitem__(slice(first_pad, self.index[0]),
                                     data=self._prev_data)
            pindex = self._index(data=pdata)

            # Test the data index, slicing if necessary
            if len(pindex) > 0:
                if pindex[-1] == self.index[0]:
                    pdata = self.__getitem__(slice(-1), data=pdata)
                cdata.append(pdata)
                include = 1

        if not self._empty(self._next_data) and not self.empty:
            # __getitem__ is used to handle data slicing
            ndata = self.__getitem__(slice(self.index[-1], last_pad),
                                     data=self._next_data)
            nindex = self._index(data=ndata)

            # Test the data index, slicing if necessary
            if len(nindex) > 1:
                if nindex[0] == self.index[-1]:
                    ndata = self.__getitem__(slice(1, len(nindex)), data=ndata)
                cdata.append(ndata)
                if include is None:
                    include = 0

        # Concatonate the current, previous, and next data
        if len(cdata) > 0:
            self.concat_data(cdata, include=include)

        if len(self.index) > 0:
            self.data = self[first_pad:last_pad]

            # Want exclusive end slicing behavior from above
            if not self.empty and (self.index[-1] == last_pad) and (
                    not want_last_pad):
                self.data = self[:-1]

        return

    def _multiday_load(self, curr, kwargs):
        """Load multiple days of data.

        Parameters
        ----------
        curr : dt.datetime or int
            Current date or file ID for loading
        kwargs : dict
            Optional loading kwargs

        Returns
        -------
        first_time : dt.datetime
            First time that is loaded
        last_time : dt.datetime
            Last time that is loaded
        want_last_pad : bool
            We want the data from the pad for the full load

        Raises
        ------
        ValueError
            If the data padding window is not consistent with the data set

        """
        loop_pad = self._get_pad_loop(curr)

        # If `pad` or `multi_file_day` is True, need to load three days/files
        if self._empty(self._next_data) and self._empty(self._prev_data):
            # Data has not already been loaded for previous and next days.
            # Load data for all three.
            gdm.logger.debug('Initializing data cache.')

            # Using current date or fid to load today, the day before, and the
            # day after
            self._prev_data = self._load_prev(load_kwargs=kwargs)
            self._curr_data = self._load_data(
                date=self.date, fid=self._fid, inc=self.load_step,
                load_kwargs=kwargs)
            self._next_data = self._load_next(load_kwargs=kwargs)
        elif self._next_data_track == curr:
            gdm.logger.debug('Using data cache. Loading next.')

            # Moving forward in time, load the subsequent data and cycle
            # previous, current, and next data pointers
            del self._prev_data
            self._prev_data = self._curr_data
            self._curr_data = self._next_data
            self._next_data = self._load_next(load_kwargs=kwargs)
        elif self._prev_data_track == curr:
            gdm.logger.debug('Using data cache. Loading previous.')

            # Moving backward in time, load the previous data and cycle
            # previous, current, and next data pointers
            del self._next_data
            self._next_data = self._curr_data
            self._curr_data = self._prev_data
            self._prev_data = self._load_prev(load_kwargs=kwargs)
        else:
            # Jumped in time or switched from file based to date based access
            gdm.logger.debug('Resetting data cache.')
            del self._prev_data, self._curr_data, self._next_data

            self._prev_data = self._load_prev(load_kwargs=kwargs)
            self._curr_data = self._load_data(
                date=self.date, fid=self._fid, inc=self.load_step,
                load_kwargs=kwargs)
            self._next_data = self._load_next(load_kwargs=kwargs)

        # Make sure datetime indices for all data are monotonically increasing
        sort_method = 'sortby'

        self._prev_data = self._enforce_monotonically_increasing(
            self._prev_data, sort_method)
        self._curr_data = self._enforce_monotonically_increasing(
            self._curr_data, sort_method)
        self._next_data = self._enforce_monotonically_increasing(
            self._next_data, sort_method)

        # Make tracking indexes consistent with new loads, as date loading and
        # file loading have to be treated differently due to change in inclusive
        # or exclusive range end treatment. Loading by file is inclusive.
        self._increment_load_track(curr)

        # Attach data to object
        if not self._empty(self._curr_data):
            # The data being added isn't empty, so copy the data values
            self.data = self._curr_data.copy()
        else:
            self.data = self._null_data.copy()

        # Load by file or by date, as specified
        if self._load_by_date:
            # Multi-file days can extend past a single day, only want data
            # from a specific date if loading by day.  Set up times for
            # the possible data padding coming up.
            first_time = self.date
            first_pad = self.date - loop_pad
            last_time = self.date + self.load_step
            last_pad = self.date + self.load_step + loop_pad
            want_last_pad = False
        elif (not self._load_by_date) and (not self.multi_file_day):
            # Loading by file, can't be a multi_file-day flag situation
            first_time = self._index(self._curr_data)[0]
            first_pad = first_time - loop_pad
            last_time = self._index(self._curr_data)[-1]
            last_pad = last_time + loop_pad
            want_last_pad = True
        else:
            raise ValueError("Can't have multi_file_day and load by file.")

        # Pad data based upon passed parameter
        self._concat_slice_multiday_load(first_pad, last_pad, want_last_pad)

        # Return values needed when trimming the pad after preprocessing and
        # applyting custom functions
        return first_time, last_time, want_last_pad

    def _eval_unique_monotonic_increasing(self):
        """Ensure the loaded data is unique and monotonically increasing.

        Raises
        ------
        ValueError
            If times are not unique or they are not monotonically increasing
            and the strict_time_flag is set to True.

        """
        if self.empty:
            return

        # Ensure data is unique and monotonic. Check occurs after all the data
        # padding loads, or individual load. Thus, it can potentially check
        # issues with padding or with raw data.
        if not (self.index.is_monotonic_increasing and self.index.is_unique):
            message = ''
            if not self.index.is_unique:
                message = ' '.join((message, 'Loaded data is not unique.'))
            if not self.index.is_monotonic_increasing:
                message = ' '.join((message, 'Loaded data is not',
                                   'monotonically increasing. '))
            if self.strict_time_flag:
                raise ValueError(' '.join((message, 'To continue to use data,'
                                           'set inst.strict_time_flag=False',
                                           'before loading data')))
            else:
                warnings.warn(message, stacklevel=2)
        return

    # -----------------------------------------------------------------------
    # Define all accessible methods

    @property
    def bounds(self):
        """Boundaries for iterating over instrument object by date or file.

        Parameters
        ----------
        start : dt.datetime, str, or NoneType
            Start of iteration, disregarding any time of day information.
            If None uses first data date. List-like collection also
            accepted, allowing mutliple bound ranges. (default=None)
        stop :  dt.datetime, str, or None
            Stop of iteration, inclusive of the entire day regardless of
            time of day in the bounds. If None uses last data date.
            List-like collection also accepted, allowing mutliple bound
            ranges, though it must match `start`. (default=None)
        step : str, int, or NoneType
            Step size used when iterating from start to stop. Use a
            Pandas frequency string ('3D', '1M') or an integer (will assume
            a base frequency equal to the file frequency). If None, defaults to
            a single unit of file frequency (typically 1 day) (default=None).
        width : pandas.DateOffset, int, or NoneType
            Data window used when loading data within iteration. If None,
            defaults to a single file frequency (typically 1 day) (default=None)

        Raises
        ------
        ValueError
            If `start` and `stop` don't have the same type, or if too many
            input argument supplied, or unequal number of elements in
            `start`/`stop`, or if bounds aren't in increasing order, or if
            the input type for `start` or `stop` isn't recognized

        Notes
        -----
        Both start and stop must be the same type (date, or filename) or None.
        Only the year, month, and day are used for date inputs.

        Examples
        --------
        ::

            import datetime as dt
            import pandas as pds
            import gdm

            inst = gdm.Instrument(platform=platform,
                                    name=name,
                                    tag=tag)
            start = dt.datetime(2009, 1, 1)
            stop = dt.datetime(2009, 1, 31)

            # Defaults to stepping by a single day and a data loading window
            # of one day/file.
            inst.bounds = (start, stop)

            # Set bounds by file. Iterates a file at a time.
            inst.bounds = ('filename1', 'filename2')

            # Create a more complicated season, multiple start and stop dates.
            start2 = dt.datetetime(2010,1,1)
            stop2 = dt.datetime(2010,2,14)
            inst.bounds = ([start, start2], [stop, stop2])

            # Iterate via a non-standard step size of two days
            inst.bounds = ([start, start2], [stop, stop2], '2D')

            # Load more than a single day/file at a time when iterating
            inst.bounds = ([start, start2], [stop, stop2], '2D',
                           dt.timedelta(days=3))

        """

        return (self._iter_start, self._iter_stop, self._iter_step,
                self._iter_width)

    @bounds.setter
    def bounds(self, value=None):
        # Set the bounds property.  See property docstring for details.

        # Initalize to the defaults
        if value is None:
            value = (None, None, None, None)

        # Ensure the correct number of inputs are provided
        if len(value) < 2:
            raise ValueError(' '.join(('Must supply both a start and stop',
                                       'date/file. Supply None if you want the',
                                       'first/last possible.')))
        if len(value) > 4:
            raise ValueError('Too many input arguments.')

        # Assign the values to the desired attributes
        if len(value) == 2:
            # Includes start and stop only
            self._iter_step = None
            self._iter_width = None
        else:
            # Also includes step size and loading window (data width)
            self._iter_step = value[2]
            self._iter_width = value[3] if len(value) == 4 else None

        # Determine the value of the file frequency
        file_freq = self._get_file_freq()

        # Set the start and stop iteration times now that other optional items
        # have been checked out.
        if (value[0] is None) and (value[1] is None):
            self._set_bounds_no_times(file_freq)
        else:
            self._set_bounds_times(value[0], value[1])

            # Set bounds based upon passed data type
            if isinstance(self._iter_start[0],
                          str) or isinstance(self._iter_stop[0], str):
                # One of the inputs is a string
                self._set_bounds_file(file_freq)
            elif isinstance(self._iter_start[0], dt.datetime) or isinstance(
                    self._iter_stop[0], dt.datetime):
                # One of the inputs is a date
                self._set_bounds_date(file_freq)
            else:
                raise ValueError(
                    'Input is not a known type: string or datetime')
        return

    @property
    def date(self):
        """Date for loaded data."""
        return self._date

    @date.setter
    def date(self, new_date):
        # Set the date property, see property docstring for details
        self._date = gdm.utils.time.filter_datetime_input(new_date)

    @property
    def empty(self):
        """Boolean flag reflecting lack of data, True if there is no data."""
        return self._empty()

    @property
    def index(self):
        """Time index of the loaded data."""
        return self._index()

    @property
    def meta_labels(self):
        """List of meta data labels assigned to the data variables.

        Notes
        -----
        Not all meta labels are required to be assigned to all data variables.

        """
        return self._meta_labels()

    @property
    def variables(self):
        """List of variables for the loaded data."""
        return list(self.data.variables.keys())

    @property
    def vars_no_time(self):
        """List of variables for the loaded data, excluding time index."""
        return gdm.utils.xarray_vars_no_time(self.data,
                                             time_label=self.index.name)

    def copy(self):
        """Create a deep copy of the entire Instrument object.

        Returns
        -------
        gdm.Instrument

        """
        # Copy doesn't work with module objects. Store module and files class,
        # set module variable/files to `None`, make the copy, reassign the
        # saved modules.
        saved_module = self.inst_module

        # The files class copy() not invoked with deepcopy
        saved_files = self.files

        self.inst_module = None
        self.files = None

        # Copy non-problematic parameters
        inst_copy = copy.deepcopy(self)

        # Restore links to the instrument support functions module
        inst_copy.inst_module = saved_module
        self.inst_module = saved_module

        # Reattach files and copy
        inst_copy.files = saved_files.copy()
        self.files = saved_files

        # Support a copy if a user does something like,
        # `self.files.inst_info['inst'].copy()`
        if not isinstance(inst_copy, weakref.ProxyType):
            inst_copy.files.inst_info['inst'] = weakref.proxy(inst_copy)
        else:
            inst_copy.files.inst_info['inst'] = inst_copy

        return inst_copy

    def concat_data(self, new_data, prepend=False, include=None,
                    fill_label='fill_val', **kwargs):
        """Concatonate data to self.data.

        Parameters
        ----------
        new_data : xarray.Dataset or list-like of such objects
            New data objects to be concatonated
        prepend : bool
            If True, assign new data before existing data; if False append new
            data (default=False)
        include : int or NoneType
            Index at which `self.data` should be included in `new_data` or None
            to use `prepend` (default=None)
        fill_label : str
            Meta data label for fill values (default='fill_val')
        **kwargs : dict
            Optional keyword arguments passed to xr.concat

        Notes
        -----
        `dim=Instrument.index.name` is passed along to xarray.concat
        except if the user includes a value for dim as a keyword argument.

        Examples
        --------
        ::

            # Concatonate data before and after the existing Instrument data
            inst.concat_data([prev_data, next_data], include=1)

        """
        # Add any concat_data kwargs
        kwargs.update((ckey, self.kwargs['concat_data'][ckey]) for ckey in set(
            self.kwargs['concat_data']).difference(kwargs))

        if 'data_vars' not in kwargs.keys():
            kwargs['data_vars'] = 'all'

        # Order the data to be concatenated in a list
        if not isinstance(new_data, list):
            new_data = [new_data]

        if include is None and prepend:
            new_data.append(self.data)
        else:
            if include is None:
                include = 0

            new_data.insert(include, self.data)

        if self._concat_data_rtn.__name__.find('_pass_method') == 0:
            # There is no custom concat function, use the gdm standard method.
            self._concat_data(new_data, fill_label=fill_label, **kwargs)
        else:
            self._concat_data_rtn(new_data, **kwargs)

        return

    def custom_attach(self, function, at_pos='end', args=None, kwargs=None):
        """Attach a function to custom processing queue.

        Custom functions are applied automatically whenever `.load()`
        command called.

        Parameters
        ----------
        function : str or function object
            Name of function or function object to be added to queue
        at_pos : str or int
            Accepts string 'end' or a number that will be used to determine
            the insertion order if multiple custom functions are attached
            to an Instrument object (default='end')
        args : list, tuple, or NoneType
            Ordered arguments following the instrument object input that are
            required by the custom function (default=None)
        kwargs : dict or NoneType
            Dictionary of keyword arguments required by the custom function
            (default=None)

        Notes
        -----
        Functions applied using `custom_attach` may add, modify, or use
        the data within Instrument inside of the function, and so should not
        return anything.

        """
        if args is None:
            args = []
        if kwargs is None:
            kwargs = {}

        # Test the positioning input
        pos_list = list(np.arange(0, len(self.custom_functions), 1))
        pos_list.append('end')

        if at_pos not in pos_list:
            gdm.logger.warning(''.join(['unknown position specified, including',
                                        ' function at end of current list']))
            at_pos = 'end'

        # Convert string to function object, if necessary
        if isinstance(function, str):
            function = eval(function)

        # If the position is 'end' or greater
        if (at_pos == 'end') | (at_pos == len(self.custom_functions)):
            # Store function object
            self.custom_functions.append(function)
            self.custom_args.append(args)
            self.custom_kwargs.append(kwargs)
        else:
            # User picked a specific location to insert
            self.custom_functions.insert(at_pos, function)
            self.custom_args.insert(at_pos, args)
            self.custom_kwargs.insert(at_pos, kwargs)

        return

    def custom_apply_all(self):
        """Apply all of the custom functions to the satellite data object.

        Raises
        ------
        ValueError
            Raised when function returns any value

        Notes
        -----
        This method does not generally need to be invoked directly by users.

        """

        if len(self.custom_functions) > 0:
            for func, arg, kwarg in zip(self.custom_functions,
                                        self.custom_args,
                                        self.custom_kwargs):
                if not self.empty:
                    # Custom functions do nothing or modify loaded data. Methods
                    # are run on Instrument object directly and any changes to
                    # object by the method are retained. No data may be returned
                    # by method itself.
                    null_out = func(self, *arg, **kwarg)
                    if null_out is not None:
                        raise ValueError(''.join(('Custom functions should not',
                                                  ' return any information via',
                                                  ' return. Information may ',
                                                  'only be propagated back by',
                                                  ' modifying supplied gdm ',
                                                  'object.')))
        return

    def custom_clear(self):
        """Clear the custom function list."""
        self.custom_functions = []
        self.custom_args = []
        self.custom_kwargs = []
        return

    def drop(self, names):
        """Drop variables from Instrument.

        Parameters
        ----------
        names : str or list-like
            String or list of strings specifying the variables names to drop

        Raises
        ------
        KeyError
            If all of the variable names provided in `names` are not found
            in the variable list. If a subset is missing, a logger warning is
            issued instead.

        """
        # Ensure the input is list-like
        names = gdm.utils.listify(names)

        # Ensure the names are present in the list of variables
        good_names = [name for name in names if name in self.variables]

        if len(good_names) > 0:
            # Drop the Instrument data using the appropriate methods
            self.data = self.data.drop_vars(good_names)

        if len(good_names) < len(names):
            if len(good_names) == 0:
                raise KeyError("{:} not found in Instrument variables".format(
                    names))
            else:
                gdm.logger.warning(
                    "{:} not found in Instrument variables".format(
                        [name for name in names if name not in good_names]))
        return

    def today(self):
        """Get today's date (UTC), with no hour, minute, second, etc.

        Returns
        -------
        today_utc: datetime
            Today's date in UTC

        """
        return gdm.utils.time.today()

    def tomorrow(self):
        """Get tomorrow's date (UTC), with no hour, minute, second, etc.

        Returns
        -------
        datetime
            Tomorrow's date in UTC

        """

        return self.today() + dt.timedelta(days=1)

    def yesterday(self):
        """Get yesterday's date (UTC), with no hour, minute, second, etc.

        Returns
        -------
        datetime
            Yesterday's date in UTC

        """

        return self.today() - dt.timedelta(days=1)

    def next(self, verifyPad=False):
        """Iterate forward through the data loaded in Instrument object.

        Parameters
        ----------
        verifyPad : bool
            Passed to `self.load()`. If True, then padded data within
            the load method will be retained. (default=False)

        Raises
        ------
        ValueError
            If `self._iter_type` specifies and unknown iteration method.

        Notes
        -----
        If there were no previous calls to load then the
        first day(default)/file will be loaded.

        Bounds of iteration and iteration type (day/file) are set by
        `bounds` attribute.

        """

        # Make sure we can iterate
        if len(self._iter_list) == 0:
            # Nothing to potentially iterate over
            raise StopIteration('File list is empty. Nothing to be done.')

        if self._iter_type == 'date':
            self._next_date(verify_pad=verifyPad)
        elif self._iter_type == 'file':
            self._next_file(verify_pad=verifyPad)
        else:
            raise ValueError('unknown iteration method: {:}'.format(
                self._iter_type))

        return

    def prev(self, verifyPad=False):
        """Iterate backwards through the data in Instrument object.

        Parameters
        ----------
        verifyPad : bool
            Passed to `self.load()`. If True, then padded data within
            the load method will be retained. (default=False)

        Raises
        ------
        ValueError
            If `self._iter_type` specifies and unknown iteration method.

        Notes
        -----
        If there were no previous calls to load then the first day (default) or
        file will be loaded. Bounds of iteration and iteration type (day/file)
        are set by `bounds` attribute.

        """
        # Make sure we can iterate
        if len(self._iter_list) == 0:
            # Nothing to potentially iterate over
            raise StopIteration('File list is empty. Nothing to be done.')

        if self._iter_type == 'date':
            self._prev_date(verify_pad=verifyPad)
        elif self._iter_type == 'file':
            self._prev_file(verify_pad=verifyPad)
        else:
            raise ValueError('unknown iteration method: {:}'.format(
                self._iter_type))

        return

    def rename(self, mapper, lowercase_data_labels=False):
        """Rename variables within the data.

        Parameters
        ----------
        mapper : dict or func
            Dictionary with old names as keys and new names as variables or
            a function to apply to all names
        lowercase_data_labels : bool
            If True, the labels applied to `self.data` are forced to lowercase.

        Examples
        --------
        ::

            # Standard renaming using a dict
            new_mapper = {'old_name': 'new_name', 'old_name2':, 'new_name2'}
            inst.rename(new_mapper)

            # Standard renaming using a function
            inst.rename(str.upper)


        gdm supports differing case for variable labels across the data object
        attached to an Instrument.
        ::

            # Example with lowercase_data_labels
            inst = gdm.Instrument('gdm', 'testing')
            inst.load(2009, 1)
            mapper = {'uts': 'Gdm_UTS'}
            inst.rename(mapper, lowercase_data_labels=True)

            # Note that 'Gdm_UTS' was applied to data as 'gdm_uts'
            print(inst['gdm_uts'])

        """

        # Raise a ValueError if mapper is a dict with an unknown variable name
        if isinstance(mapper, dict):
            for vkey in mapper.keys():
                if vkey not in self.variables:
                    raise ValueError(''.join(['cannot rename ', repr(vkey),
                                              ' because it is not a variable ',
                                              'in this Instrument']))

        # Adjust mapper to account for lowercase data labels in Instrument
        # data. Xarray requires dict input for rename.
        gdict = {}
        for vkey in self.variables:
            map_key = gdm.utils.get_mapped_value(vkey, mapper)
            if map_key is not None:
                if lowercase_data_labels:
                    gdict[vkey] = map_key.lower()
                else:
                    gdict[vkey] = map_key

        # Rename data variables using native xarray rename method
        self.data = self.data.rename(gdict)

        return

    def load(self, yr=None, doy=None, end_yr=None, end_doy=None, date=None,
             end_date=None, fname=None, stop_fname=None, verifyPad=False,
             **kwargs):
        """Load the instrument data.

        Parameters
        ----------
        yr : int or NoneType
            Year for desired data. gdm will load all files with an
            associated date between `yr`, `doy` and `yr`, `doy` + 1.
            (default=None)
        doy : int or NoneType
            Day of year for desired data. Must be present with `yr` input.
            (default=None)
        end_yr : int or NoneType
            Used when loading a range of dates, from `yr`, `doy` to `end_yr`,
            `end_doy` based upon the dates associated with the Instrument's
            files. Date range is inclusive for `yr`, `doy` but exclusive for
            `end_yr`, `end_doy`. (default=None)
        end_doy : int or NoneType
            Used when loading a range of dates, from `yr`, `doy` to `end_yr`,
            `end_doy` based upon the dates associated with the Instrument's
            files. Date range is inclusive for `yr`, `doy` but exclusive for
            `end_yr`, `end_doy`. (default=None)
        date : dt.datetime or NoneType
            Date to load data. gdm will load all files with an associated
            date between `date` and `date` + 1 day. (default=None)
        end_date : dt.datetime or NoneType
            Used when loading a range of data from `date` to `end_date` based
            upon the dates associated with the Instrument's files. Date range
            is inclusive for `date` but exclusive for `end_date`. (default=None)
        fname : str or NoneType
            Filename to be loaded (default=None)
        stop_fname : str or NoneType
            Used when loading a range of filenames from `fname` to `stop_fname`,
            inclusive. (default=None)
        verifyPad : bool
            If True, padding data not removed for debugging. Padding
            parameters are provided at Instrument instantiation. (default=False)
        **kwargs : dict
            Dictionary of keywords that may be options for specific instruments.

        Raises
        ------
        TypeError
            For incomplete or incorrect input
        ValueError
            For input incompatible with Instrument set-up

        Notes
        -----
        Loads data for a chosen instrument into `.data`. Any functions chosen
        by the user and added to the custom processing queue (`.custom.attach`)
        are automatically applied to the data before it is available to
        user in `.data`.

        A mixed combination of `.load()` keywords such as `yr` and `date` are
        not allowed.

        `end` kwargs have exclusive ranges (stop before the condition is
        reached), while `stop` kwargs have inclusive ranges (stop once the
        condition is reached).

        Examples
        --------
        ::

            import datetime as dt
            import GeospaceDataManagement as gdm

            inst = gdm.Instrument('gdm', 'testing')

            # Load a single day by year and day of year
            inst.load(2009, 1)

            # Load a single day by date
            date = dt.datetime(2009, 1, 1)
            inst.load(date=date)

            # Load a single file, first file in this example
            inst.load(fname=inst.files[0])

            # Load a range of days, data between
            # Jan. 1st (inclusive) - Jan. 3rd (exclusive)
            inst.load(2009, 1, 2009, 3)

            # Load a range of days using datetimes
            date = dt.datetime(2009, 1, 1)
            end_date = dt.datetime(2009, 1, 3)
            inst.load(date=date, end_date=end_date)

            # Load several files by filename. Note the change in index due to
            # inclusive slicing on filenames!
            inst.load(fname=inst.files[0], stop_fname=inst.files[1])

        """
        # Provide user friendly error if there is no data
        if len(self.files.files) == 0:
            estr = ''.join(('No files found for Instrument. If files are ',
                            'expected, please confirm that data is present ',
                            "on the system and that gdm.params['data_dirs']",
                            " is set correctly."))
            warnings.warn(estr, UserWarning, stacklevel=2)
            return

        # Add the load kwargs from initialization those provided on input. Do
        # not update any of the existing kwargs
        kwargs.update((lkey, self.kwargs['load'][lkey]) for lkey in set(
            self.kwargs['load']).difference(kwargs))

        # Set options used by loading routine based upon user input
        curr = self._update_load_parameters(yr=yr, doy=doy, end_yr=end_yr,
                                            end_doy=end_doy, date=date,
                                            end_date=end_date, fname=fname,
                                            stop_fname=stop_fname)

        if (self.pad is not None) or self.multi_file_day:
            first_time, last_time, want_last_pad = self._multiday_load(
                curr, kwargs)
        else:
            # If self.pad is False, load single day
            self.data = self._load_data(date=self.date, fid=self._fid,
                                        inc=self.load_step, load_kwargs=kwargs)

        # If loading by file and there is data, set the yr, doy, and date
        if not self._load_by_date and not self.empty:
            temp = first_time if self.pad is not None else self.index[0]
            self.date = dt.datetime(temp.year, temp.month, temp.day)
            self.yr, self.doy = gdm.utils.time.getyrdoy(self.date)

        # Ensure data is unique and monotonic. Check occurs after all the data
        # padding loads, or individual load. Thus, it can potentially check
        # issues with padding or with raw data.
        self._eval_unique_monotonic_increasing()

        # Apply the instrument preprocess routine, if data present
        if not self.empty:
            # Does not require self as input, as it is a partial func
            self._preprocess_rtn(**self.kwargs['preprocess'])

        # Clean data, if data is present and cleaning requested
        if (not self.empty) & (self.clean_level != 'none'):
            self._clean_rtn(**self.kwargs['clean'])

        # Apply custom functions via the nanokernel in `self.custom`
        if not self.empty:
            self.custom_apply_all()

        # Remove the excess data padding, if any applied
        if (self.pad is not None) & (not self.empty) & (not verifyPad):
            self.data = self[first_time: last_time]
            if not self.empty:
                if (self.index[-1] == last_time) & (not want_last_pad):
                    self.data = self[:-1]

        return

    def remote_file_list(self, start=None, stop=None, **kwargs):
        """Retrieve a time-series of remote files for chosen instrument.

        Parameters
        ----------
        start : dt.datetime or NoneType
            Starting time for file list. A None value will start with the first
            file found. (default=None)
        stop : dt.datetime or NoneType
            Ending time for the file list.  A None value will stop with the last
            file found. (default=None)
        **kwargs : dict
            Dictionary of keywords that may be options for specific instruments.
            The keyword arguments 'user' and 'password' are expected for remote
            databases requiring sign in or registration.

        Returns
        -------
        pds.Series
            pandas Series of filenames indexed by date and time

        Notes
        -----
        Default behaviour is to return all files.  User may additionally
        specify a given year, year/month, or year/month/day combination to
        return a subset of available files.

        """
        # Add the method kwargs if they are not set to defaults
        if start is not None:
            kwargs["start"] = start

        if stop is not None:
            kwargs["stop"] = stop

        # Add the user-supplied kwargs
        rtn_key = 'list_remote_files'
        if rtn_key in self.kwargs.keys():
            # Don't overwrite kwargs supplied directly to this routine
            kwargs.update((rkey, self.kwargs[rtn_key][rkey]) for rkey in set(
                self.kwargs[rtn_key]).difference(kwargs))

        # Return the function call
        return self._list_remote_files_rtn(self.tag, self.inst_id, **kwargs)

    def remote_date_range(self, start=None, stop=None, **kwargs):
        """Determine first and last available dates for remote data.

        Parameters
        ----------
        start : dt.datetime or NoneType
            Starting time for file list. A None value will start with the first
            file found. (default=None)
        stop : dt.datetime or NoneType
            Ending time for the file list.  A None value will stop with the last
            file found. (default=None)
        **kwargs : dict
            Dictionary of keywords that may be options for specific instruments.
            The keyword arguments 'user' and 'password' are expected for remote
            databases requiring sign in or registration.

        Returns
        -------
        List
            First and last datetimes obtained from `remote_file_list`

        Notes
        -----
        Default behaviour is to search all files.  User may additionally
        specify a given year, year/month, or year/month/day combination to
        return a subset of available files.

        """

        files = self.remote_file_list(start=start, stop=stop, **kwargs)
        return [files.index[0], files.index[-1]]

    def create_download_dirs(self):
        """Create any directories for storing data that do not already exist.

        Raises
        ------
        ValueError
            If there was a problem creating the download path.

        """

        try:
            os.makedirs(self.files.data_path)
        except OSError as err:
            if err.errno != errno.EEXIST:
                # Ok if directories already exist, otherwise exit with an
                # error that includes the message from original error.
                msg = ''.join((
                    'There was a problem creating the path: ',
                    self.files.data_path, ', to store downloaded data for ',
                    ' '.join([iinfo for iinfo in [self.platform, self.name,
                                                  self.tag, self.inst_id]
                              if iinfo != '']), '. ', err.message
                    if hasattr(err, 'message') else repr(err)))
                raise ValueError(msg)
        return

    def download_updated_files(self, remote_files=None, date_array=None,
                               start=None, stop=None, check_filenames=True,
                               **kwargs):
        """Download new files after comparing available remote and local files.

        Parameters
        ----------
        ----------
        remote_files : pds.Series or NoneType
            Object containing the remote files that may or may not be present
            in the locally managed repository. If a Series is provided, its
            date range superceeds the date kwargs. (default=None)
        date_array : array-like
            Array-like of dates covering the range where gaps should be
            identified or None to try `start` and `stop` (default=None)
        start : dt.datetime or NoneType
            Starting time for desired file range or None to use start of
            local files (default=None)
        stop : dt.datetime or NoneType
            Stoppoing time for desired file range or None to use the end of
            the local file times (default=None)
        check_filenames : bool
            If the remote and local files should have the same names, any
            differences will changes such as a version update (default=True)
        **kwargs : dict
            Dictionary of keywords that may be options for specific instruments,
            when downloading data.

        Notes
        -----
        Data will be downloaded to `self.files.data_path`

        If Instrument bounds are set to defaults they are updated
        after files are downloaded.

        If no remote file listing method is available, existing local files are
        assumed to be up-to-date and gaps are assumed to be missing files.

        If `start`, `stop`, or `date_array` are provided, only files at/between
        these times are considered for updating.  If no times are provided and
        a remote listing method is available, all new files will be downloaded.
        If no remote listing method is available, the current file limits are
        used as the starting and ending times.

        """
        # Get the dates for which new files are available and desired
        new_dates = self.identify_data_gap(remote_files, date_array,
                                           start, stop, check_filenames)

        if len(new_dates) > 0:
            # Update download kwargs to include new `date_array` value
            kwargs['date_array'] = new_dates

            # Download date for dates in new_dates (also includes new names)
            self.download(**kwargs)
        else:
            gdm.logger.info('Did not find any new or updated files.')

        return

    def download(self, start=None, stop=None, date_array=None,
                 mock_download_dir=None, **kwargs):
        """Download data for given Instrument object from start to stop.

        Parameters
        ----------
        start : pandas.datetime or NoneType
            Start date to download data, or yesterday if None is provided.
            (default=None)
        stop : pandas.datetime or NoneType
            Stop date (inclusive) to download data, or tomorrow if None is
            provided (default=None)
        date_array : list-like or NoneType
            Sequence of dates to download date for. Takes precedence over
            start and stop inputs (default=None)
        mock_download_dir : str or NoneType
            Local directory with downloaded files or None. If not None, will
            process any files with the correct name and date as if they were
            downloaded. (default=None)
        **kwargs : dict
            Dictionary of keywords that may be options for specific instruments.
            The keyword arguments 'user' and 'password' are expected for remote
            databases requiring sign in or registration. 'freq' temporarily
            ingested through this input option.

        Raises
        ------
        ValueError
            Raised if there is an issue creating `self.files.data_path`

        Notes
        -----
        Data will be downloaded to `self.files.data_path`

        If Instrument bounds are set to defaults they are updated
        after files are downloaded.

        """
        # If a mock download directory was supplied, test to see it exists
        if mock_download_dir is not None:
            if not os.path.isdir(mock_download_dir):
                raise IOError('file location is not a directory: {:}'.format(
                    mock_download_dir))

        # Make sure directories are there, otherwise create them
        self.create_download_dirs()

        if start is None and stop is None and date_array is None:
            # Defaults for downloads are set here rather than in the method
            # signature since method defaults are only set once! If an
            # Instrument object persists longer than a day then the download
            # defaults would no longer be correct. Dates are always correct in
            # this setup.
            gdm.logger.info(''.join(['Downloading the most recent data by ',
                                     'default (yesterday through tomorrow).']))
            start = self.yesterday()
            stop = self.tomorrow()
        elif stop is None and date_array is None:
            stop = start + dt.timedelta(days=1)

        gdm.logger.info('Downloading data to: {:}'.format(self.files.data_path))

        if date_array is None:
            # Create range of dates for downloading data.  Make sure dates are
            # whole days.
            start = gdm.utils.time.filter_datetime_input(start)
            stop = gdm.utils.time.filter_datetime_input(stop)
            date_array = gdm.utils.time.create_date_range(start, stop, freq='D')

        # Add necessary kwargs to the optional kwargs
        kwargs.update({'tag': self.tag, 'inst_id': self.inst_id,
                       'data_path': self.files.data_path,
                       'mock_download_dir': mock_download_dir})
        kwargs.update((kwarg, self.kwargs['download'][kwarg]) for kwarg in set(
            self.kwargs['download']).difference(kwargs))

        # Download the data, if enough data is requested
        if len(date_array) > 0:
            self._download_rtn(date_array, **kwargs)

            gdm.logger.info('Updating gdm file list')
            self.files.refresh()

            # If instrument object has default bounds, update them
            self._update_default_bounds()

            # Check the updated file range to see if it covers the requested
            # download period
            missing_dates = [adate for adate in date_array
                             if adate not in self.files.files.index
                             and adate <= self.today()]
            if len(missing_dates) > 0:
                gdm.logger.warning(''.join([
                    'Unable to download {:d} days '.format(len(missing_dates)),
                    'between ', repr(missing_dates[0]), ' and ',
                    repr(missing_dates[-1]), '; this may be related to the ',
                    'coverage of the remote repository']))
        else:
            gdm.logger.warning('Requested download over an empty date range.')

        return

    def identify_data_gap(self, remote_files=None, date_array=None,
                          start=None, stop=None, check_filenames=True):
        """Identify any gaps in locally managed data files.

        Parameters
        ----------
        remote_files : pds.Series or NoneType
            Object containing the remote files that may or may not be present
            in the locally managed repository. If a Series is provided, its
            date range superceeds the date kwargs. (default=None)
        date_array : array-like
            Array-like of dates covering the range where gaps should be
            identified or None to try `start` and `stop` (default=None)
        start : dt.datetime or NoneType
            Starting time for desired file range or None to use start of
            local files (default=None)
        stop : dt.datetime or NoneType
            Stoppoing time for desired file range or None to use the end of
            the local file times (default=None)
        check_filenames : bool
            If the remote and local files should have the same names, any
            differences will changes such as a version update (default=True)

        Returns
        -------
        new_dates : list
            List of dates where remote files exist and are not present in the
            locally managed files.

        """
        # Get list of remote files, if needed
        if remote_files is None:
            if date_array is not None:
                start = date_array[0]
                stop = date_array[-1]
            remote_files = self.remote_file_list(start=start, stop=stop)

        # Check that remote files were found
        if remote_files is not None and remote_files.empty:
            gdm.logger.warning(' '.join(('No remote files found. Unable to',
                                         'download latest data.')))
            return

        # Get current list of local files
        self.files.refresh()
        local_files = self.files.files

        # If there is no way to get a remote file list, get a date array
        # for the requested times that aren't available locally.  Otherwise,
        # compare the remote and local file lists.
        if remote_files is None:
            # Get an array of the desired dates
            if date_array is not None:
                new_dates = date_array
            else:
                if start is None:
                    start = local_files.index[0]

                if stop is None:
                    stop = local_files.index[-1]

                new_dates = pds.date_range(start, stop, freq='1D')

            # Provide updating information
            gdm.logger.info(
                ' '.join(['No remote file listing method, looking for file',
                          'gaps between',
                          '{:} and'.format(new_dates[0].strftime('%d %b %Y')),
                          '{:}'.format(new_dates[-1].strftime('%d %b %Y')),
                          '(inclusive).']))

            # Determine which dates are missing
            missing_inds = [i for i, req_dates in enumerate(new_dates)
                            if req_dates not in local_files.index]

            # Extract only the missing dates
            new_dates = new_dates[missing_inds]
            gdm.logger.info(' '.join(('Found {:} days'.format(len(new_dates)),
                                      'with new files.')))
        else:
            # Compare local and remote files. First look for dates that are in
            # remote but not in local. Provide updating information.
            gdm.logger.info(' '.join(['A remote file listing method exists,',
                                      'looking for updated files and gaps at',
                                      'all times.']))

            new_dates = np.sort([
                date for date in remote_files.index if date not in local_files
                or (check_filenames and (remote_files[date]
                                         != local_files[date]))])

            gdm.logger.info(' '.join(('Found {:} days'.format(len(new_dates)),
                                      'with new or updated files.')))

        return new_dates

    def to_netcdf4(self, fname, base_instrument=None, unit_label='units',
                   name_label='name', zlib=False, complevel=4, shuffle=True,
                   export_gdm_info=True, unlimited_time=True, modify=False):
        """Store loaded data into a netCDF4 file.

        Parameters
        ----------
        fname : str
            Full path to save instrument object to netCDF
        base_instrument : gdm.Instrument or NoneType
            Class used as a comparison, only attributes that are present with
            self and not on base_instrument are written to netCDF. Using None
            assigns an unmodified gdm.Instrument object. (default=None)
        unit_label : str
            Meta data label for units (default='units')
        name_label : str
            Meta data label for variable name (default='name')
        zlib : bool
            Flag for engaging zlib compression (True - compression on)
            (default=False)
        complevel : int
            An integer flag between 1 and 9 describing the level of compression
            desired. Ignored if `zlib=False`. (default=4)
        shuffle : bool
            The HDF5 shuffle filter will be applied before compressing the data.
            This significantly improves compression. Ignored if `zlib=False`.
            (default=True)
        export_gdm_info : bool
            If True, platform, name, tag, inst_id, acknowledgements, and
            references will be appended to the file as meta data. For some
            operational uses (e.g., conversion of Level 1 to Level 2 data), it
            may be desirable to set this to false to avoid conflicting versions
            of these parameters. (default=True)
        unlimited_time : bool
             Flag specifying whether or not the epoch/time dimension should be
             unlimited; it is when the flag is True. (default=True)
        modify : bool
             Flag specifying whether or not the changes made to the Instrument
             object needed to prepare it for writing should also be made to
             this object.  If False, the current Instrument object will remain
             unchanged. (default=False)

        Raises
        ------
        ValueError
            If required kwargs are not given values

        See Also
        --------
        gdm.utils.io.to_netcdf

        """

        # Prepare the instrument object used to create the output file
        inst = self if modify else self.copy()

        # Write the output file
        gdm.utils.io.inst_to_netcdf(inst, fname=fname,
                                    base_instrument=base_instrument,
                                    unit_label=unit_label,
                                    name_label=name_label, zlib=zlib,
                                    complevel=complevel, shuffle=shuffle,
                                    export_gdm_info=export_gdm_info,
                                    unlimited_time=unlimited_time)

        return


# ----------------------------------------------------------------------------
#   Utilities and variables supporting the Instrument Object

# Hidden variable to store gdm reserved keywords. Defined here, since these
# values are used by both the Instrument class and a function defined below.
# In release 3.2.0+ `freq` will be removed.
_reserved_keywords = ['inst_id', 'tag', 'date_array', 'data_path', 'format_str',
                      'supported_tags', 'start', 'stop', 'freq', 'yr', 'doy',
                      'end_yr', 'end_doy', 'date', 'end_date', 'fname',
                      'fnames', 'stop_fname']


def _kwargs_keys_to_func_name(kwargs_key):
    """Convert from `self.kwargs` key name to the function or method name.

    Parameters
    ----------
    kwargs_key : str
        Key from `self.kwargs` dictionary

    Returns
    -------
    func_name : str
        Name of method or function associated with the input key

    """

    func_name = '_{:s}_rtn'.format(kwargs_key)
    return func_name


def _get_supported_keywords(local_func):
    """Get a dict of supported keywords.

    Parameters
    ----------
    local_func : function or method
        Method used to load data within gdm

    Returns
    -------
    out_dict : dict
        dict of supported keywords and default values

    Notes
    -----
    If the input is a partial function then the list of keywords returned only
    includes keywords that have not already been set as part of the
    functools.partial instantiation.

    """

    # Account for keywords that are treated by Instrument as args
    pre_kws = _reserved_keywords.copy()

    # Check if this is a partial function
    if isinstance(local_func, functools.partial):
        # Get keyword arguments already applied to function
        existing_kws = local_func.keywords

        # Pull out python function portion
        local_func = local_func.func
    else:
        existing_kws = {}

    # Account for keywords already set since input was a partial function
    pre_kws.extend(existing_kws.keys())

    # Get the lists of arguments and defaults. The args and kwargs are both
    # in the args list, and args are placed first.
    #
    # modified from code on
    # https://stackoverflow.com/questions/196960/
    # can-you-list-the-keyword-arguments-a-function-receives
    sig = inspect.getfullargspec(local_func)
    func_args = list(sig.args)

    # Recast the function defaults as a list instead of NoneType or tuple.
    # Inspect returns func_defaults=None when there are no defaults.
    if sig.defaults is None:
        func_defaults = []
    else:
        func_defaults = [dval for dval in sig.defaults]

    # Remove arguments from the start of the func_args list
    while len(func_args) > len(func_defaults):
        func_args.pop(0)

    # Remove pre-existing keywords from output. Start by identifying locations.
    pop_list = [i for i, arg in enumerate(func_args) if arg in pre_kws]

    # Remove pre-selected by cycling backwards through the list of indices
    for i in pop_list[::-1]:
        func_args.pop(i)
        func_defaults.pop(i)

    # Create the output dict
    out_dict = {akey: func_defaults[i] for i, akey in enumerate(func_args)}

    return out_dict


def _pass_func(*args, **kwargs):
    """Empty, default function for updatable Instrument methods."""
    pass


def _check_load_arguments_none(args, raise_error=False):
    """Ensure all arguments are None.

    Parameters
    ----------
    args : iterable object
        Variables that are to checked to ensure None
    raise_error : bool
        A flag that if True, will raise a ValueError if any one value in `args`
        is not None (default=False)

    Returns
    -------
    all_none : bool
        Flag that is True if all `args` values are None and False otherwise

    Raises
    ------
    ValueError
        If any one value in `args` is not None and `raise_error` is True

    Notes
    -----
    Used to support `.load` method checks that arguments that should be
    None are None, while also keeping the `.load` method readable

    """

    all_none = True
    for arg in args:
        if arg is not None:
            all_none = False
            if raise_error:
                estr = ''.join(('An inconsistent set of inputs have been ',
                                'supplied as input. Please double-check that ',
                                'only date, filename, or year/day of year ',
                                'combinations are provided.'))
                raise ValueError(estr)

    return all_none
