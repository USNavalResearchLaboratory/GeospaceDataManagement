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
"""Module for the OMNI HRO supporting functions."""


import numpy as np
import pandas as pds
from scipy import stats

import GeospaceDataManagement as gdm


ackn_str = ' '.join(('For full acknowledgement info, please see:',
                     'https://omniweb.gsfc.nasa.gov/html/citing.html'))

refs = {'hro': ' '.join(('J.H. King and N.E. Papitashvili, Solar',
                         'wind spatial scales in and comparisons',
                         'of hourly Wind and ACE plasma and',
                         'magnetic field data, J. Geophys. Res.,',
                         'Vol. 110, No. A2, A02209,',
                         '10.1029/2004JA010649.'))}


def time_shift_to_magnetic_poles(inst):
    """Shift OMNI times to intersection with the magnetic pole.

    Parameters
    ----------
    inst : GeospaceDataManagement.Instrument
        Instrument with OMNI HRO data

    Notes
    -----
    - Time shift calculated using distance to bow shock nose (BSN)
      and velocity of solar wind along x-direction.
    - OMNI data is time-shifted to bow shock. Time shifted again
      to intersections with magnetic pole.

    Warnings
    --------
    Use at own risk.

    """
    # Make sure there are no gaps larger than a minute.
    inst.data = inst.data.resample(**{inst.index.name: '1min'}).nearest()

    # Need to fill in Vx to get an estimate of what is going on.
    inst['Vx'] = inst['Vx'].bfill(inst.index.name)
    inst['Vx'] = inst['Vx'].ffill(inst.index.name)

    inst['BSN_x'] = inst['BSN_x'].bfill(inst.index.name)
    inst['BSN_x'] = inst['BSN_x'].ffill(inst.index.name)

    time_x = inst['BSN_x'].values * 6371.2 / -inst['Vx'].values
    idx, = np.where(np.isnan(time_x))
    if len(idx) > 0:
        gdm.logger.info(time_x[idx])
        gdm.logger.info(time_x)

    time_x_offset = [pds.DateOffset(seconds=int(tt)) for tt in time_x]
    new_index = []
    for i, time in enumerate(time_x_offset):
        new_index.append(inst.index[i] + time)

    inst.data[inst.index.name] = new_index
    inst.data = inst.data.sortby(inst.index.name)

    return


def calculate_clock_angle(inst):
    """Calculate IMF clock angle and magnitude of IMF in GSM Y-Z plane.

    Parameters
    ----------
    inst : GeospaceDataManagement.Instrument
        Instrument with OMNI HRO data

    """

    # Calculate clock angle in degrees
    clock_angle = np.degrees(np.arctan2(inst['BY_GSM'].values,
                                        inst['BZ_GSM'].values))
    clock_angle[clock_angle < 0.0] += 360.0
    inst.data['clock_angle'] = ((inst.index.name), clock_angle)

    # Calculate magnitude of IMF in Y-Z plane
    inst.data['BYZ_GSM'] = ((inst.index.name),
                            np.sqrt(inst['BY_GSM'].values**2
                                    + inst['BZ_GSM'].values**2))

    return


def calculate_imf_steadiness(inst, steady_window=15, min_window_frac=0.75,
                             max_clock_angle_std=(90.0 / np.pi),
                             max_bmag_cv=0.5):
    """Calculate IMF steadiness and add parameters to instrument data.

    Parameters
    ----------
    inst : GeospaceDataManagement.Instrument
        Instrument with OMNI HRO data
    steady_window : int
        Window for calculating running statistical moments in min (default=15)
    min_window_frac : float
        Minimum fraction of points in a window for steadiness to be calculated
        (default=0.75)
    max_clock_angle_std : float
        Maximum standard deviation of the clock angle in degrees (default=22.5)
    max_bmag_cv : float
        Maximum coefficient of variation of the IMF magnitude in the GSM
        Y-Z plane (default=0.5)

    Notes
    -----
    Uses clock angle standard deviation and the coefficient of variation of
    the IMF magnitude in the GSM Y-Z plane

    """

    # We are not going to interpolate through missing values
    rates = {'': 1, '1min': 1, '5min': 5}
    sample_rate = int(rates[inst.tag])
    max_wnum = np.floor(steady_window / sample_rate)
    if max_wnum != steady_window / sample_rate:
        steady_window = int(max_wnum * sample_rate)
        gdm.logger.warning(" ".join(("sample rate is not a factor of the",
                                     "statistical window")))
        gdm.logger.warning(" ".join(("new statistical window is",
                                     "{:.1f}".format(steady_window))))

    min_wnum = int(np.ceil(max_wnum * min_window_frac))

    # Replace the time index with an ordinal in minutes
    time_ind = inst.index.values
    imf_run = inst.data.copy()
    imf_run['ordinal'] = ((inst.index.name), [
        int((tt - time_ind[0]) / np.timedelta64(1, 'm')) for tt in time_ind])
    imf_run = imf_run.swap_dims({inst.index.name: 'ordinal'})

    # Calculate the running coefficient of variation of the BYZ magnitude
    byz_mean = imf_run['BYZ_GSM'].rolling(ordinal=steady_window, center=True,
                                          min_periods=min_wnum).mean()
    byz_std = imf_run['BYZ_GSM'].rolling(ordinal=steady_window, center=True,
                                         min_periods=min_wnum).reduce(np.nanstd,
                                                                      ddof=1)
    inst['BYZ_CV'] = ((inst.index.name), byz_std.values / byz_mean.values)

    # Calculate the running circular standard deviation of the clock angle
    circ_kwargs = {'high': 360.0, 'low': 0.0, 'nan_policy': 'omit'}
    ca_std = imf_run['clock_angle'].rolling(ordinal=steady_window, center=True,
                                            min_periods=min_wnum).reduce(
                                                stats.circstd, **circ_kwargs)
    inst['clock_angle_std'] = ((inst.index.name), ca_std.values)

    # Determine how long the clock angle and IMF magnitude are steady
    imf_steady = np.zeros(shape=inst.index.shape)

    steady = False
    for i, cv in enumerate(inst.data['BYZ_CV']):
        if steady:
            del_min = int((inst.index[i]
                           - inst.index[i - 1]).total_seconds() / 60.0)
            if np.any([np.isnan(cv),
                       np.isnan(ca_std.values[i]),
                       del_min > sample_rate]):
                # Reset the steadiness flag if fill values are encountered, or
                # if an entry is missing
                steady = False

        if cv <= max_bmag_cv and ca_std.values[i] <= max_clock_angle_std:
            # Steadiness conditions have been met
            if steady:
                imf_steady[i] = imf_steady[i - 1]

            imf_steady[i] += sample_rate
            steady = True

    inst['IMF_Steady'] = ((inst.index.name), imf_steady)
    return


def calculate_dayside_reconnection(inst):
    """Calculate the dayside reconnection rate (Milan et al. 2014).

    Parameters
    ----------
    inst : GeospaceDataManagement.Instrument
        Instrument with OMNI HRO data, requires BYZ_GSM and clock_angle

    Notes
    -----
    recon_day = 3.8 Re (Vx / 4e5 m/s)^1/3 Vx B_yz (sin(theta/2))^9/2

    """

    rearth = 6371008.8  # Earth radius in m
    sin_htheta = np.power(np.sin(np.radians(0.5 * inst['clock_angle'])), 4.5)
    byz = inst['BYZ_GSM'] * 1.0e-9  # Convert from nT to T
    vx = inst['flow_speed'] * 1000.0  # Convert to m/s from km/s

    recon_day = 3.8 * rearth * vx * byz * sin_htheta * np.power((vx / 4.0e5),
                                                                1.0 / 3.0)
    inst['recon_day'] = ((inst.index.name), recon_day.values)
    return
