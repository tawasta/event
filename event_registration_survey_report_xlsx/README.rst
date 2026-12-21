.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
   :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
   :alt: License: AGPL-3

=====================================
Event Registration Survey Report XLSX
=====================================
* Print event registrations with their survey answers to Excel, one row per
  registration.
* The answers of all the surveys of the registration form are on the same
  row as the attendee, each survey under its own title. A registration
  without answers yet (the answers are saved a minute after the
  registration) gets its row with empty answer cells.
* The first columns tell the event, the attendee, the email, the phone, the
  company, the ticket, the status and the registration time.
* The answers have the same layout as the survey participation report:
  sections are not columns, a matrix has a column per row, comments have
  their own column, numbers and dates are Excel numbers and dates, the
  header rows and the event and attendee columns stay visible when
  scrolling, and the columns can be filtered.
* Only the answers of the registration form surveys are printed, not the
  event's own registration questions nor feedback surveys.

Configuration
=============
* The user needs survey user rights (Surveys / User) to see and print the
  report, as it holds survey answers.

Usage
=====
* Open Events > Registrations (or the attendees of an event), select the
  registrations and click Print > Registrations with Survey Answers (Excel).

Known issues / Roadmap
======================
\-

Credits
=======

Contributors
------------

* Valtteri Lattu <valtteri.lattu@futural.fi>

Maintainer
----------

.. image:: https://futural.fi/templates/tawastrap/images/logo.png
   :alt: Futural Oy
   :target: https://futural.fi/

This module is maintained by Futural Oy.
