.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
   :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
   :alt: License: AGPL-3

==========================
Event Registration Survey
==========================
* Use a Survey as the Event registration form.

Configuration
=============
\-

Usage
=====
1. Create a Survey/Surveys:
    - If Survey has a question with "Save as user firstname", it is used as the Event registration first name.
    - If Survey has a question with "Save as user lastname", it is used as the Event registration last name.
    - If Survey has a question with "Save as user email", it is used as the Event registration email.
    - If Survey has a question with "Save as user phone number", it is used as the Event registration phone number.
2. Attach it/them to an Event. Only the Surveys attached to the Event, and their
   questions, are accepted from the registration form.
3. The counts of answers and answer sheets of an Event follow the answers and
   the state of the registrations, so cancelling a registration updates them.
   The count of answers adds the survey answers to the answers of the
   registration questions (``website_event_questions_view``).
4. On an Event with time slots, the slot chosen in the registration form is
   kept in the registration.
5. The registration form is laid out with Bootstrap form controls: each
   attendee has a "Ticket #" heading, survey pages are shown as section
   headings, short questions are placed two per row and an error is shown as
   text below the question. Choice answers are highlighted like in the
   survey form.
6. The answers are validated with the rules of the survey (required answers,
   email, length, number and date limits) before the registration is
   created: the form shows the errors in a summary at the top and below each
   question, and the server refuses a registration whose answers are not
   valid. The ticket of each attendee is checked as in core, so a ticket of
   another event, or one that is not on sale, is refused.
7. The form can be used with the keyboard and a screen reader: every question
   has a linked label, choices are radio buttons and checkboxes, required
   questions are marked, and the dialog moves the focus to the first
   question when it opens and to the error summary after a failed submit.
8. Conditional questions are shown when a triggering choice is selected, also
   in a multiple choice question, and their answers are sent only when they
   are shown. The "other" choice opens a text field for the answer, and
   images of the choices are shown to visitors too.
9. The answers are saved by a queue job about a minute after the
   registration, so a running job runner is required. Running the job again
   does not save the answers twice. Each answer sheet has the email, name and
   phone number of its attendee, also when one user registers several
   attendees.
10. Visitors and portal users have no access to the surveys: the form reads
    them as superuser, so the correct answers of certifications are not
    exposed.
11. An Event or Event Template without a survey uses the registration
    questions of core. The survey answers of a registration are shown to
    survey users only.
12. The answer text of the answer lines is computed by the dependency that
    stores survey answers as text, not by this module, so a scale answer and
    the number 0 have their text too.

Known issues / Roadmap
======================
* The attendee dialog of core does not close with the Escape key.
* The error message of a required question is the one set on the question in
  the survey.

Credits

Contributors
------------

* Valtteri Lattu <valtteri.lattu@futural.fi>

Maintainer
----------

.. image:: https://futural.fi/templates/tawastrap/images/logo.png
   :alt: Futural Oy
   :target: https://futural.fi/

This module is maintained by Futural Oy.
