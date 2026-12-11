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
"""Unit tests for the NASA cdaweb instrument methods."""

import datetime as dt
import logging
import os
import pandas as pds
import pytest
import tempfile

import GeospaceDataManagement as gdm
from GeospaceDataManagement.utils import testing

try:
    import requests

    from GeospaceDataManagement.instruments.nasa_methods import cdaweb
    no_nasa = False
except ImportError:
    no_nasa = True


@pytest.mark.skipif(no_nasa, reason="NASA test only")
class TestCDAWeb(object):
    """Unit tests for CDAWeb methods."""

    def setup_method(self):
        """Set up the unit test environment for each method."""

        self.download_tags = gdm.instruments.timed_guvi.download_tags
        self.kwargs = {'tag': None, 'inst_id': None}
        self.saved_path = gdm.params['data_dirs']
        return

    def teardown_method(self):
        """Clean up the unit test environment after each method."""

        del self.download_tags, self.kwargs
        return

    def test_remote_file_list_connection_error_append(self):
        """Test that suggested help is appended to ConnectionError."""

        with pytest.raises(Exception) as excinfo:
            # Giving a bad remote_site address yields similar ConnectionError
            cdaweb.list_remote_files(tag='sdr-imaging', inst_id='high_res',
                                     supported_tags=self.download_tags,
                                     remote_url='https://bad/path')

        assert excinfo.type is requests.exceptions.ConnectionError
        # Check that GeospaceDataManagement appends the message
        assert str(excinfo.value).find(
            'GeospaceDataManagement -> Request potentially') > 0
        return

    def test_load_with_empty_file_list(self):
        """Test that empty data is returned if no files are requested."""

        data = cdaweb.load_xarray(fnames=[])
        assert len(data) == 0
        return

    def test_bad_load_cdf_warning(self, caplog):
        """Test that warning when cdf file does not have expected params."""

        fpath = os.path.join(gdm.test_data_path, 'empty.cdf')
        with caplog.at_level(logging.WARNING, logger='GeospaceDataManagement'):
            cdaweb.load_xarray(fnames=[fpath])

        captured = caplog.text

        # Check for appropriate warning
        assert fpath in captured
        assert "unable to load any data" in captured

        return

    def test_bad_zip_warning_get_files(self, caplog):
        """Test that warning is raised for unsupported zip method."""

        # Specifiy small file to get
        url = 'https://cdaweb.gsfc.nasa.gov/pub/000_readme.txt'
        req = requests.get(url)

        # Download to temporary location
        temp_dir = tempfile.TemporaryDirectory()

        with caplog.at_level(logging.WARNING, logger='GeospaceDataManagement'):
            cdaweb._get_file(req.content, '.', 'test.txt',
                             temp_path=temp_dir.name, zip_method='badzip')
        captured = caplog.text

        # Check for appropriate warning
        warn_msg = "not a recognized zip method"
        assert warn_msg in captured

        return

    def test_get_file_unzip_without_temp_path(self):
        """Test that warning when cdf file does not have expected params."""

        testing.eval_bad_input(cdaweb._get_file, ValueError,
                               'Temp path needs', input_args=[
                                   'remote_file', 'fake_path', 'fname'],
                               input_kwargs={'zip_method': 'zip'})
        return

    @pytest.mark.parametrize("bad_key,bad_val,err_msg",
                             [("tag", "badval", "inst_id / tag combo unknown."),
                              ("inst_id", "badval",
                               "inst_id / tag combo unknown.")])
    def test_bad_kwarg_download(self, bad_key, bad_val, err_msg):
        """Test that bad kwargs raise correct errors in download."""

        self.kwargs[bad_key] = bad_val
        input_kwargs = {'supported_tags': self.download_tags,
                        'date_array': [dt.datetime(2019, 1, 1)],
                        'data_path': self.saved_path,
                        'tag': self.kwargs['tag'],
                        'inst_id': self.kwargs['inst_id']}

        testing.eval_bad_input(cdaweb.download, ValueError, err_msg,
                               input_kwargs=input_kwargs)
        return

    @pytest.mark.parametrize("bad_key,bad_val,err_msg",
                             [("tag", "badval", "inst_id / tag combo unknown."),
                              ("inst_id", "badval",
                               "inst_id / tag combo unknown.")])
    def test_bad_kwarg_list_remote_files(self, bad_key, bad_val, err_msg):
        """Test that bad kwargs raise correct errors in list_remote_files."""

        self.kwargs[bad_key] = bad_val
        testing.eval_bad_input(
            cdaweb.list_remote_files, ValueError, err_msg,
            input_kwargs={'supported_tags': self.download_tags,
                          'tag': self.kwargs['tag'],
                          'inst_id': self.kwargs['inst_id']})
        return

    @pytest.mark.parametrize("start, stop",
                             [(None, None),
                              (dt.datetime(2009, 1, 1), None),
                              (dt.datetime(2009, 1, 1),
                               dt.datetime(2009, 1, 1)),
                              (pds.Timestamp(2009, 1, 1),
                               pds.Timestamp(2009, 1, 2))])
    def test_remote_file_list_all(self, start, stop):
        """Test that remote_file_list works for all start and stop cases."""

        self.module = gdm.instruments.cnofs_plp
        self.test_inst = gdm.Instrument(inst_module=self.module)
        files = self.test_inst.remote_file_list(start, stop)
        assert len(files) > 0
        return

    @pytest.mark.parametrize("series_out", [(True), (False)])
    def test_cdas_remote_files(self, series_out):
        """Test that cdas_list_remote_files can return pandas series."""
        start = dt.datetime(2009, 1, 1)
        stop = dt.datetime(2009, 1, 2)
        self.module = gdm.instruments.cnofs_plp
        self.test_inst = gdm.Instrument(inst_module=self.module)
        files = self.test_inst.remote_file_list(start, stop,
                                                series_out=series_out)
        if series_out is True:
            assert isinstance(files, pds.Series)
        else:
            assert isinstance(files, list)
        return
