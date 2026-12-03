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
"""Module for the NASA Advanced Composition Explorer (ACE) MAG instrument.

Properties
----------
platform
    'ace'
name
    'mag_l2'
tag
    'base' or 'key'
inst_id
    '1sec', '16sec', '4min', '5min', '1hr'

References
----------
- Stone, E., Frandsen, A., Mewaldt, R. et al. The Advanced Composition Explorer.
  Space Science Reviews 86, 1–22 (1998). https://doi.org/10.1023/A:1005082526237
- Smith, C., L'Heureux, J., Ness, N. et al. The ACE Magnetic Fields Experiment.
  Space Science Reviews 86, 613–632 (1998).
  https://doi.org/10.1023/A:1005092216668

Notes
-----
- Level 1 ACE data is available through `ace_mag`.
- Release notes are located in: https://cdaweb.gsfc.nasa.gov/pub/data/ace/

Warnings
--------
- The cleaning parameters for the instrument are still under development.

"""

import datetime as dt
import functools
import numpy as np

from GeospaceDataManagement.instruments.methods import general
from GeospaceDataManagement.instruments.nasa_methods import ace
from GeospaceDataManagement.instruments.nasa_methods import cdaweb
from GeospaceDataManagement.instruments.nasa_methods import general as nasa_gen
from GeospaceDataManagement.utils import listify

# ----------------------------------------------------------------------------
# Instrument attributes

platform = 'ace'
name = 'mag_l2'
tags = {'base': 'ACE Magnetic Field Base Data',
        'key': 'ACE Magnetic Field Key Parameters'}
inst_ids = {'1sec': ['base'], '16sec': ['base', 'key'], '4min': ['base'],
            '5min': ['key'], '1hr': ['base', 'key']}

# ----------------------------------------------------------------------------
# Instrument test attributes

_test_dates = {id: {tag: dt.datetime(2022, 1, 1) for tag in inst_ids[id]}
               for id in inst_ids.keys()}

# ----------------------------------------------------------------------------
# Instrument methods

# Use standard init routine
init = functools.partial(nasa_gen.init, module=ace, name=name)


def preprocess(self):
    """Adjust dimensionality of metadata."""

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
        str_list = listify(self.data.attrs[meta_label])

        # Combine the lists of strings
        self.data.attrs[meta_label] = " ".join(str_list)

    return


# Use default clean
clean = nasa_gen.clean

# ----------------------------------------------------------------------------
# Instrument functions
#
# Use the default methods

# Set the list_files routine
strid = {'1sec': {'base': 'h3'}, '16sec': {'base': 'h0', 'key': 'k1'},
         '4min': {'base': 'h1'}, '5min': {'key': 'k0'},
         '1hr': {'base': 'h2', 'key': 'k2'}}
fname = ''.join(('ac_{sid:s}_mfi_{{year:4d}}{{month:02d}}{{day:02d}}_',
                 'v{{version:02d}}.cdf'))
supported_tags = {id: {tag: fname.format(sid=strid[id][tag])
                       for tag in inst_ids[id]}
                  for id in inst_ids.keys()}
list_files = functools.partial(general.list_files,
                               supported_tags=supported_tags)

# Set the load routine
load = ace.load

# Set the download routine
download_tags = {'1sec': {'base': 'AC_H3_MFI'},
                 '16sec': {'base': 'AC_H0_MFI', 'key': 'AC_K1_MFI'},
                 '4min': {'base': 'AC_H1_MFI'},
                 '5min': {'key': 'AC_K0_MFI'},
                 '1hr': {'base': 'AC_H2_MFI', 'key': 'AC_K2_MFI'}}

download = functools.partial(cdaweb.cdas_download, supported_tags=download_tags)

# Set the list_remote_files routine
list_remote_files = functools.partial(cdaweb.cdas_list_remote_files,
                                      supported_tags=download_tags)
