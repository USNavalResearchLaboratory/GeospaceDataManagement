.. _instruments-nasa:

NASA Instruments
================

.. _ace-inst-l2:

Level 2 ACE Data
----------------
NASA SPDF archives the Level 2, science quality Advanced Composition Explorer
(ACE) data.  Though this data is not available in real time, it may benefit from
additional processing when compared to the SWPC (:ref:`ace-inst`).

.. _ace_epam_l2:

ACE EPAM L2
^^^^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.ace_epam_l2
   :members:

.. _ace_mag_l2:

ACE MAG L2
^^^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.ace_mag_l2
  :members:

.. _ace_sis_l2:

ACE SIS L2
^^^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.ace_sis_l2
   :members:

.. _ace_swepam_l2:

ACE SWEPAM L2
^^^^^^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.ace_swepam_l2
  :members:

.. _cnofs-inst:

C/NOFS
------

Several of the instruments that flew onboard the Communications/Navigation
Outage Forecasting System (C/NOFS) satellite produced scientific-quality data
that is archived at SPDF.
     
.. _cnofs_ivm:

C/NOFS IVM
^^^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.cnofs_ivm
   :members:

.. _cnofs_plp:

C/NOFS PLP
^^^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.cnofs_plp
   :members:

.. _cnofs_vefi:

C/NOFS VEFI
^^^^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.cnofs_vefi
   :members:

.. _de2-inst:

DE2
---

The Dynamics Explorer 2 has a suite of in situ and remote sensing instruments
that are available.

.. _de2_fpi:

DE2 FPI
^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.de2_fpi
   :members:

.. _de2_lang:

DE2 LANG
^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.de2_lang
   :members:

.. _de2_nacs:

DE2 NACS
^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.de2_nacs
   :members:

.. _de2_rpa:

DE2 RPA
^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.de2_rpa
   :members:

.. _de2_vefi:

DE2 VEFI
^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.de2_vefi
   :members:

.. _de2_vefimag:

DE2 VEFIMAGB
^^^^^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.de2_vefimagb
   :members:

.. _de2_wats:

DE2 WATS
^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.de2_wats
   :members:

.. _dmsp_ssusi:

DMSP SSUSI
----------

.. automodule:: GeospaceDataManagement.instruments.dmsp_ssusi
   :members:

.. _formosat1_ivm:

FORMOSAT-1 IVM
--------------
FORMOSAT-1 is also known as ROCSAT.

.. automodule:: GeospaceDataManagement.instruments.formosat1_ivm
  :members:

.. _icon-inst:

ICON
----

The Ionospheric CONnection explorer (ICON) flew several instruments that
produced high-quality scientific data during their mission.

.. _icon_euv:

ICON EUV
^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.icon_euv
   :members:

.. _icon_fuv:

ICON FUV
^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.icon_fuv
   :members:

.. _icon_ivm:

ICON IVM
^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.icon_ivm
   :members:

.. _icon_mighti:

ICON MIGHTI
^^^^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.icon_mighti
   :members:

.. _igs_gps:

IGS GPS
-------

.. automodule:: GeospaceDataManagement.instruments.igs_gps
   :members:

.. _iss_fpmu:

ISS FPMU
--------

.. automodule:: GeospaceDataManagement.instruments.iss_fpmu
   :members:

.. _maven-inst:

MAVEN
-----
The Mars Atmosphere and Volatile Evolution (MAVEN) satellite has several
instruments whose data sets are available here through SPDF.

.. _maven_insitu_kp:

MAVEN IN SITU KP
^^^^^^^^^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.maven_insitu_kp
   :members:

.. _maven_mag:

MAVEN MAG
^^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.maven_mag
   :members:

.. _maven_sep:

MAVEN SEP
^^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.maven_sep
   :members:

.. _mgs_mag:

MGS MAG
-------

.. automodules:: GeospaceDataManagement.instruments.mgs_mag
   :members:

.. _omni_hro:

OMNI HRO
--------

.. automodule:: GeospaceDataManagement.instruments.omni_hro
   :members: 

.. _reach_dosimeter:

REACH DOSIMETER
---------------

.. automodule:: GeospaceDataManagement.instruments.reach_dosimeter
  :members:

.. _ses14_gold:

SES14 GOLD
----------

.. automodule:: GeospaceDataManagement.instruments.ses14_gold
   :members:

.. _timed-inst:

TIMED
-----
The Thermosphere Ionosphere Mesosphere Energetics Dynamics (TIMED) satellite
is a long-lived mission with many essential data sets that are available through
SPDF.

.. _timed_guvi:

TIMED GUVI
^^^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.timed_guvi
   :members:

.. _timed_saber:

TIMED SABER
^^^^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.timed_saber
   :members:

.. _timed_see:

TIMED SEE
^^^^^^^^^

.. automodule:: GeospaceDataManagement.instruments.timed_see
   :members:

.. _nasa-methods:

Methods
-------

Several methods exist to help download, archive, and read the SPDF data. There
are also functions to clean and process some of the data sets.

NASA General Methods
^^^^^^^^^^^^^^^^^^^^

General functions that are useful across the NASA Instruments.


.. automodule:: GeospaceDataManagement.instruments.nasa_methods.general
   :members:


NASA CDAWeb Methods
^^^^^^^^^^^^^^^^^^^

General functions that are useful for data sets hosted by CDAWeb.


.. automodule:: GeospaceDataManagement.instruments.nasa_methods.cdaweb
   :members:


NASA ACE Methods
^^^^^^^^^^^^^^^^

General functions for the Level 2 ACE data.


.. automodule:: GeospaceDataManagement.instruments.nasa_methods.ace
   :members:


NASA C/NOFS Methods
^^^^^^^^^^^^^^^^^^^

General functions for the C/NOFS data.


.. automodule:: GeospaceDataManagement.instruments.nasa_methods.cnofs
   :members:


NASA DE2 Methods
^^^^^^^^^^^^^^^^

General functions for the DE2 data.


.. automodule:: GeospaceDataManagement.instruments.nasa_methods.de2
   :members:



NASA DMSP Methods
^^^^^^^^^^^^^^^^^

General functions for the DMSP data hosted by NASA.


.. automodule:: GeospaceDataManagement.instruments.nasa_methods.dmsp
   :members:


NASA FORMOSAT Methods
^^^^^^^^^^^^^^^^^^^^^

General functions for the FORMOSAT data hosted by NASA.


.. automodule:: GeospaceDataManagement.instruments.nasa_methods.formosat
   :members:



NASA ICON Methods
^^^^^^^^^^^^^^^^^

General functions for the ICON data.


.. automodule:: GeospaceDataManagement.instruments.nasa_methods.icon
   :members:



NASA IGS Methods
^^^^^^^^^^^^^^^^

General functions for the IGS data hosted by NASA.


.. automodule:: GeospaceDataManagement.instruments.nasa_methods.igs
   :members:



NASA ISS Methods
^^^^^^^^^^^^^^^^

General functions for the ISS data hosted by NASA.


.. automodule:: GeospaceDataManagement.instruments.nasa_methods.iss
   :members:



NASA JHUAPL Methods
^^^^^^^^^^^^^^^^^^^

General functions for the data provided by JHU/APL and hosted by NASA.


.. automodule:: GeospaceDataManagement.instruments.nasa_methods.jhuapl
   :members:


NASA MAVEN Methods
^^^^^^^^^^^^^^^^^^

General functions for the NASA MAVEN data.


.. automodule:: GeospaceDataManagement.instruments.nasa_methods.maven
   :members:


NASA MAVEN Methods
^^^^^^^^^^^^^^^^^^

General functions for the NASA MAVEN data.


.. automodule:: GeospaceDataManagement.instruments.nasa_methods.maven
   :members:


NASA MGS Methods
^^^^^^^^^^^^^^^^

General functions for the NASA Mars Global Surveyor (MGS) data.


.. automodule:: GeospaceDataManagement.instruments.nasa_methods.mgs
   :members:



NASA OMNI Methods
^^^^^^^^^^^^^^^^^

General functions for the NASA OMNI data, including additional processing.


.. automodule:: GeospaceDataManagement.instruments.nasa_methods.omni
   :members:



NASA REACH Methods
^^^^^^^^^^^^^^^^^^

General functions for the NASA REACH data.


.. automodule:: GeospaceDataManagement.instruments.nasa_methods.reach
   :members:



NASA SES14 Methods
^^^^^^^^^^^^^^^^^^

General functions for the NASA SES14 (specifically GOLD) data.


.. automodule:: GeospaceDataManagement.instruments.nasa_methods.ses14
   :members:



NASA TIMED Methods
^^^^^^^^^^^^^^^^^^

General functions for the NASA TIMED data.


.. automodule:: GeospaceDataManagement.instruments.nasa_methods.timed
   :members:
