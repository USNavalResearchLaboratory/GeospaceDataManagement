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
"""Module for the NASA ICON IVM instrument.

Supports the Ion Velocity Meter (IVM) onboard the Ionospheric Connections
(ICON) Explorer.

Properties
----------
platform
    'icon'
name
    'ivm'
tag
    None supported
inst_id
    'a' or 'b'

Example
-------
::

    import GeospaceDataManagement as gdm
    ivm = gdm.Instrument(platform='icon', name='ivm', inst_id='a')
    ivm.download(dt.datetime(2020, 1, 1), dt.datetime(2020, 1, 31))
    ivm.load(2020, 1)

By default, GeospaceDataManagement removes the ICON level tags from variable
names, ie, ICON_L27_Ion_Density becomes Ion_Density.  To retain the original
names, use
::

    ivm = gdm.Instrument(platform='icon', name='ivm', inst_id='a',
                         keep_original_names=True)

"""

import datetime as dt
import functools
import numpy as np

import GeospaceDataManagement as gdm
from GeospaceDataManagement.instruments.methods import general
from GeospaceDataManagement.instruments.nasa_methods import cdaweb
from GeospaceDataManagement.instruments.nasa_methods import general as nasa_gen
from GeospaceDataManagement.instruments.nasa_methods import icon

# ----------------------------------------------------------------------------
# Instrument attributes

platform = 'icon'
name = 'ivm'
tags = {'': 'Level 2 public geophysical data'}

# Note for developers: IVM-A and IVM-B face in opposite directions, and only
# one is expected to have geophysical data at a given time depending on ram
# direction. In general, IVM-A is operational when the remote instruments face
# northward, and IVM-B when the remote instruments face southward. IVM-B data
# is not available as of Jun 26 2020, as this mode has not yet been engaged.
# Bypassing tests and warning checks via the password_req flag
inst_ids = {'a': [''], 'b': ['']}
multi_file_day = True

# ----------------------------------------------------------------------------
# Instrument test attributes

_test_dates = {'a': {'': dt.datetime(2020, 1, 1)},
               'b': {'': dt.datetime(2021, 6, 15)}}
_test_load_opt = {jj: {'': {'keep_original_names': True}}
                  for jj in inst_ids.keys()}

# ----------------------------------------------------------------------------
# Instrument methods


# Use standard init routine
init = functools.partial(nasa_gen.init, module=icon, name=name)
preprocess = functools.partial(icon.preprocess, 'ICON_L27_')


def clean(self):
    """Clean ICON IVM data to the specified level.

    Note
    ----
        Supports 'clean', 'dusty', 'dirty', 'none'

    """

    # IVM variable groupings
    drift_variables = ['Ion_Velocity_X', 'Ion_Velocity_Zonal',
                       'Ion_Velocity_Meridional',
                       'Ion_Velocity_Field_Aligned',
                       'Equator_Ion_Velocity_Meridional',
                       'Equator_Ion_Velocity_Zonal',
                       'Footpoint_Zonal_Ion_Velocity_North',
                       'Footpoint_Zonal_Ion_Velocity_South',
                       'Footpoint_Meridional_Ion_Velocity_North',
                       'Footpoint_Meridional_Ion_Velocity_South',
                       'Ion_Velocity_East', 'Ion_Velocity_North',
                       'Ion_Velocity_Up',
                       'Footpoint_East_Ion_Velocity_North',
                       'Footpoint_East_Ion_Velocity_South',
                       'Footpoint_North_Ion_Velocity_North',
                       'Footpoint_North_Ion_Velocity_South',
                       'Footpoint_Up_Ion_Velocity_North',
                       'Footpoint_Up_Ion_Velocity_South']

    cross_drift_variables = ['Ion_Velocity_Z', 'Ion_Velocity_Y',
                             'Ion_Velocity_Zonal',
                             'Ion_Velocity_Meridional',
                             'Ion_Velocity_Field_Aligned',
                             'Equator_Ion_Velocity_Meridional',
                             'Equator_Ion_Velocity_Zonal',
                             'Footpoint_Zonal_Ion_Velocity_North',
                             'Footpoint_Zonal_Ion_Velocity_South',
                             'Footpoint_Meridional_Ion_Velocity_North',
                             'Footpoint_Meridional_Ion_Velocity_South',
                             'Ion_Velocity_East', 'Ion_Velocity_North',
                             'Ion_Velocity_Up',
                             'Footpoint_East_Ion_Velocity_North',
                             'Footpoint_East_Ion_Velocity_South',
                             'Footpoint_North_Ion_Velocity_North',
                             'Footpoint_North_Ion_Velocity_South',
                             'Footpoint_Up_Ion_Velocity_North',
                             'Footpoint_Up_Ion_Velocity_South']
    rpa_variables = ['Ion_Temperature', 'Ion_Density',
                     'Fractional_Ion_Density_H',
                     'Fractional_Ion_Density_O']
    if 'RPA_Flag' in self.variables:
        rpa_flag = 'RPA_Flag'
        dm_flag = 'DM_Flag'
    else:
        rpa_flag = 'ICON_L27_RPA_Flag'
        dm_flag = 'ICON_L27_DM_Flag'
        drift_variables = ['ICON_L27_' + x for x in drift_variables]
        cross_drift_variables = ['ICON_L27_' + x for x in cross_drift_variables]
        rpa_variables = ['ICON_L27_' + x for x in rpa_variables]

    if self.clean_level in ['clean', 'dusty']:
        # remove drift values impacted by RPA
        idx, = np.where(self[rpa_flag] >= 1)
        for var in drift_variables:
            self[idx, var] = np.nan
        # DM values
        idx, = np.where(self[dm_flag] >= 1)
        for var in cross_drift_variables:
            self[idx, var] = np.nan

    if self.clean_level == 'clean':
        # other RPA parameters
        idx, = np.where(self[rpa_flag] >= 2)
        for var in rpa_variables:
            self[idx, var] = np.nan

    return


# ----------------------------------------------------------------------------
# Instrument functions
#
# Use the default methods

# Set the list_files routine
fname = ''.join(('icon_l2-7_ivm-{inst_id:s}_{{year:04d}}{{month:02d}}',
                '{{day:02d}}_v{{version:02d}}r{{revision:03d}}.nc'))
supported_tags = {inst_id: {'': fname.format(inst_id=inst_id)}
                  for inst_id in ['a', 'b']}

list_files = functools.partial(general.list_files,
                               supported_tags=supported_tags)

# Set the download routine
dirstr = '/pub/data/icon/l2/l2-7_ivm-{id:s}/{{year:4d}}/'
download_tags = {'a': {'': 'ICON_L2-7_IVM-A'}, 'b': {'': 'ICON_L2-7_IVM-B'}}

download = functools.partial(cdaweb.cdas_download, supported_tags=download_tags)

# Set the list_remote_files routine
list_remote_files = functools.partial(cdaweb.cdas_list_remote_files,
                                      supported_tags=download_tags)



def load(fnames, tag='', inst_id='', keep_original_names=False):
    """Load ICON IVM data.

    Parameters
    ----------
    fnames : array-like
        iterable of filename strings, full path, to data files to be loaded.
    tag : str
        Tag name used to identify particular data set to be loaded.
        (default='')
    inst_id : str
        Instrument ID used to identify particular data set to be loaded.
        (default='')
    keep_original_names : bool
        if True then the names as given in the netCDF ICON file
        will be used as is. If False, a preamble is removed. (default=False)

    Returns
    -------
    data : xr.Dataset
        An xarray Dataset with data and meta data

    Examples
    --------
    ::

        inst = gdm.Instrument('icon', 'ivm', inst_id='a', tag='')
        inst.load(2020, 1)

    """
    data = gdm.utils.io.load_netcdf(fnames, epoch_name='Epoch',
                                    drop_meta_labels=['Valid_Max', 'Valid_Min'])

    icon.filter_ivm_metadata(data)

    return data
