.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
   :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
   :alt: License: AGPL-3

==========================
Website Event Waiting List
==========================
* This module adds a waiting list functionality to Events. When on waiting list and free seats become available, an email with a confirmation link is sent.
* Extends website_event_cancellation to allow cancellation/confirmation of registrations through a url link sent by email.

Configuration
=============
* When the waiting list is used, set the attendee limit on the event only and leave the "Maximum" of the tickets empty.

Usage
=====
* Enable waiting list for an event by toggling it on event view.
* When maximum attendees to an event is reached, further registrations go to a waiting list.
* If tickets are used and ticket is sold out, registrations go to waiting list.
* On events with several ticket types, a waiting list quantity can be selected for each ticket once the event's attendee limit is reached.
* You can attach an email scheduler to an Event to send automatic emails to waiting list when more seats are available. The scheduler is run when the event is saved with a changed attendee limit, so raising the limit notifies the waiting list, and editing the limit on the event form does not fail.
* Portal users and visitors can register to an event with a waiting list without access rights to the event's email schedulers.

Known issues / Roadmap
======================
\-

Credits
=======

Contributors
------------

* Miika Nissi <miika.nissi@futural.fi>
* Timo Talvitie <timo.talvitie@futural.fi>
* Valtteri Lattu <valtteri.lattu@futural.fi>

Maintainer
----------

.. image:: https://futural.fi/templates/tawastrap/images/logo.png
   :alt: Futural Oy
   :target: https://futural.fi/

This module is maintained by Futural Oy
