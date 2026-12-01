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
"""Provides non-instrument specific routines for ACE data."""

from GeospaceDataManagement.instruments.nasa)methods import cdaweb

ackn_str = ' '.join(("Please acknowledge the NASA National Space Science Data",
                     "Center, the Space Physics Data Facility, and the ACE",
                     "Principal Investigator, Edward C. Stone of the",
                     "California Institute of Technology, for usage of ACE",
                     "data from this site in publications and presentations."))

refs = {'mission': ' '.join(('Stone, E., Frandsen, A., Mewaldt, R. et al.',
                             'The Advanced Composition Explorer. Space Science',
                             'Reviews 86, 1–22 (1998).',
                             'https://doi.org/10.1023/A:1005082526237')),
        'epam_l2': ' '.join(('Gold, R., Krimigis, S., Hawkins, S. et al.',
                             'Electron, Proton, and Alpha Monitor on the',
                             'Advanced Composition Explorer spacecraft.',
                             'Space Science Reviews 86, 541–562 (1998).',
                             'https://doi.org/10.1023/A:1005088115759')),
        'mag_l2': ' '.join(("Smith, C., L'Heureux, J., Ness, N. et al. The ACE",
                            "Magnetic Fields Experiment. Space Science Reviews",
                            "86, 613–632 (1998).",
                            "https://doi.org/10.1023/A:1005092216668")),
        'sis_l2': ' '.join(('Stone, E., Cohen, C., Cook, W. et al. The Solar',
                            'Isotope Spectrometer for the Advanced Composition',
                            'Explorer. Space Science Reviews 86, 357–408',
                            '(1998). https://doi.org/10.1023/A:1005027929871')),
        'swepam_l2': ' '.join(('McComas, D., Bame, S., Barker, P. et al. Solar',
                               'Wind Electron Proton Alpha Monitor (SWEPAM)',
                               'for the Advanced Composition Explorer. Space',
                               'Science Reviews 86, 563–612 (1998).',
                               'https://doi.org/10.1023/A:1005040232597'))
        }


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
    meta_translation = {'CATDESC': 'desc', 'FILLVAL': 'fill_val',
                        'LABLAXIS': 'plot_label', 'VALIDMAX': 'max_val',
                        'VALIDMIN': 'min_val', 'VAR_NOTES': 'notes'}
    data = cdaweb.load(fnames, tag=tag, inst_id=inst_id,
                       meta_translation=meta_translation,
                       drop_dims=['dim_empty', 'dim0', 'unit_time'],
                       use_cdflib=True)

    return data
