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
"""Unit tests for the NASA JHU/APL instrument methods."""

import datetime as dt
import numpy as np
import pandas as pds
import pytest

import GeospaceDataManagement as gdm

try:
    from GeospaceDataManagement.instruments.nasa_methods import jhuapl
    no_nasa = False
except ImportError:
    no_nasa = True


@pytest.mark.skipif(no_nasa, reason="NASA test only")
class TestJHUAPL(object):
    """Unit tests for the NASA JHU/APL methods."""

    def setup_method(self):
        """Set up the unit test environment for each method."""

        self.test_inst = gdm.Instrument(
            inst_module=gdm.instruments.gdm_ndtesting)
        self.var_list = ["images", "variable_profiles"]
        self.out = None
        self.comp = None
        self.epoch_date = dt.datetime(1970, 1, 1)
        return

    def teardown_method(self):
        """Clean up the unit test environment after each method."""

        del self.test_inst, self.var_list, self.out, self.comp
        return

    def set_jhuapl(self):
        """Update the test instrument to have JHUAPL varialbes."""

        if self.test_inst.empty:
            self.test_inst.load(
                date=gdm.instruments.gdm_ndtesting._test_dates[''][''])

        # Create the common string for this time using `var`
        self.test_inst['YEAR{:s}'.format(self.var_list[0])] = np.full(
            shape=self.test_inst['time'].shape, fill_value=self.test_inst.yr)
        self.test_inst['DOY{:s}'.format(self.var_list[0])] = np.full(
            shape=self.test_inst['time'].shape, fill_value=self.test_inst.doy)
        self.test_inst['TIME{:s}'.format(self.var_list[0])] = self.test_inst[
            'uts']
        self.test_inst['EPOCH'] = [self.epoch_date + dt.timedelta(seconds=sec)
                                   for sec in self.test_inst['uts'].values]

        # Add DQI masks for the multi-dim data variables
        self.test_inst['DQI_Z'] = (('time', 'z'), np.zeros(shape=(
            self.test_inst.data.sizes['time'], self.test_inst.data.sizes['z'])))
        self.test_inst['DQI_X'] = (('time', 'x'), np.zeros(shape=(
            self.test_inst.data.sizes['time'], self.test_inst.data.sizes['x'])))

        # Set some bad values for the DQI data
        self.test_inst['DQI_Z'][:, 0] = 3
        self.test_inst['DQI_Z'][:, 1] = 2
        self.test_inst['DQI_Z'][:, 2] = 1
        self.test_inst['DQI_X'][:, 0] = 3
        self.test_inst['DQI_X'][:, 1] = 2
        self.test_inst['DQI_X'][:, 2] = 1

        return

    @pytest.mark.parametrize("epoch_var", ['time', 'EPOCH'])
    def test_build_dtimes(self, epoch_var):
        """Test creation of datetime list from JHU APL times.

        Parameters
        ----------
        epoch_var : str
            Epoch variable containing time data that seconds of day will be
            obtained from if `epoch` != None

        """
        # Set up the test instrument with necessary times
        self.set_jhuapl()

        # Get the time list
        epoch = None if epoch_var == 'time' else self.epoch_date
        self.out = jhuapl.build_dtimes(self.test_inst.data, self.var_list[0],
                                       epoch=epoch, epoch_var=epoch_var)

        # Get the comparison from the Instrument index
        self.comp = [pds.to_datetime(tval).to_pydatetime()
                     for tval in self.test_inst.index]

        # Ensure the lists are equal
        gdm.utils.testing.assert_lists_equal(self.out, self.comp)
        return

    @pytest.mark.parametrize("clean_level", ['clean', 'dusty', 'dirty', 'none'])
    def test_clean_by_dqi(self, clean_level):
        """Test creation of datetime list from JHU APL times.

        Parameters
        ----------
        clean_level : str
            String denoting desired clean level

        """
        # Set up the test instrument with necessary flag arrays
        self.set_jhuapl()

        # Update the clean level
        self.test_inst.clean_level = clean_level
        self.out = {'clean': 2, 'dusty': 1, 'dirty': 1}

        # Clean the data to the desired level
        jhuapl.clean_by_dqi(self.test_inst)

        # Test that there are fill values only in the appropriate variables and
        # places
        for var in self.test_inst.variables:
            # Get the fill value for this variable
            if var in self.test_inst.variables:
                if 'fill_val' in self.test_inst[var].attrs:
                    self.comp = self.test_inst[var].attrs['fill_val']

                    try:
                        isnan = True if np.isnan(self.comp) else False
                    except TypeError:
                        isnan = False

                    if var in self.var_list and clean_level != 'none':
                        # This variable will have been cleaned
                        estr = "unmasked values in {:}".format(var)
                        if isnan:
                            assert np.isnan(self.test_inst[var][:, self.out[
                                clean_level]].values).all(), estr
                        else:
                            assert np.all(
                                self.test_inst[var][
                                    :, self.out[clean_level]].values
                                == self.comp), estr
                    else:
                        # This variable should not have any fill values
                        estr = "masked values ({:}) in {:}".format(self.comp,
                                                                   var)
                        if isnan:
                            assert not np.isnan(
                                self.test_inst[var].values).all(), estr
                        else:
                            assert not np.all(
                                self.test_inst[var].values == self.comp), estr
        return
