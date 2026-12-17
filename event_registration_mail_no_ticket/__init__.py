from odoo.fields import Command


def uninstall_hook(env):
    """Attach the ticket to the registration mail again, as in core."""
    template = env.ref("event.event_subscription", raise_if_not_found=False)
    ticket = env.ref(
        "event.action_report_event_registration_full_page_ticket",
        raise_if_not_found=False,
    )
    if not template or not ticket:
        return
    template.report_template_ids = [Command.link(ticket.id)]
