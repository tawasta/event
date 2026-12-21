from odoo import http
from odoo.exceptions import AccessError, MissingError
from odoo.http import content_disposition, request


class EventCertificatePortalController(http.Controller):
    @http.route(
        ["/my/events/registration/<int:registration_id>/certificate"],
        type="http",
        auth="user",
        website=True,
    )
    def portal_event_registration_certificate(self, registration_id, **kwargs):
        registration = (
            request.env["event.registration"].sudo().browse(registration_id).exists()
        )
        if not registration:
            return request.not_found()

        try:
            registration._check_certificate_access(user=request.env.user)
        except (AccessError, MissingError):
            return request.not_found()

        # Portal users have no read access to ir.actions.report: pass the
        # xmlid so that core resolves the report with sudo, as portal does.
        report_service = request.env["ir.actions.report"].sudo()
        pdf_content, _content_type = report_service._render_qweb_pdf(
            "event_certificate_portal.action_report_event_certificate",
            [registration.id],
        )

        headers = [
            ("Content-Type", "application/pdf"),
            ("Content-Length", str(len(pdf_content))),
            (
                "Content-Disposition",
                content_disposition(
                    registration._get_certificate_report_filename(), "inline"
                ),
            ),
        ]
        return request.make_response(pdf_content, headers=headers)
