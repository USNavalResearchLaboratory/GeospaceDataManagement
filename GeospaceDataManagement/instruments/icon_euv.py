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
"""Module for the NASA ICON EUV instrument.

Supports the Extreme Ultraviolet (EUV) imager onboard the Ionospheric
CONnection Explorer (ICON) satellite.  Accesses local data in
netCDF format.

Properties
----------
platform
    'icon'
name
    'euv'
tag
    None supported
inst_id
    None Supported

Warnings
--------
- The cleaning parameters for the instrument are still under development.
- Only supports level-2 data.


Examples
--------
::

    import GeospaceDataManagement as gdm
    euv = gdm.Instrument(platform='icon', name='euv')
    euv.download(dt.datetime(2020, 1, 1), dt.datetime(2020, 1, 31))
    euv.load(2020, 1)

By default, GeospaceDataManagement removes the ICON level tags from variable
names, ie, ICON_L27_Ion_Density becomes Ion_Density. To retain the original
names, use
::

    euv = gdm.Instrument(platform='icon', name='euv',
                         keep_original_names=True)

"""

import datetime as dt
import functools

import GeospaceDataManagement as gdm
from GeospaceDataManagement.instruments.methods import general
from GeospaceDataManagement.instruments.nasa_methods import cdaweb
from GeospaceDataManagement.instruments.nasa_methods import general as nasa_gen
from GeospaceDataManagement.instruments.nasa_methods import icon

# ----------------------------------------------------------------------------
# Instrument attributes

platform = 'icon'
name = 'euv'
tags = {'': 'Level 2 public geophysical data'}
inst_ids = {'': ['']}

# ----------------------------------------------------------------------------
# Instrument test attributes

_test_dates = {'': {'': dt.datetime(2020, 1, 1)}}
# TODO(#2): Remove when compliant with multi-day load tests
_new_tests = {'': {'': False}}
_test_load_opt = {'': {'': {'keep_original_names': True}}}

# ----------------------------------------------------------------------------
# Instrument methods


# Use standard init routine
init = functools.partial(nasa_gen.init, module=icon, name=name)
preprocess = functools.partial(icon.preprocess, target='ICON_L26_')


def clean(self):
    """Clean ICON EUV data to the specified level."""

    var_list = ['HmF2', 'NmF2', 'Oplus']
    if 'Flag' in self.variables:
        icon_flag = 'Flag'
    else:
        icon_flag = 'ICON_L26_Flag'
        var_list = ['ICON_L26_' + x for x in var_list]

    max_val = {'clean': 1.0, 'dusty': 2.0}
    if self.clean_level in ['clean', 'dusty']:
        for var in var_list:
            self[var] = self[var].where(self[icon_flag]
                                        <= max_val[self.clean_level])
    return


# ----------------------------------------------------------------------------
# Instrument functions
#
# Use the ICON and GeospaceDataManagement methods

# Set the list_files routine
fname = ''.join(('icon_l2-6_euv_{year:04d}{month:02d}{day:02d}_',
                 'v{version:02d}r{revision:03d}.nc'))
supported_tags = {'': {'': fname}}
list_files = functools.partial(general.list_files,
                               supported_tags=supported_tags)

# Set the download routine
download_tags = {'': {'': 'ICON_L2-6_EUV'}}
download = functools.partial(cdaweb.cdas_download, supported_tags=download_tags)

# Set the list_remote_files routine
list_remote_files = functools.partial(cdaweb.cdas_list_remote_files,
                                      supported_tags=download_tags)


def load(fnames, tag='', inst_id='', keep_original_names=False):
    """Load ICON EUV data.

    Parameters
    ----------
    fnames : array-like
        Iterable of filename strings, full path, to data files to be loaded.
        This input is nominally provided by pysat itself.
    tag : str
        Tag name used to identify particular data set to be loaded.
        This input is nominally provided by pysat itself. (default='')
    inst_id : str
        Instrument ID used to identify particular data set to be loaded.
        This input is nominally provided by pysat itself. (default='')
    keep_original_names : bool
        If True then the names as given in the netCDF ICON file
        will be used as is. If False, a preamble is removed. (default=False)

    Returns
    -------
    data : xr.Dataset
        An xarray Dataset with data prepared for the pysat.Instrument

    Notes
    -----
    Any additional keyword arguments passed to Instrument upon instantiation
    are passed along to this routine.

    The 'Altitude' dimension is renamed as 'Alt' to avoid confusion with the
    'Altitude' variable when performing xarray operations

    Examples
    --------
    ::

        inst = gdm.Instrument('icon', 'euv', tag='', inst_id='a')
        inst.load(2020, 1)

    """
    # Load the data from the NetCDF file
    data = gdm.utils.io.load_netcdf(fnames, epoch_name='Epoch',
                                    decode_times=False)

    # Fix the covariance to not have duplicate dimensions
    data['ICON_L26_Model_Covariance'] = (
        ('time', 'Model', 'Model_Dim2'),
        data['ICON_L26_Model_Covariance'].values,
        data['ICON_L26_Model_Covariance'].attrs)

    # Assign coordinates
    data = data.assign_coords({ckey: data[ckey] for ckey in ['Model', 'Vectors',
                                                             'Input_Data']})

    # xarray can't merge if variable and dim names are the same
    rename_dict = {'Altitude': 'Alt', 'Model': 'Model_Dim1'}
    data = data.rename_dims(dims_dict=rename_dict)

    # Reformat the meta data
    icon.filter_euv_metadata(data)

    return data
