Change Log
==========
All notable changes to this project will be documented in this file.
This project adheres to [Semantic Versioning](https://semver.org/).

[0.0.3] - 2026-10-XX
--------------------
* ENH:
  - Added CDAAC instruments to the space_weather optional installation
  - Added Madrigal and NASA instruments as optional installations, as well as
    an option to install all optional instruments
  - Added the ability to turn GFZ download certificate verification on and off
  - Added a warning if some of the requested download days were not retrieved
  - Added support for unexpanded user paths during file creation
  - Standardized mock-download support for all instruments
* STY:
  - Refactored CDAAC instruments to reduce complexity
  - Refactored space weather instruments to reduce complexity
  - Refactored C/NOFS IVM cleaning to reduce complexity
  - Refactored Instrument and Files classes to reduce complexity
* BUG:
  - Fixed F10.7 data concatonation (default index name, assigning meta data)
  - Ensure Kp meta data exists before attempting access
  - Fixed bug in assigning Files attributes when they are empty
  - When updating variable names in the general instrument methods, do not
    attempt to rename variables whose names are the same.
  - Moved the xarray variable handling utilities from `io` to `utils`.
* DOC:
  - Updated redirecting links
  - Added more tutorials
  - Added material to facilitate publishing on RTDs

[0.0.2] - 2026-10-02
--------------------
* ENH:
  - Added Space Weather instruments as an optional installation
  - Allow `generate_instrument_list` to include only a subset of the instruments
* BUG:
  - Fixed assignment issue in Instrument, where meta data could not be added if
    a variable did not exist
  - Fixed assignment issue in Instrument, where xarray behaviour changed in
    more recent versions of Python
* DOC:
  - Added missing sections to docstrings
  - Added information about space weather instruments and methods

[0.0.1] - 2026-09-25
--------------------
Initial Release
