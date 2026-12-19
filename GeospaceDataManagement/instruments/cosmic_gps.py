# -*- coding: utf-8 -*-
# Full license can be found in License.md
# Full author list can be found in CITATION.cff
#
# ----------------------------------------------------------------------------
# Original Authors: pysat development team, (c) 2023 pysat
#
# Modified 2026+
# This is a U.S. government work and not under copyright protection in the U.S.
#
#
# DISTRIBUTION STATEMENT A: Approved for public release. Distribution is
# unlimited.
# ----------------------------------------------------------------------------
"""Loads data from the F3/COSMIC satellite.

The Formosat-3 (F3)/Constellation Observing System for Meteorology, Ionosphere,
and Climate (COSMIC) is comprised of six satellites in LEO with GPS receivers.
The occultation of GPS signals by the atmosphere provides a measurement of
atmospheric parameters. Data downloaded from the COSMIC Data Analaysis
and Archival Center.

Default behavior is to search for the 2013 re-processed data first, then the
post-processed data as recommended on
https://cdaac-www.cosmic.ucar.edu/cdaac/products.html

Properties
----------
platform
    'cosmic'
name
    'gps' for Radio Occultation profiles
tag
    Select profile type, or scintillation, using one of the following keys:
        - 'ionprf': 'Ionospheric Profiles',
        - 'wetprf': 'Atmospheric profiles with moisture',
        - 'atmprf': 'Atmospheric profiles without moisture',
        - 'eraprf': 'ERA-40 Interim reanalysis data',
        - 'gfsprf': 'NCEP operational analysis data',
        - 'ionphs': 'Ionospheric excess phase',
        - 'podtec': 'Absolute Total Electron Content and auxiliary data',
        - 'scnlv1': 'S4 scintillation index and auxiliary data'
inst_id
    None supported
altitude_bin
    Number of kilometers to bin altitude profiles by when loading.
    Works for all files except tag='scnlv1', 'podtec', or 'ionphs'.

Warnings
--------
- Routine was not produced by COSMIC team
- Files are labeled with times at minute resolution which can result in multiple
  COSMIC data profiles at the same time. GeospaceDataManagement requires that
  instruments have monotonic and unique times. To meet these requirements a
  time shift (based upon file/data parameters) is added to each profile to
  ensure all times are unique. This time shift within a minute
  is not considered significant given the released data structure.
  For level-1b data files time shifts are distributed throughout the minute,
  for level-2 files the time shifts are less than .0001 seconds.
  The difference in time distribution is related to the availability of a
  unique combination of parameters at the different file levels.

"""

import datetime as dt
import functools

import numpy as np
import pandas as pds
import xarray as xr

import GeospaceDataManagement as gdm
from GeospaceDataManagement.instruments.sw_methods import cdaac
from GeospaceDataManagement.utils import files as futils


# ----------------------------------------------------------------------------
# Instrument attributes

platform = 'cosmic'
name = 'gps'

tags = {'ionprf': 'Ionospheric Profiles',
        'wetprf': 'Atmospheric profiles with moisture',
        'atmprf': 'Atmospheric profiles without moisture',
        'eraprf': 'ERA-40 Interim reanalysis data',
        'gfsprf': 'NCEP operational analysis data',
        'ionphs': 'Ionospheric excess phase',
        'podtec': 'Absolute Total Electron Content and auxiliary data',
        'scnlv1': 'S4 scintillation index and auxiliary data'}

inst_ids = {'': list(tags.keys())}

# Translate tags to levels and camelcase names
tag_translation = {'ionphs': {'level': 'level1b', 'substr': 'ionPhs'},
                   'podtec': {'level': 'level1b', 'substr': 'podTec'},
                   'scnlv1': {'level': 'level1b', 'substr': 'scnLv1'},
                   'ionprf': {'level': 'level2', 'substr': 'ionPrf'},
                   'wetprf': {'level': 'level2', 'substr': 'wetPrf'},
                   'atmprf': {'level': 'level2', 'substr': 'atmPrf'},
                   'eraprf': {'level': 'level2', 'substr': 'eraPrf'},
                   'gfsprf': {'level': 'level2', 'substr': 'gfsPrf'}}

coord_translation = {
    'ionprf': ['MSL_alt', 'GEO_lat', 'GEO_lon', 'OCC_azi'],
    'atmprf': ['MSL_alt', 'Lat', 'Lon', 'Azim'],
    'sonprf': ['MSL_alt', 'lat', 'lon'],
    'wetprf': ['MSL_alt', 'Lat', 'Lon'],
    'eraprf': ['MSL_alt', 'Lat', 'Lon', 'Pres', 'Temp', 'Vp', 'Ref'],
    'gfsprf': ['MSL_alt', 'Pres', 'Temp', 'Vp', 'Ref'],
    'ionphs': ['caL1Snr', 'pL1Snr', 'pL2Snr', 'xLeo', 'yLeo', 'zLeo', 'xdLeo',
               'ydLeo', 'zdLeo', 'xGps', 'yGps', 'zGps', 'xdGps', 'ydGps',
               'zdGps', 'exL1', 'exL2'],
    'podtec': ['x_GPS', 'y_GPS', 'z_GPS', 'x_LEO', 'y_LEO', 'z_LEO', 'TEC',
               'elevation', 'caL1_SNR', 'pL2_SNR', 'profile_time'],
    'scnlv1': ['alt_s4max', 'lat_s4max', 'lon_s4max', 'lct_s4max']}

# ----------------------------------------------------------------------------
# Instrument test attributes

_test_dates = {'': {tag: dt.datetime(2014, 5, 1) for tag in inst_ids['']}}

# TODO(#2): Remove when compliant with multi-day load tests
_new_tests = {'': {tag: False for tag in inst_ids['']}}

# ----------------------------------------------------------------------------
# Instrument methods


def init(self):
    """Initialize the Instrument object with instrument specific values.

    Notes
    -----
    Runs once upon instantiation.

    """
    ack = ' '.join((''))
    refs = ' '.join(('Y. Liou et al., "FORMOSAT-3/COSMIC GPS',
                     'Radio Occultation Mission: Preliminary',
                     'Results," in IEEE Transactions on',
                     'Geoscience and Remote Sensing, vol. 45,',
                     'no. 11, pp. 3813-3826, Nov. 2007, doi:',
                     '10.1109/TGRS.2007.903365.\n',
                     'Additional information can be found at',
                     'https://cdaac-www.cosmic.ucar.edu/cdaac/doc/cosmic.html'))
    self.acknowledgements = ack
    self.references = refs
    gdm.logger.info(ack)

    return


def clean(self):
    """Return COSMIC GPS data cleaned to the specified level.

    Notes
    -----
    Supports 'clean', 'dusty', 'dirty'

    """
    if self.tag == 'ionprf':
        # Ionosphere density profiles
        if self.clean_level == 'clean':
            # Filter out profiles where source provider processing doesn't work.
            self.data = self.data.where(self['edmaxalt'] != -999., drop=True)
            self.data = self.data.where(self['edmax'] != -999., drop=True)

            # Ensure 'edmaxalt' in "reasonable" range.
            self.data = self.data.where(((self['edmaxalt'] >= 175.)
                                        & (self['edmaxalt'] <= 475.)),
                                        drop=True)

            # Filter densities when negative.
            dens_copy = self['ELEC_dens'].values
            for i, profile in enumerate(self['time']):
                # Take out all densities below any altitude (< 325 km) with
                # a negative density.
                idx, = np.where((self[i, :, 'ELEC_dens'] < 0)
                                & (self[i, :, 'MSL_alt'] <= 325))
                if len(idx) > 0:
                    dens_copy[i, 0:idx[-1] + 1] = np.nan

                # Take out all densities above any altitude > 325 km with a
                # negative density.
                idx, = np.where((self[i, :, 'ELEC_dens'] < 0)
                                & (self[i, :, 'MSL_alt'] > 325))
                if len(idx) > 0:
                    dens_copy[i, idx[0]:] = np.nan
            self[:, :, 'ELEC_dens'] = dens_copy

            # Do an altitude density gradient check to reduce number of
            # cycle slips.
            densDiff = self['ELEC_dens'].diff(dim='RO')
            altDiff = self['MSL_alt'].diff(dim='RO')
            normGrad = (densDiff / (altDiff * self[:, :-1, 'ELEC_dens']))

            # Calculate maximum gradient per profile.
            normGrad = normGrad.max(dim='RO')

            # Remove profiles with high altitude gradients
            self.data = self.data.where(normGrad <= 1.)

    elif self.tag == 'scnlv1':
        # Scintillation files
        if self.clean_level == 'clean':
            # Filter out profiles where source provider processing doesn't work.
            self.data = self.data.where(self['alttp_s4max'] != -999., drop=True)
            self.data = self.data.where(self['s4max9sec'] != -999., drop=True)

    return


# ----------------------------------------------------------------------------
# Instrument functions
#

# Set the list_files routine
def list_files(tag='', inst_id='', data_path=None, format_str=None):
    """Return a Pandas Series of every file for chosen satellite data.

    Parameters
    ----------
    tag : str
        Denotes type of file to load. (default='')
    inst_id : str or NoneType
        Specifies the satellite ID for a constellation.  Not used.
        (default='')
    data_path : str or NoneType
        Path to data directory.  If None is specified, the value previously
        set in Instrument.files.data_path is used.  (default=None)
    format_str : str or NoneType
        User specified file format not supported here. (default=None)

    Returns
    -------
    file_list : pds.Series
        A series containing the verified available files

    """
    estr = 'Building a list of COSMIC files, which can possibly take time. '
    gdm.logger.info('{:s}~1s per 100K files'.format(estr))

    # Note that Files.from_os() could be used here except for the fact
    # that there are multiple COSMIC files per given time.
    # Instead, we follow from_os() except a fictional amount of time
    # is added to file times based upon the satellite and ground station
    # numbers to ensure there are no file collisions.

    # Overloading revision and cycle keyword below
    if format_str is None:
        # COSMIC file format string
        if tag_translation[tag]['level'] == 'level2' or (tag == 'ionphs'):
            format_str = ''.join(('*/*/*_C{revision:03d}.{year:04d}.',
                                  '{day:03d}.{hour:02d}.{minute:02d}.',
                                  'G{cycle:02d}_{version:04d}.????_nc'))
        elif tag_translation[tag]['level'] == 'level1b':
            format_str = ''.join(('*/*/*_C{revision:03d}.{year:04d}.',
                                  '{day:03d}.{hour:02d}.{minute:02d}.',
                                  '????.G{cycle:02d}.??_{version:04d}.????_nc'))

    # Process format string to get string to search for
    search_dict = futils.construct_searchstring_from_format(format_str)
    search_str = search_dict['search_string']

    # Perform local file search
    files = futils.search_local_system_formatted_filename(data_path, search_str)

    # We have a list of files, now we need to extract the information
    # from the areas identified by format_str.
    stored = futils.parse_fixed_width_filenames(files, format_str)

    # Process info
    # TODO(#2): This may cause an issue with the new tests
    if stored['year'] is not None:
        year = np.array(stored['year'])
        day = np.array(stored['day'])
        hour = np.array(stored['hour'])
        minute = np.array(stored['minute'])
        ver = np.array(stored['version'])

        # Satellite ID pulled out as revision
        rev = np.array(stored['revision'])

        # Ground Station pulled out as 'cycle'
        gs = np.array(stored['cycle'])

        # Create UTS time. Done with caution in case parsing above
        # wasn't correct for some reason.
        try:
            uts = hour * 3600.0 + minute * 60.0
        except TypeError as err:
            raise TypeError(' '.join(('unable to construct time from',
                                      'filename\n{:}'.format(str(err)))))

        # Add shift in time based upon ground station and satellite ID
        # to ensure files named by the minute are unique.
        uts += rev * 0.01 + gs * 0.0001

        index = gdm.utils.time.create_datetime_index(year=year, day=day,
                                                     uts=uts)
        if not index.is_unique:
            # Look for duplicate times but different versions
            dups = index[index.duplicated()].unique()
            if len(dups) > 0:
                # Keep the highest version for duplicated times
                version = pds.Series(ver, index=index)
                frame = pds.DataFrame({'files': files, 'revive': version,
                                       'time': index}, index=index)
                frame = frame.sort_values(by=['time', 'revive'],
                                          ascending=[True, False])
                frame = frame.drop_duplicates(subset='time', keep='first')
                stored['files'] = frame['files'].values
                index = frame.index

            if not index.is_unique:
                raise ValueError(' '.join(('Generated non-unique datetimes for',
                                           'COSMIC within list_files.')))

        # Store file names with unique times in index
        file_list = np.array(stored['files'])
        file_list = pds.Series(file_list, index=index)
    else:
        file_list = pds.Series(None, dtype='object')

    return file_list


def load(fnames, tag='', inst_id='', altitude_bin=None, altitude_bin_num=300):
    """Load COSMIC GPS files.

    Parameters
    ----------
    fnames : pds.Series
        Series of filenames
    tag : str
        tag (default='')
    inst_id : str
        satellite id, not used (default='')
    altitude_bin : int or NoneType
        Number of kilometers to bin altitude profiles by when loading.
        Works for all files except tag='scnlv1', 'podtec', or 'ionphs' as
        `MSL_alt` is required in the file. If None, no binning performed.
        (default=None)
    altitude_bin_num : int
        Number of bins to use when binning profile altitude if
        `altitude_bin` is not None. (default=300)

    Returns
    -------
    output : xr.Dataset
        Object containing satellite data

    Raises
    ------
    ValueError
        If the optional keyword arguments are not appropriate.

    """

    # Input check.
    if altitude_bin is not None:
        if tag in ['podtec', 'scnlv1', 'ionphs']:
            estr = ' '.join(['altitude_bin keyword only supported if `MSL_alt`',
                             'present in the file.'])
            raise ValueError(estr)

    num = len(fnames)
    # Make sure there are files to read.
    if num != 0:
        coords = {}
        # Specify additional coords for datasets with nonstandard dimensions.
        if tag == 'atmprf':
            temp_keys = ['OL_vec2', 'OL_vec1', 'OL_vec3', 'OL_vec4']
            dim_label = 'dim1'
            for key in temp_keys:
                coords[key] = dim_label

            temp_keys = ['OL_ipar', 'OL_par', 'ies', 'hes', 'wes']
            dim_label = 'dim2'
            for key in temp_keys:
                coords[key] = dim_label

        # Call generalized load_files routine.
        output = cdaac.load_cosmic_files(fnames, tag=tag, inst_id=inst_id,
                                         coords=coords)

        # Create and add the datetime index.
        output = cdaac.add_cosmic_time_index(output, tag,
                                             tag_translation[tag]['level'],
                                             epoch_name='time')

        # Set up coordinates, depending upon file type.
        coord_labels = coord_translation[tag]

        # Apply coordinates to loaded data.
        output = output.set_coords(coord_labels)

        # Bin by altitude is requested by user
        if altitude_bin is not None and 'MSL_alt' in coord_labels:
            output = cdaac.bin_cosmic_by_alt(output, altitude_bin,
                                             altitude_bin_num)

        # Use the first available file to pick out meta information
        cdaac.add_cosmic_metadata(fnames, output, unit_label='units',
                                  name_label='long_name', note_label='notes',
                                  fill_label='_FillValue')
    else:
        # No data.
        output = xr.Dataset(None)

    return output


# Use general CDAAC download routine.
download_tags = {
    '': {tag:
         {'remote_dir': ''.join(('gnss-ro/cosmic1/repro2013/',
                                 tag_translation[tag]['level'],
                                 '/{year:4d}/{day:03d}/')),
          'tar_name': ''.join((tag_translation[tag]['substr'],
                               '_repro2013_{year:4d}_{day:03d}.tar.gz')),
          'backup': ['repro2013', 'postProc']} for tag in tags.keys()}}
download = functools.partial(cdaac.download, supported_tags=download_tags,
                             sub_path=True)
