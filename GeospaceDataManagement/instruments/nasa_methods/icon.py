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
"""Provides non-instrument specific routines for ICON data."""

import GeospaceDataManagement as gdm
from GeospaceDataManagement.instruments.methods import general


ackn_str = ''.join(('This is a data product from the NASA Ionospheric ',
                    'Connection Explorer mission, an Explorer launched ',
                    'at 21:59:45 EDT on October 10, 2019.\n\nGuidelines ',
                    'for the use of this product are described in the ',
                    'ICON Rules of the Road  ',
                    '(https://icon.ssl.berkeley.edu/Data).',
                    '\n\nResponsibility for the mission science ',
                    'falls to the Principal Investigator, Dr. ',
                    'Thomas Immel at UC Berkeley:\nImmel, T.J., ',
                    'England, S.L., Mende, S.B. et al. Space Sci Rev ',
                    '(2018) 214: 13. ',
                    'https://doi.org/10.1007/s11214-017-0449-2\n\n',
                    'Responsibility for the validation of the L1 data ',
                    'products falls to the instrument lead investigators/',
                    'scientists.\n* EUV: Dr. Eric Korpela :  https://',
                    'doi.org/10.1007/s11214-017-0384-2\n * FUV: Dr. Harald ',
                    'Frey : https://doi.org/10.1007/s11214-017-0386-0\n* ',
                    'MIGHTI: Dr. Christoph Englert : https://doi.org/10.10',
                    '07/s11214-017-0358-4, and https://doi.org/10.1007/s11',
                    '214-017-0374-4\n* IVM: Dr. Roderick Heelis : ',
                    'https://doi.org/10.1007/s11214-017-0383-3\n\n ',
                    'Responsibility for the validation of the L2 data ',
                    'products falls to those scientists responsible for ',
                    'those products.\n * Daytime O and N2 profiles: Dr. ',
                    'Andrew Stephan : ',
                    'https://doi.org/10.1007/s11214-018-0477-6\n* Daytime ',
                    '(EUV) O+ profiles: Dr. Andrew Stephan : ',
                    'https://doi.org/10.1007/s11214-017-0385-1\n* ',
                    'Nighttime (FUV) O+ profiles: Dr. Farzad Kamalabadi : ',
                    'https://doi.org/10.1007/s11214-018-0502-9\n* Neutral',
                    ' Wind profiles: Dr. Jonathan Makela :',
                    ' https://doi.org/10.1007/s11214-017-0359-3\n* ',
                    'Neutral Temperature profiles: Dr. Christoph Englert ',
                    ': https://doi.org/10.1007/s11214-017-0434-9\n* Ion ',
                    'Velocity Measurements : Dr. Russell Stoneback : ',
                    'https://doi.org/10.1007/s11214-017-0383-3\n\n',
                    'Responsibility for Level 4 products falls to those ',
                    'scientists responsible for those products.\n*',
                    ' Hough Modes : Dr. Chihoko Yamashita :  ',
                    'https://doi.org/10.1007/s11214-017-0401-5\n* TIEGCM : ',
                    'Dr. Astrid Maute : ',
                    'https://doi.org/10.1007/s11214-017-0330-3\n* ',
                    'SAMI3 : Dr. Joseph Huba : ',
                    'https://doi.org/10.1007/s11214-017-0415-z\n\n',
                    'Pre-production versions of all above papers are ',
                    'available on the ICON website.\n\nOverall validation ',
                    'of the products is overseen by the ICON Project ',
                    'Scientist, Dr. Scott England.\n\nNASA oversight for ',
                    'all products is provided by the Mission Scientist, ',
                    'Dr. Jeffrey Klenzing.\n\nUsers of these data should ',
                    'contact and acknowledge the Principal Investigator ',
                    'Dr. Immel and the party directly responsible for the ',
                    'data product (noted above) and acknowledge NASA ',
                    'funding for the collection of the data used in the ',
                    'research with the following statement : "ICON is ',
                    'supported by NASA’s Explorers Program through ',
                    'contracts NNG12FA45C and NNG12FA42I".\n\nThese data ',
                    'are openly available as described in the ICON Data ',
                    'Management Plan available on the ICON website ',
                    '(https://icon.ssl.berkeley.edu/Data).'))

refs = {'euv': ' '.join(('Stephan, A.W., Meier, R.R., England, S.L. et al.',
                         'Daytime O/N2 Retrieval Algorithm for the Ionospheric',
                         'Connection Explorer (ICON). Space Sci Rev 214, 42',
                         '(2018). https://doi.org/10.1007/s11214-018-0477-6\n',
                         'Stephan, A.W., Korpela, E.J., Sirk, M.M. et al.',
                         'Daytime Ionosphere Retrieval Algorithm for the',
                         'Ionospheric Connection Explorer (ICON). Space Sci',
                         'Rev 212, 645–654 (2017).',
                         'https://doi.org/10.1007/s11214-017-0385-1')),
        'fuv': ' '.join(('Kamalabadi, F., Qin, J., Harding, B.J. et al.',
                         'Inferring Nighttime Ionospheric Parameters with the',
                         'Far Ultraviolet Imager Onboard the Ionospheric',
                         'Connection Explorer. Space Sci Rev 214, 70 (2018).',
                         'https://doi.org/10.1007/s11214-018-0502-9')),
        'ivm': ' '.join(('Heelis, R.A., Stoneback, R.A., Perdue, M.D. et al.',
                         'Ion Velocity Measurements for the Ionospheric',
                         'Connections Explorer. Space Sci Rev 212, 615–629',
                         '(2017). https://doi.org/10.1007/s11214-017-0383-3')),
        'mighti': ' '.join(('Harding, B.J., Makela, J.J., Englert, C.R. et al.',
                            'The MIGHTI Wind Retrieval Algorithm: Description',
                            'and Verification. Space Sci Rev 212, 585–600',
                            '(2017).',
                            'https://doi.org/10.1007/s11214-017-0359-3\n',
                            'Stevens, M.H., Englert, C.R., Harlander, J.M. et',
                            'al. Retrieval of Lower Thermospheric Temperatures',
                            'from O2 A Band Emission: The MIGHTI Experiment on',
                            'ICON. Space Sci Rev 214, 4 (2018).',
                            'https://doi.org/10.1007/s11214-017-0434-9')),
        'mission': ' '.join(('Immel, T.J., England, S.L., Mende, S.B. et al.',
                             'The Ionospheric Connection Explorer Mission:',
                             'Mission Goals and Design. Space Sci Rev 214, 13',
                             '(2018).',
                             'https://doi.org/10.1007/s11214-017-0449-2\n'))}

# Define clean warnigns for fuv
fuv_clean_warnings = {level: [('logger', 'WARN',
                               'Cleaning actions for ICON FUV are',
                               level)] for level in ['clean', 'dusty', 'dirty']}


def preprocess(self, target, keep_original_names=False):
    """Remove variable preambles.

    Parameters
    ----------
    target : str
        Leading text to remove or 'preamble' to use `remove_preamble`
    keep_original_names : bool
        if True then the names as given in the netCDF ICON file
        will be used as is. If False, a preamble is removed. (default=False)

    """

    if not keep_original_names:
        if target == 'preabmle':
            remove_preamble(self)
        else:
            general.remove_leading_text(self, target=target)
    return


def remove_preamble(inst):
    """Remove preambles in variable names.

    Parameters
    -----------
    inst : GeospaceDataManagement.Instrument
        ICON FUV or MIGHTI Instrument class object

    """
    id_str = inst.inst_id.upper()

    target = {'los_wind_green': 'ICON_L21_',
              'los_wind_red': 'ICON_L21_',
              'vector_wind_green': 'ICON_L22_',
              'vector_wind_red': 'ICON_L22_',
              'temperature': ['ICON_L1_MIGHTI_{id:s}_'.format(id=id_str),
                              'ICON_L23_MIGHTI_{id:s}_'.format(id=id_str),
                              'ICON_L23_'],
              'day': 'ICON_L24_',
              'night': 'ICON_L25_'}
    general.remove_leading_text(inst, target=target[inst.tag])

    return


def filter_euv_metadata(data):
    """Filter EUV metadata to remove warnings during loading.

    Parameters
    ----------
    data : xr.Dataset
        Data set with meta data attributes

    """
    var_list = ['ICON_L26_Ancillary_Filename', 'ICON_L26_Flag_Details',
                'ICON_L26_Input_Filename', 'ICON_L26_Processing_Date',
                'ICON_L26_UTC_Time']

    for var in var_list:
        if var in data.data_vars.keys():
            data[var].attrs['FillVal'] = np.nan

    # Deal with string arrays
    for var in data.data_vars.keys():
        if 'Var_Notes' in data[var].attrs.keys():
            data[var].attrs['Var_Notes'] = ' '.join(gdm.utils.listify(
                data[var].attrs['Var_Notes']))

        if 'FieldNam' in data[var].attrs.keys():
            data[vkey].attrs['plot'] = data[vkey].attrs['FieldNam']
            del data[vkey].attrs['FieldNam']

    return


def filter_fuv_metadata(data):
    """Filter FUV metadata to remove warnings during loading.

    Parameters
    ----------
    data : xr.Dataset
        Data with meta data in the attributes

    """
    # Update the fill value for certain data variables
    var_list = ['ICON_L24_UTC_Time', 'ICON_L25_Inversion_Method']
    for var in var_list:
        if var in data.data_vars.keys():
            data[var].attrs['FillVal'] = np.nan

    # Update the fill, min, and max values for certain data variables
    var_list = ['ICON_L25_Start_Times', 'ICON_L25_Stop_Times',
                'ICON_L25_UTC_Time']
    for var in var_list:
        if var in data.data_vars.keys():
            data[var].attrs['FillVal'] = np.nan
            data[var].attrs['ValidMin'] = np.nan
            data[var].attrs['ValidMax'] = np.nan

    # Deal with string arrays and rename attribute labels
    meta_translation = {'FieldNam': 'plot', 'LablAxis': 'axis',
                        'FIELDNAM': 'plot', 'LABLAXIS': 'axis',
                        'Bin_Location': 'bin_loc'}

    for var in data.data_vars.keys():
        if 'Var_Notes' in data[var].attrs.keys():
            data[var].attrs['Var_Notes'] = ' '.join(gdm.utils.listify(
                data[var].attrs['Var_Notes']))

        # Rename attribute labels
        for mkey in meta_translation.keys():
            if mkey in data[var].attrs.keys():
                if meta_translation[mkey] not in data[var].attrs.keys():
                    data[var].attrs[meta_translation[mkey]] = data[var].attrs[
                        mkey]
                del data[var].attrs[mkey]
    return


def filter_ivm_metadata(data):
    """Filter IVM metadata to remove warnings during loading.

    Parameters
    ----------
    data : xr.Dataset
        Data with meta data in the attributes

    """
    meta_translation = {'FieldNam': 'plot', 'LablAxis': 'axis',
                        'ScaleTyp': 'scale', '_FillValue': 'FillVal'}

    if 'ICON_L27_UTC_Time' in data.data_vars.keys():
        data['ICON_L27_UTC_Time'].attrs['ValidMax'] = np.inf
        data['ICON_L27_UTC_Time'].attrs['ValidMin'] = 0

    for var in data.data_vars.keys():
        # Deal with string arrays
        if 'Var_Notes' in data[var].attrs.keys():
            data[var].attrs['Var_Notes'] = ' '.join(gdm.utils.listify(
                data[var].attrs['Var_Notes']))

        # Rename meta data labels
        for mkey in meta_translation.keys():
            if mkey in data[var].attrs.keys():
                if not meta_translation[mkey] in data[var].attrs.keys():
                    data[var].attrs[meta_translation[mkey]] = data[var].attrs[
                        mkey]
                del data[var].attrs[mkey]
    return


def filter_mighti_metadata(data):
    """Filter MIGHTI metadata to remove warnings during loading.

    Parameters
    ----------
    data : xr.Dataset
        Data with meta data in the attributes

    """
    meta_translation = {'FieldNam': 'plot', 'LablAxis': 'axis',
                        'FIELDNAM': 'plot', 'LABLAXIS': 'axis',
                        'Bin_Location': 'bin_loc',
                        'Bin_location': 'bin_loc'}
    var_list = ['ICON_L22_UTC_Time', 'ICON_L21_Top_Layer_Model',
                'ICON_L21_UTC_Time']

    # Deal with fill values
    for var in var_list:
        if var in data:
            data[var].attrs['FillVal'] = np.nan

    # Update all data with meta data
    for var in data.data_vars.keys():
        # Deal with string arrays
        if 'Var_Notes' in data[var].attrs.keys():
            data[var].attrs['Var_Notes'] = ' '.join(gdm.utils.listify(
                data[var].attrs['Var_Notes']))

        # Rename labels
        for mkey in meta_translation.keys():
            if mkey in data[var].attrs.keys():
                if not meta_translation[mkey] in data[var].attrs.keys():
                    data[var].attrs[meta_translation[mkey]] = data[var].attrs[
                        mkey]
                del data[var].attrs[mkey]

    return
