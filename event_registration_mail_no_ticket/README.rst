.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
   :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
   :alt: License: AGPL-3

======================================
Event Registration Mail without Ticket
======================================

* The registration confirmation mail is sent without the full page PDF ticket.
  An ordinary registration does not need a ticket to print.
* The ticket is removed from the mail template *Event: Registration
  Confirmation* when the module is installed. Updates do not change the
  template, so a ticket attached to it by hand later stays.
* When the module is uninstalled, the ticket is attached to the mail again as
  in Odoo.

Configuration
=============
\-

Usage
=====
* Install the module. Registration confirmation mails are sent without the
  ticket attachment.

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

This module is maintained by Futural Oy
