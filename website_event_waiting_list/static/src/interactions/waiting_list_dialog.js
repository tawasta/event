import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";

/**
 * Moves the focus to the button that closes without changes when a dialog of
 * the waiting list page opens. Bootstrap ignores the autofocus attribute in a
 * modal, and the safe choice must be the default for keyboard users.
 */
export class WaitingListDialog extends Interaction {
    static selector = "#confirm_waiting_modal, #cancel_waiting_modal";
    dynamicContent = {
        _root: {
            "t-on-shown.bs.modal": () => this.el.querySelector("[data-o-autofocus]").focus(),
        },
    };
}

registry
    .category("public.interactions")
    .add("website_event_waiting_list.waiting_list_dialog", WaitingListDialog);
