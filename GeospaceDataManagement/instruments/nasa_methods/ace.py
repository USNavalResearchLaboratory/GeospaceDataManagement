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
"""Provides non-instrument specific routines for NASA ACE data."""

from GeospaceDataManagement.instruments.nasa_methods import cdaweb

ackn_str = ' '.join(("Please acknowledge the NASA National Space Science Data",
                     "Center, the Space Physics Data Facility, and the ACE",
                     "Principal Investigator, Edward C. Stone of the",
                     "California Institute of Technology, for usage of ACE",
                     "data from this site in publications and presentations."))


def load(fnames, tag='', inst_id='', **kwargs):
    """Load ACE data via xarray.

    Parameters
    ----------
    fnames : array-like
        Iterable of filename strings, full path, to data files to be loaded.
    tag : str
        Tag name used to identify particular data set to be loaded. (default='')
    inst_id : str
        Instrument ID used to identify particular data set to be loaded.
        (default='')

    Returns
    -------
    data : xr.Dataset
        An xarray Dataset with data meta data

    Notes
    -----
    Several variables relating to time stored in different formats are dropped.
    These are redundant and complicate the load procedure.

    """
    # Define more GeospaceDataManagement standard meta labels
    data = cdaweb.load_xarray(fnames, tag=tag, inst_id=inst_id,
                              epoch_name='Epoch',
                              drop_dims=['dim_empty', 'dim0', 'unit_time'])

    return data
