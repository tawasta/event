import pytz

from odoo import fields, http
from odoo.fields import Domain
from odoo.http import request
from odoo.tools import groupby as groupbyelem

from odoo.addons.portal.controllers.portal import CustomerPortal
from odoo.addons.portal.controllers.portal import pager as portal_pager

EVENT_STATUS_ORDER = {"ongoing": 1, "upcoming": 2, "ended": 3}


class PortalMyEvents(CustomerPortal):
    def _get_my_events_domain(self):
        return Domain("partner_id", "=", request.env.user.partner_id.id) & Domain(
            "state", "!=", "draft"
        )

    def _get_my_registrations(self, domain):
        """Return the user's own registrations matching the domain.

        Portal users get no access rights on event.registration: those would
        let them read every attendee's contact details over RPC. sudo() is
        bound to the user's own partner by _get_my_events_domain instead.
        """
        return (
            request.env["event.registration"]
            .sudo()
            .search(self._get_my_events_domain() & domain)
        )

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if "event_count" in counters:
            # Same records as the list shows, see _get_my_registrations
            values["event_count"] = (
                request.env["event.registration"]
                .sudo()
                .search_count(self._get_my_events_domain())
            )
        return values

    # Search bar. The dates of a registration are those of its slot, or of
    # the event when it has no slots (event_begin_date, event_end_date).

    def _get_event_searchbar_sortings(self):
        return {
            # Latest event first
            "date": {"label": request.env._("Event date")},
            "event": {"label": request.env._("Event")},
            "ticket": {"label": request.env._("Ticket")},
            "state": {"label": request.env._("Status")},
            "event_status": {"label": request.env._("Event Status")},
        }

    def _get_event_searchbar_filters(self):
        now = fields.Datetime.now()
        return {
            "all": {"label": request.env._("All"), "domain": Domain.TRUE},
            "current": {
                "label": request.env._("Upcoming and ongoing"),
                "domain": Domain("event_end_date", ">=", now),
            },
            "past": {
                "label": request.env._("Past"),
                "domain": Domain("event_end_date", "<", now),
            },
        }

    def _get_event_searchbar_groupby(self):
        return {
            "none": {"label": request.env._("None")},
            "event": {"label": request.env._("Event")},
            "ticket": {"label": request.env._("Ticket")},
            "state": {"label": request.env._("Status")},
            "event_status": {"label": request.env._("Event Status")},
        }

    def _get_event_searchbar_inputs(self):
        return {
            "all": {"input": "all", "label": request.env._("Search in All")},
            "event": {"input": "event", "label": request.env._("Search in Event")},
            "ticket": {"input": "ticket", "label": request.env._("Search in Ticket")},
            "status": {"input": "status", "label": request.env._("Search in Status")},
            "event_status": {
                "input": "event_status",
                "label": request.env._("Search in Event Status"),
            },
        }

    # Statuses

    def _get_state_labels(self):
        """Labels of the registration states as an attendee reads them.

        A state that another module adds keeps the label of its field, unless
        that module overrides this method.
        """
        state_field = request.env["event.registration"]._fields["state"]
        labels = dict(state_field._description_selection(request.env))
        labels.update(
            {
                "open": request.env._("Confirmed"),
                "done": request.env._("Attended"),
                "cancel": request.env._("Cancelled"),
            }
        )
        return labels

    def _get_state_badge_classes(self):
        """Badge colour of each state; a state missing here is grey."""
        return {"open": "text-bg-success", "cancel": "text-bg-danger"}

    def _get_event_status_labels(self):
        return {
            "upcoming": request.env._("Upcoming"),
            "ongoing": request.env._("Ongoing"),
            "ended": request.env._("Ended"),
        }

    def _get_event_status(self, registration):
        now = fields.Datetime.now()
        if registration.event_end_date < now:
            return "ended"
        if registration.event_begin_date > now:
            return "upcoming"
        return "ongoing"

    def _get_event_status_domain(self, status):
        now = fields.Datetime.now()
        return {
            "upcoming": Domain("event_begin_date", ">", now),
            "ongoing": Domain("event_begin_date", "<=", now)
            & Domain("event_end_date", ">=", now),
            "ended": Domain("event_end_date", "<", now),
        }[status]

    def _matching_keys(self, labels, search):
        search = search.lower()
        # Only the shown label: the technical keys are English words
        return [key for key, label in labels.items() if search in label.lower()]

    def _get_event_search_domain(self, search_in, search):
        domains = []
        if search_in in ("event", "all"):
            domains.append(Domain("event_id.name", "ilike", search))
        if search_in in ("ticket", "all"):
            domains.append(Domain("event_ticket_id.name", "ilike", search))
        if search_in in ("status", "all"):
            states = self._matching_keys(self._get_state_labels(), search)
            if states:
                domains.append(Domain("state", "in", states))
        if search_in in ("event_status", "all"):
            statuses = self._matching_keys(self._get_event_status_labels(), search)
            domains += [self._get_event_status_domain(status) for status in statuses]
        return Domain.OR(domains) if domains else Domain.FALSE

    # Ordering and grouping, in Python: a user has few registrations, and the
    # orders go through relations and the current time, which the ORM's
    # order clause cannot express.

    def _get_sort_key(self, sortby, state_labels):
        states = list(state_labels)
        return {
            "date": lambda reg: (reg.event_begin_date, reg.id),
            "event": lambda reg: ((reg.event_id.name or "").lower(), reg.id),
            "ticket": lambda reg: ((reg.event_ticket_id.name or "").lower(), reg.id),
            "state": lambda reg: (states.index(reg.state), reg.id),
            "event_status": lambda reg: (
                EVENT_STATUS_ORDER[self._get_event_status(reg)],
                reg.event_begin_date,
                reg.id,
            ),
        }[sortby]

    def _get_group_key(self, groupby, state_labels):
        """Return (key of a group, label of the group) for the groupby option."""
        states = list(state_labels)
        status_labels = self._get_event_status_labels()
        return {
            "event": lambda reg: (
                (reg.event_id.date_begin, reg.event_id.id),
                reg.event_id.name,
            ),
            "ticket": lambda reg: (
                (reg.event_ticket_id.name or "").lower(),
                reg.event_ticket_id.name or request.env._("No Ticket"),
            ),
            "state": lambda reg: (states.index(reg.state), state_labels[reg.state]),
            "event_status": lambda reg: (
                EVENT_STATUS_ORDER[self._get_event_status(reg)],
                status_labels[self._get_event_status(reg)],
            ),
        }.get(groupby)

    def _sort_registrations(self, registrations, sortby, group_key, state_labels):
        registrations = registrations.sorted(
            self._get_sort_key(sortby, state_labels), reverse=sortby == "date"
        )
        if group_key:
            # sorted() is stable: the rows keep the chosen order in each group
            registrations = registrations.sorted(lambda reg: group_key(reg)[0])
        return registrations

    def _group_registrations(self, registrations, group_key):
        if not group_key:
            return [{"label": False, "registrations": registrations}]
        return [
            {"label": key[1], "registrations": registrations.browse().concat(*group)}
            for key, group in groupbyelem(registrations, group_key)
        ]

    # Pages

    def _is_same_day(self, registration):
        """Whether the event or slot ends on the day it starts, in the
        event's time zone, so that its end needs no date."""
        tz = pytz.timezone(registration.event_id.date_tz or "UTC")
        start = pytz.utc.localize(registration.event_begin_date).astimezone(tz)
        end = pytz.utc.localize(registration.event_end_date).astimezone(tz)
        return start.date() == end.date()

    def _get_date_domain(self, date_begin, date_end):
        """Filter of the registration time; the dates come from the URL."""
        try:
            begin = fields.Datetime.to_datetime(date_begin)
            end = fields.Datetime.to_datetime(date_end)
        except ValueError:
            return Domain.TRUE
        if not begin or not end:
            return Domain.TRUE
        return Domain("create_date", ">", begin) & Domain("create_date", "<=", end)

    @http.route(
        ["/my/events", "/my/events/page/<int:page>"],
        type="http",
        auth="user",
        website=True,
    )
    def portal_my_events(
        self,
        page=1,
        date_begin=None,
        date_end=None,
        sortby=None,
        filterby=None,
        groupby=None,
        search=None,
        search_in="all",
        **kw,
    ):
        values = self._prepare_portal_layout_values()
        searchbar_sortings = self._get_event_searchbar_sortings()
        searchbar_filters = self._get_event_searchbar_filters()
        searchbar_groupby = self._get_event_searchbar_groupby()
        searchbar_inputs = self._get_event_searchbar_inputs()
        sortby = sortby if sortby in searchbar_sortings else "date"
        filterby = filterby if filterby in searchbar_filters else "all"
        groupby = groupby if groupby in searchbar_groupby else "none"
        search_in = search_in if search_in in searchbar_inputs else "all"

        domain = searchbar_filters[filterby]["domain"]
        domain &= self._get_date_domain(date_begin, date_end)
        if search:
            domain &= self._get_event_search_domain(search_in, search)

        state_labels = self._get_state_labels()
        group_key = self._get_group_key(groupby, state_labels)
        registrations = self._sort_registrations(
            self._get_my_registrations(domain), sortby, group_key, state_labels
        )
        pager = portal_pager(
            url="/my/events",
            url_args={
                "date_begin": date_begin,
                "date_end": date_end,
                "sortby": sortby,
                "filterby": filterby,
                "groupby": groupby,
                "search": search,
                "search_in": search_in,
            },
            total=len(registrations),
            page=page,
            step=self._items_per_page,
        )
        page_registrations = registrations[
            pager["offset"] : pager["offset"] + self._items_per_page
        ]

        values.update(
            {
                "registrations": page_registrations,
                "registration_groups": self._group_registrations(
                    page_registrations, group_key
                ),
                "event_status": {
                    registration.id: self._get_event_status(registration)
                    for registration in page_registrations
                },
                "event_status_labels": self._get_event_status_labels(),
                "same_day": {
                    registration.id: self._is_same_day(registration)
                    for registration in page_registrations
                },
                "state_labels": state_labels,
                "state_badge_classes": self._get_state_badge_classes(),
                # Tells an empty search apart from a user without registrations
                "has_any_registration": bool(page_registrations)
                or bool(
                    request.env["event.registration"]
                    .sudo()
                    .search_count(self._get_my_events_domain(), limit=1)
                ),
                "page_name": "Events",
                "default_url": "/my/events",
                "pager": pager,
                "searchbar_sortings": searchbar_sortings,
                "searchbar_filters": searchbar_filters,
                "searchbar_groupby": searchbar_groupby,
                "searchbar_inputs": searchbar_inputs,
                "sortby": sortby,
                "filterby": filterby,
                "groupby": groupby,
                "search": search,
                "search_in": search_in,
            }
        )
        return request.render("website_my_events.portal_my_events", values)
