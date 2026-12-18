/** @odoo-module **/

import {
  parseDate,
  parseDateTime,
  serializeDate,
  serializeDateTime,
} from "@web/core/l10n/dates";
import {patch} from "@web/core/utils/patch";
import {registry} from "@web/core/registry";
import {resizeTextArea} from "@web/core/utils/autoresize";
import {rpc} from "@web/core/network/rpc";
import {utils as uiUtils} from "@web/core/ui/ui_service";
import {Interaction} from "@web/public/interaction";
import {ModalRegistration} from "@website_event/interactions/modal_registration";

const FIELD_SELECTOR = "input:not([type='hidden']), textarea, select";

function getEnabledFields(rootEl) {
  return Array.from(rootEl.querySelectorAll(FIELD_SELECTOR)).filter(
    (el) => !el.disabled
  );
}

function focusQuestion(questionWrapperEl) {
  getEnabledFields(questionWrapperEl)[0]?.focus();
}

function resetErrors(formEl) {
  formEl
    .querySelectorAll(".o_survey_question_error")
    .forEach((el) => el.replaceChildren());
  formEl
    .querySelectorAll(".o_survey_question_invalid")
    .forEach((el) => el.classList.remove("o_survey_question_invalid"));
  formEl.querySelectorAll("[aria-invalid='true']").forEach((el) => {
    el.removeAttribute("aria-invalid");
    el.removeAttribute("aria-describedby");
    el.classList.remove("is-invalid");
  });
  const summaryEl = formEl.querySelector(".o_survey_error_summary");
  summaryEl?.classList.add("d-none");
  summaryEl?.querySelector("ul").replaceChildren();
}

/**
 * The question title, preceded by the attendee's heading when the form has
 * several attendees.
 *
 * @param {HTMLElement} questionWrapperEl
 * @returns {String}
 */
function getQuestionLabel(questionWrapperEl) {
  const title =
    questionWrapperEl.querySelector(".o_survey_question_title")?.textContent.trim() ||
    "";
  const attendeeEl = questionWrapperEl.closest("[name='survey_question_div']");
  const formEl = questionWrapperEl.closest("form");
  if (formEl.querySelectorAll("[name='survey_question_div']").length < 2) {
    return title;
  }
  const heading = attendeeEl.querySelector("h5").textContent.replace(/\s+/g, " ");
  return `${heading.trim()}: ${title}`;
}

function addSummaryLink(summaryListEl, questionWrapperEl) {
  const linkEl = document.createElement("a");
  linkEl.href = `#${questionWrapperEl.id}`;
  linkEl.className = "alert-link";
  // The message is shown at the question: the summary only names it
  linkEl.textContent = getQuestionLabel(questionWrapperEl);
  linkEl.addEventListener("click", (ev) => {
    ev.preventDefault();
    focusQuestion(questionWrapperEl);
  });
  const itemEl = document.createElement("li");
  itemEl.appendChild(linkEl);
  summaryListEl.appendChild(itemEl);
}

/**
 * Mark the questions with errors and move the focus to the error summary,
 * or to the question when there is no summary.
 *
 * @param {HTMLFormElement} formEl
 * @param {Object} errors messages keyed by the id of the question element
 */
function showErrors(formEl, errors) {
  const summaryEl = formEl.querySelector(".o_survey_error_summary");
  const summaryListEl = summaryEl?.querySelector("ul");
  // In the order of the form, not of the errors
  const questionWrapperEls = Array.from(
    formEl.querySelectorAll(".js_question-wrapper")
  ).filter((el) => el.id in errors);
  for (const questionWrapperEl of questionWrapperEls) {
    const message = errors[questionWrapperEl.id];
    const errorEl = questionWrapperEl.querySelector(".o_survey_question_error");
    const iconEl = document.createElement("i");
    iconEl.className = "fa fa-exclamation-circle me-1";
    iconEl.setAttribute("aria-hidden", "true");
    errorEl.replaceChildren(iconEl, document.createTextNode(message));
    for (const fieldEl of getEnabledFields(questionWrapperEl)) {
      fieldEl.setAttribute("aria-invalid", "true");
      fieldEl.setAttribute("aria-describedby", errorEl.id);
      if (fieldEl.classList.contains("form-control")) {
        fieldEl.classList.add("is-invalid");
      }
    }
    questionWrapperEl.classList.add("o_survey_question_invalid");
    if (summaryListEl) {
      addSummaryLink(summaryListEl, questionWrapperEl);
    }
  }
  if (summaryEl && questionWrapperEls.length) {
    summaryEl.classList.remove("d-none");
    summaryEl.focus();
  } else if (questionWrapperEls.length) {
    focusQuestion(questionWrapperEls[0]);
  }
}

/**
 * The value of a date or datetime answer in the server format, as survey
 * sends it; an unreadable date is sent as typed, so that the server reports it.
 *
 * @param {HTMLInputElement} inputEl
 * @returns {String}
 */
function serializeDateAnswer(inputEl) {
  if (!inputEl.value) {
    return "";
  }
  const [parse, serialize] =
    inputEl.dataset.questionType === "date"
      ? [parseDate, serializeDate]
      : [parseDateTime, serializeDateTime];
  try {
    const date = parse(inputEl.value);
    return date ? serialize(date) : "";
  } catch {
    return inputEl.value;
  }
}

function collectFormValues(formEl) {
  const values = {};
  formEl.querySelectorAll("input, select, textarea").forEach((inputEl) => {
    const name = inputEl.getAttribute("name");
    // A hidden conditional question, or a closed comment, is not answered
    if (!name || inputEl.disabled || inputEl.closest(".js_question-wrapper.d-none")) {
      return;
    }
    const type = inputEl.getAttribute("type");
    if (type === "checkbox") {
      if (!values[name]) {
        values[name] = [];
      }
      if (inputEl.checked) {
        values[name].push(inputEl.value);
      }
    } else if (type === "radio") {
      if (inputEl.checked) {
        values[name] = inputEl.value;
      }
    } else if (["date", "datetime"].includes(inputEl.dataset.questionType)) {
      values[name] = serializeDateAnswer(inputEl);
    } else {
      values[name] = inputEl.value;
    }
  });
  return values;
}

function isRequiredQuestionAnswered(questionWrapperEl) {
  // Skip hidden conditional questions
  if (questionWrapperEl.classList.contains("d-none")) {
    return true;
  }

  const questionTypeEl = questionWrapperEl.querySelector("[data-question-type]");
  const questionType = questionTypeEl?.dataset.questionType;
  // Rendered as separate data attributes (event_templates.xml) so these
  // don't need parsing back out of the wrapper id - matrix rows splice the
  // row id in the middle, so they can't just be string-glued back together.
  const counter = questionWrapperEl.dataset.counter;
  const questionId = questionWrapperEl.dataset.questionId;
  const surveyId = questionWrapperEl.dataset.surveyId;

  const hasNonEmptyValue = (selector) =>
    Array.from(questionWrapperEl.querySelectorAll(selector))
      .filter((el) => !el.disabled)
      .some((el) => String(el.value || "").trim() !== "");

  switch (questionType) {
    case "simple_choice_radio":
      return (
        questionWrapperEl.querySelectorAll('input[type="radio"]:checked').length > 0
      );

    case "multiple_choice":
      return (
        questionWrapperEl.querySelectorAll('input[type="checkbox"]:checked').length > 0
      );

    case "matrix": {
      const tableEl = questionWrapperEl.querySelector("table");
      const subQuestions = tableEl
        ? JSON.parse(tableEl.dataset.subQuestions || "[]")
        : [];
      return subQuestions.every((subQuestionId) => {
        const rowName = `${counter}-${questionId}_${subQuestionId}-${surveyId}`;
        return (
          questionWrapperEl.querySelector(
            `input[name="${CSS.escape(rowName)}"]:checked`
          ) !== null
        );
      });
    }

    case "char_box":
    case "text_box":
      return hasNonEmptyValue("input, textarea");

    case "numerical_box":
      return hasNonEmptyValue("input[type='number']");

    case "date":
    case "datetime":
      return hasNonEmptyValue("input");

    default:
      // Unsupported type - server renders a warning instead of real
      // inputs, so fall back to a generic "some input has a value" check.
      return getEnabledFields(questionWrapperEl).some((el) => {
        const type = (el.getAttribute("type") || "").toLowerCase();
        if (type === "radio" || type === "checkbox") {
          return el.checked;
        }
        return String(el.value || "").trim() !== "";
      });
  }
}

function getRequiredErrors(formEl) {
  const errors = {};
  formEl.querySelectorAll('[data-required="True"]').forEach((questionWrapperEl) => {
    if (!isRequiredQuestionAnswered(questionWrapperEl)) {
      errors[questionWrapperEl.id] = questionWrapperEl.dataset.constrErrorMsg;
    }
  });
  return errors;
}

patch(ModalRegistration.prototype, {
  /**
   * Validate the survey answers in the browser and on the server, then
   * submit the form again with the answers as one JSON field.
   *
   * @param {SubmitEvent} ev
   */
  async onSubmit(ev) {
    const formEl = ev.currentTarget;
    if (!formEl.querySelector('[name="survey_question_div"]')) {
      return super.onSubmit(ev);
    }
    if (formEl.dataset.surveyValidated) {
      delete formEl.dataset.surveyValidated;
      formEl.querySelector("input[name='post-data']")?.remove();
      const input = document.createElement("input");
      input.type = "hidden";
      input.name = "post-data";
      input.value = JSON.stringify(collectFormValues(formEl));
      formEl.appendChild(input);
      // The form posts its fields too: the answers of hidden conditional
      // questions must not be among them
      formEl
        .querySelectorAll(".js_question-wrapper.d-none")
        .forEach((questionWrapperEl) =>
          getEnabledFields(questionWrapperEl).forEach((el) => (el.disabled = true))
        );
      return super.onSubmit(ev);
    }

    ev.preventDefault();
    // Core's submit listener disables the button with a spinner; it runs
    // only for the validated submit below
    ev.stopPropagation();
    const buttonEl = formEl.querySelector("button[type='submit']");
    if (buttonEl?.disabled) {
      return;
    }
    resetErrors(formEl);
    let errors = getRequiredErrors(formEl);
    if (!Object.keys(errors).length) {
      buttonEl.disabled = true;
      const validateUrl = formEl
        .getAttribute("action")
        .replace(/\/registration\/confirm$/, "/registration/survey/validate");
      try {
        errors = await rpc(validateUrl, {values: collectFormValues(formEl)});
      } finally {
        buttonEl.disabled = false;
      }
    }
    if (Object.keys(errors).length) {
      showErrors(formEl, errors);
      return;
    }
    formEl.dataset.surveyValidated = "1";
    formEl.requestSubmit(buttonEl);
  },
});

export class SurveyRegistrationQuestions extends Interaction {
  static selector = "#modal_attendees_registration [name='survey_question_div']";
  dynamicContent = {
    _root: {
      "t-on-change": this.refresh,
      "t-on-click": this.onClick,
    },
  };

  setup() {
    // Embedded server-side (event_registration_attendee_details_template.xml);
    // read once per attendee, each with its own interaction instance.
    try {
      this.conditionalQuestionInfo = JSON.parse(
        this.el.dataset.conditionalQuestionInfo || "{}"
      );
    } catch (err) {
      console.error(
        "event_registration_survey: failed to parse conditional question info",
        err
      );
      this.conditionalQuestionInfo = {};
    }
  }

  start() {
    this.el.querySelectorAll("textarea").forEach((el) => resizeTextArea(el));
    this.refresh();
    const modalEl = this.el.closest(".modal");
    const isFirstAttendee =
      modalEl?.querySelector("[name='survey_question_div']") === this.el;
    if (isFirstAttendee && !uiUtils.isSmall()) {
      // Bootstrap focuses the dialog itself once it is shown
      this.addListener(modalEl, "shown.bs.modal", () => this.focusFirstField(), {
        once: true,
      });
    }
  }

  focusFirstField() {
    const questionWrapperEl = this.el.querySelector(
      ".js_question-wrapper:not(.d-none)"
    );
    if (questionWrapperEl) {
      focusQuestion(questionWrapperEl);
    }
  }

  /**
   * A second click on the selected choice clears it, as in survey.
   *
   * @param {MouseEvent} ev
   */
  onClick(ev) {
    const inputEl = ev.target;
    if (
      inputEl.type === "radio" &&
      inputEl.classList.contains("o_survey_form_choice_item") &&
      inputEl.dataset.wasChecked === "true"
    ) {
      inputEl.checked = false;
      this.refresh();
    }
  }

  /**
   * Show the state of the choices, the comment of the "other" choice and the
   * conditional questions of the current answers.
   */
  refresh() {
    for (const inputEl of this.el.querySelectorAll(".o_survey_form_choice_item")) {
      inputEl
        .closest(".o_survey_choice_btn, .o_survey_matrix_btn")
        ?.classList.toggle("o_survey_selected", inputEl.checked);
      if (inputEl.type === "radio") {
        inputEl.dataset.wasChecked = String(inputEl.checked);
      }
    }
    for (const otherEl of this.el.querySelectorAll(".o_survey_js_form_other_comment")) {
      const commentEl = otherEl
        .closest(".o_survey_form_choice")
        .querySelector(".o_survey_other_comment");
      commentEl.classList.toggle("d-none", !otherEl.checked);
      commentEl.querySelector("textarea").disabled = !otherEl.checked;
    }
    this.updateConditionalQuestions();
  }

  /**
   * The ids of the questions triggered by the choices selected in the shown
   * questions.
   *
   * @returns {Set<String>}
   */
  getTriggeredQuestionKeys() {
    const keys = new Set();
    const checkedEls = this.el.querySelectorAll(
      ".o_survey_form_choice .o_survey_form_choice_item:checked"
    );
    for (const inputEl of checkedEls) {
      const questionWrapperEl = inputEl.closest(".js_question-wrapper");
      if (questionWrapperEl.classList.contains("d-none")) {
        continue;
      }
      const {counter, surveyId} = questionWrapperEl.dataset;
      const questionIds =
        this.conditionalQuestionInfo[surveyId]?.triggered_questions_by_answer[
          inputEl.value
        ] || [];
      for (const questionId of questionIds) {
        keys.add(`${counter}-${questionId}-${surveyId}`);
      }
    }
    return keys;
  }

  updateConditionalQuestions() {
    const questionWrapperEls = this.el.querySelectorAll(
      ".js_question-wrapper[data-conditional]"
    );
    // Hiding a question hides the questions its answers triggered: repeat
    // until nothing changes
    for (let pass = 0; pass <= questionWrapperEls.length; pass++) {
      const triggeredKeys = this.getTriggeredQuestionKeys();
      let changed = false;
      for (const questionWrapperEl of questionWrapperEls) {
        const hide = !triggeredKeys.has(questionWrapperEl.id);
        if (questionWrapperEl.classList.contains("d-none") !== hide) {
          questionWrapperEl.classList.toggle("d-none", hide);
          changed = true;
        }
      }
      if (!changed) {
        return;
      }
    }
  }
}

registry
  .category("public.interactions")
  .add(
    "event_registration_survey.survey_registration_questions",
    SurveyRegistrationQuestions
  );
