import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";

/**
 * Moves the focus to the button that keeps the registration when the
 * confirmation dialog opens. Bootstrap ignores the autofocus attribute in a
 * modal, and the safe choice must be the default for keyboard users.
 */
export class CancelDialog extends Interaction {
    static selector = "#cancel_modal";
    dynamicContent = {
        _root: {
            "t-on-shown.bs.modal": () => this.el.querySelector("[data-o-autofocus]").focus(),
        },
    };
}

registry
    .category("public.interactions")
    .add("website_event_cancellation.cancel_dialog", CancelDialog);
