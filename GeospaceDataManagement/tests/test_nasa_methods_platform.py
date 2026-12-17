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
"""Unit tests for the common NASA platform method attributes."""

import pytest

try:
    from GeospaceDataManagement.instruments import nasa_methods
    no_nasa = False
except ImportError:
    no_nasa = True


@pytest.mark.skipif(no_nasa, reason="NASA test only")
class TestTIMEDMethods(object):
    """Unit tests for the NASA TIMED instrument methods."""

    def setup_method(self):
        """Set up the unit test environment for each method."""
        self.names = ['see', 'saber', 'guvi']
        self.module = nasa_methods.timed
        self.platform_str = '(TIMED)'
        return

    def teardown_method(self):
        """Clean up the unit test environment after each method."""

        del self.names, self.module, self.platform_str
        return

    def test_ack(self):
        """Test that the acknowledgements reference the correct platform."""

        assert self.module.ackn_str.find(self.platform_str) >= 0
        return

    def test_rules(self):
        """Test that the rules of the road exist for each instrument."""

        if hasattr(self.module, "rules_url"):
            for name in self.names:
                assert name in self.module.rules_url.keys(
                ), "No rules URL for {:}".format(name)
        return

    def test_ref(self):
        """Test that all instruments have references."""

        for name in self.names:
            assert name in self.module.refs.keys(
            ), "No reference for {:}".format(name)
        return


@pytest.mark.skipif(no_nasa, reason="NASA test only")
class TestACEMethods(TestTIMEDMethods):
    """Unit tests for the NASA ACE instrument methods."""

    def setup_method(self):
        """Set up the unit test environment for each method."""
        self.names = ['epam', 'mag', 'sis', 'swepam']
        self.module = nasa_methods.ace
        self.platform_str = 'and the ACE'
        return

    def teardown_method(self):
        """Clean up the unit test environment after each method."""

        del self.names, self.module, self.platform_str
        return

    def test_ref(self):
        """Test that no references are provided here."""

        assert not hasattr(self.module, 'refs')
        return


@pytest.mark.skipif(no_nasa, reason="NASA test only")
class TestDMSPMethods(TestTIMEDMethods):
    """Unit tests for the NASA DMSP instrument methods."""

    def setup_method(self):
        """Set up the unit test environment for each method."""
        self.names = ['ssusi']
        self.module = nasa_methods.dmsp
        self.platform_str = '(DMSP)'
        return

    def teardown_method(self):
        """Clean up the unit test environment after each method."""

        del self.names, self.module, self.platform_str
        return


@pytest.mark.skipif(no_nasa, reason="NASA test only")
class TestCNOFSMethods(TestTIMEDMethods):
    """Unit tests for the NASA C/NOFS instrument methods."""

    def setup_method(self):
        """Set up the unit test environment for each method."""
        self.names = ['ivm', 'plp', 'vefi']
        self.module = nasa_methods.cnofs
        self.platform_str = '(C/NOFS)'
        return

    def teardown_method(self):
        """Clean up the unit test environment after each method."""

        del self.names, self.module, self.platform_str
        return


@pytest.mark.skipif(no_nasa, reason="NASA test only")
class TestDE2Methods(TestTIMEDMethods):
    """Unit tests for the NASA DE2 instrument methods."""

    def setup_method(self):
        """Set up the unit test environment for each method."""
        self.names = ['lang', 'nacs', 'rpa', 'wats']
        self.module = nasa_methods.de2
        self.platform_str = 'Dynamics Explorer 2'
        return

    def teardown_method(self):
        """Clean up the unit test environment after each method."""

        del self.names, self.module, self.platform_str
        return


@pytest.mark.skipif(no_nasa, reason="NASA test only")
class TestFORMOSATMethods(TestTIMEDMethods):
    """Unit tests for the NASA FORMOSAT instrument methods."""

    def setup_method(self):
        """Set up the unit test environment for each method."""
        self.names = ['ivm']
        self.module = nasa_methods.formosat
        self.platform_str = 'R.O.C.'
        return

    def teardown_method(self):
        """Clean up the unit test environment after each method."""

        del self.names, self.module, self.platform_str
        return


@pytest.mark.skipif(no_nasa, reason="NASA test only")
class TestICONMethods(TestTIMEDMethods):
    """Unit tests for the NASA ICON instrument methods."""

    def setup_method(self):
        """Set up the unit test environment for each method."""
        self.names = ['euv', 'fuv', 'ivm', 'mighti']
        self.module = nasa_methods.icon
        self.platform_str = 'nection Explorer'
        return

    def teardown_method(self):
        """Clean up the unit test environment after each method."""

        del self.names, self.module, self.platform_str
        return


@pytest.mark.skipif(no_nasa, reason="NASA test only")
class TestIGSMethods(TestTIMEDMethods):
    """Unit tests for the NASA IGS instrument methods."""

    def setup_method(self):
        """Set up the unit test environment for each method."""
        self.names = ['gps']
        self.module = nasa_methods.igs
        self.platform_str = 'GPS Total Electron Content'
        return

    def teardown_method(self):
        """Clean up the unit test environment after each method."""

        del self.names, self.module, self.platform_str
        return


@pytest.mark.skipif(no_nasa, reason="NASA test only")
class TestISSMethods(TestTIMEDMethods):
    """Unit tests for the NASA ISS instrument methods."""

    def setup_method(self):
        """Set up the unit test environment for each method."""
        self.names = ['fpmu']
        self.module = nasa_methods.iss
        self.platform_str = 'Please acknowledge the data'
        return

    def teardown_method(self):
        """Clean up the unit test environment after each method."""

        del self.names, self.module, self.platform_str
        return


@pytest.mark.skipif(no_nasa, reason="NASA test only")
class TestMAVENMethods(TestTIMEDMethods):
    """Unit tests for the NASA MAVEN instrument methods."""

    def setup_method(self):
        """Set up the unit test environment for each method."""
        self.names = ['insitu_kp', 'mag', 'sep']
        self.module = nasa_methods.maven
        self.platform_str = '(MAVEN)'
        return

    def teardown_method(self):
        """Clean up the unit test environment after each method."""

        del self.names, self.module, self.platform_str
        return


@pytest.mark.skipif(no_nasa, reason="NASA test only")
class TestMGSMethods(TestTIMEDMethods):
    """Unit tests for the NASA MGS instrument methods."""

    def setup_method(self):
        """Set up the unit test environment for each method."""
        self.names = ['mag']
        self.module = nasa_methods.mgs
        self.platform_str = 'success of the MGS'
        return

    def teardown_method(self):
        """Clean up the unit test environment after each method."""

        del self.names, self.module, self.platform_str
        return


@pytest.mark.skipif(no_nasa, reason="NASA test only")
class TestOMNIMethods(TestTIMEDMethods):
    """Unit tests for the NASA OMNIWeb instrument methods."""

    def setup_method(self):
        """Set up the unit test environment for each method."""
        self.names = ['hro']
        self.module = nasa_methods.omni
        self.platform_str = 'omniweb'
        return

    def teardown_method(self):
        """Clean up the unit test environment after each method."""

        del self.names, self.module, self.platform_str
        return


@pytest.mark.skipif(no_nasa, reason="NASA test only")
class TestREACHMethods(TestTIMEDMethods):
    """Unit tests for the NASA REACH instrument methods."""

    def setup_method(self):
        """Set up the unit test environment for each method."""
        self.names = ['dosimeter']
        self.module = nasa_methods.reach
        self.platform_str = 'Please load a file for full'
        return

    def teardown_method(self):
        """Clean up the unit test environment after each method."""

        del self.names, self.module, self.platform_str
        return


@pytest.mark.skipif(no_nasa, reason="NASA test only")
class TestSES14Methods(TestTIMEDMethods):
    """Unit tests for the NASA SES14 instrument methods."""

    def setup_method(self):
        """Set up the unit test environment for each method."""
        self.names = ['gold']
        self.module = nasa_methods.ses14
        self.platform_str = 'Global-scale Observations of the Limb and Disk'
        return

    def teardown_method(self):
        """Clean up the unit test environment after each method."""

        del self.names, self.module, self.platform_str
        return
