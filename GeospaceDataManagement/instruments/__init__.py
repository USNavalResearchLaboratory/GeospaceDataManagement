# -*- coding: utf-8 -*-
"""Collection of test instruments for the core GeospaceDataManagement routines.

Each instrument is contained within a subpackage of this set.
"""

__test__ = ['gdm_ndtesting', 'gdm_netcdf', 'gdm_testing',
            'gdm_testmodel']
__all__ = list(__test__)

from GeospaceDataManagement.instruments import methods  # noqa 401
try:
    from GeospaceDataManagement.instruments import madrigal_methods  # noqa 401
    __madrigal__ = ['dmsp_ivm', 'dmsp_ssj', 'gnss_tec', 'jro_isr',
                    'madrigal_dst', 'madrigal_geoind', 'madrigal_timeseries',
                    'ngdc_ae', 'omni2_imf']
    __all__.extend(__madrigal__)
except ImportError as ierr:
    import GeospaceDataManagement
    GeospaceDataManagement.logger.info(ierr)

try:
    from GeospaceDataManagement.instruments import nasa_methods  # noqa 401
    __nasa__ = ['ace_epam', 'ace_mag', 'ace_sis', 'ace_swepam',
                'cnofs_ivm', 'cnofs_plp', 'cnofs_vefi', 'de2_fpi', 'de2_lang',
                'de2_nacs', 'de2_rpa', 'de2_vefi', 'de2_vefimagb', 'de2_wats',
                'dmsp_ssusi', 'formosat1_ivm', 'icon_euv', 'icon_fuv',
                'icon_ivm', 'icon_mighti', 'igs_gps', 'iss_fpmu',
                'maven_insitu_kp', 'maven_mag', 'maven_sep', 'mgs_mag',
                'omni_hro', 'reach_dosimeter', 'ses14_gold', 'timed_guvi',
                'timed_saber', 'timed_see']
    __all__.extend(__nasa__)
except ImportError as ierr:
    import GeospaceDataManagement
    GeospaceDataManagement.logger.info(ierr)

try:
    from GeospaceDataManagement.instruments import sw_methods  # noqa 401
    __sw__ = ['ace_epam', 'ace_mag', 'ace_sis', 'ace_swepam', 'cosmic_gps',
              'cosmic2_ivm', 'norp_rf', 'sw_ae', 'sw_al', 'sw_ap', 'sw_apo',
              'sw_au', 'sw_cp', 'sw_dst', 'sw_f107', 'sw_flare', 'sw_hpo',
              'sw_kp', 'sw_mgii', 'sw_polarcap', 'sw_sbfield', 'sw_ssn',
              'sw_stormprob']

    __all__.extend([inst for inst in __sw__ if inst not in __all__])
except ImportError as ierr:
    import GeospaceDataManagement
    GeospaceDataManagement.logger.info(ierr)

for inst in __all__:
    exec("from GeospaceDataManagement.instruments import {x}".format(x=inst))

del inst
