document.querySelectorAll("[data-loading-form]").forEach((form) => {
  form.addEventListener("submit", () => {
    const button = form.querySelector("button[type=submit],button:not([type])");
    if (!button) return;
    button.disabled = true;
    button.querySelector(".button-label")?.classList.add("d-none");
    button.querySelector(".button-loading")?.classList.remove("d-none");
  });
});
const description = document.querySelector("#description");
const count = document.querySelector("#char-count");
if (description && count) {
  const update = () => { count.textContent = description.value.length.toLocaleString() + " / 12,000"; };
  description.addEventListener("input", update);
  update();
}
