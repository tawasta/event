.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
   :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
   :alt: License: AGPL-3

===================================
Event: Ticket Default Account Rules
===================================

* Extension module for ``event_analytic_distribution_mass_creation``
* Adds an "Income Account" column to the event tag rules of event ticket
  products.
* The income account of a customer invoice line of a ticket is then
  suggested based on the ticket product + event tag combination, instead
  of always coming from the product or its category.

Configuration
=============

* Configure the event tag categories and the rules of the ticket products
  as described in ``event_analytic_distribution_mass_creation``.
* In the "Event Analytic Accounting" tab of an event ticket product, set
  the income account on the rule lines whose tickets should be booked to
  a different income account than the product's own.
* Like the product's own income account, the column is shown and can be
  set only by users who see the accounting features.

Usage
=====

* Sell tickets with a sales order and create the invoice as usual.
* When an invoice line of the ticket is created, its product is changed,
  or the "Update Taxes and Accounts" button next to the fiscal position
  of the invoice is clicked, the rule of the ticket's product for the event's tag is
  searched for. If the rule has an income account, it is set on the line.
  The fiscal position of the invoice is applied to it.

Known issues / Roadmap
======================

* Note that this module does not directly deal with analytic distributions
  even though it depends on ``event_analytic_distribution_mass_creation``, 
  it utilizes the dependency module's rule model that suits this purpose well,
  and these two features are useful to use in tandem. Consider separating the
  functionalities altogether if future use case demands it.
* Invoices created by hand, without a sales order, get no account suggestion,
  because the event is known only through the sales order line.
* If used in multicompany environments, further testing/development
  is encouraged.

Credits
=======

Contributors
------------

* Timo Talvitie <timo.talvitie@futural.fi>

Maintainer
----------

.. image:: https://futural.fi/templates/tawastrap/images/logo.png
   :alt: Futural Oy
   :target: https://futural.fi/

This module is maintained by Futural Oy
