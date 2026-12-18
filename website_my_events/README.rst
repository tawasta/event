.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
   :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
   :alt: License: AGPL-3

=================
Website My Events
=================

This module adds an **Events** entry to the customer portal.

Logged-in users see their own event registrations on **My Account**. Draft
registrations are not shown.

Features
========

Portal events page
------------------

The **Events** entry on **My Account** shows the number of the user's
registrations and opens the page */my/events*. Each registration is a row
with:

* the date of the event, or of the chosen slot, as a date tile
* the event name, linked to the event page when the event is published
* the start and end time, the end without a date when it is on the same day,
  and *Ongoing* or *Ended* when the event is not upcoming
* the venue
* the ticket, the registration time and the booker, when someone else made
  the registration
* the registration status: Confirmed, Attended or Cancelled. A state that
  another module adds is shown with the label of the field, or with the
  label and colour that module gives it

The times are those of the registration's slot, or of the event when it has
no slots.

Search bar
----------

The page uses the portal's own search bar:

* sort by Event date (latest first), Event, Ticket, Status or Event Status
* filter All, Upcoming and ongoing or Past
* group by Event, Ticket, Status or Event Status, with the number of
  registrations in each group
* search in all, event, ticket, status or event status
* date filtering of the registration time and pagination

The event status (Upcoming, Ongoing, Ended) is calculated from the start and
end of the registration's slot or event.

When nothing is found, the page says so and offers to show all
registrations. A user without registrations is offered the events page.

Cancellation
------------

The module itself does not cancel registrations. With
website_event_cancellation installed, each row shows the last moment to
cancel, and a *Cancel registration* button that opens the registration's
management page, where the cancellation is confirmed under the event's
cancellation rules.

For other modules, a row has two places to add to: the label and value pairs
(*o_my_events_details*) and the status and buttons (*o_my_events_actions*).

Access rights
=============

The module gives portal users no access rights. The page reads the
registrations of the user's own contact only.

Fixed in 19.0
=============

* **Anyone logged in could cancel any registration.** In 17.0 the route
  */registration/cancel/<id>* cancelled the registration of the given number
  without checking whose it was or whether the cancellation period was still
  open, and without CSRF protection. The route is removed: the cancellation is
  done on the management page of website_event_cancellation, which checks the
  registration's secret link and the cancellation rules on the server.
* **Portal users could read all registrations.** In 17.0 portal users had
  read access to every registration and website visitor, so they could read
  the names, email addresses and phone numbers of all attendees through RPC.
  The access rights are removed.
* **The counter on My Account did not match the list.** It counted every
  registration the user could read, of all attendees and also drafts. It now
  counts the same registrations as the list.
* **Grouping mixed the groups.** Grouping with an order by name, ticket or
  event status split one group into several. The order now applies within
  each group.
* **A search that matched no status ignored the search.** Searching in
  status with a word that matched no status showed every registration. It now
  shows none.
* The dependency on website_event, whose fields the module uses, was missing.

Configuration
=============

No configuration is needed.

Usage
=====

To use this module:

#. Log in to the website.
#. Open **My Account** and click **Events**.
#. Search, filter, sort or group your registrations.

Known issues / Roadmap
======================

* Modules that extended the 17.0 page by its table cells need to target the
  element with the class *o_my_events_actions* instead.

Credits
=======

Contributors
------------

* Valtteri Lattu <valtteri.lattu@futural.fi>
* Miika Nissi <miika.nissi@futural.fi>

Maintainer
----------

.. image:: https://futural.fi/templates/tawastrap/images/logo.png
   :alt: Futural Oy
   :target: https://futural.fi/

This module is maintained by Futural Oy
