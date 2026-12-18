document.querySelectorAll("[data-confirm]").forEach((form) => {
  form.addEventListener("submit", (event) => {
    if (!window.confirm(form.dataset.confirm)) {
      event.preventDefault();
    }
  });
});
document.querySelectorAll("form").forEach((form) => {
  form.addEventListener("submit", () => {
    const button = form.querySelector("button[type=submit], input[type=submit]");
    if (button) {
      button.disabled = true;
      button.dataset.label = button.innerText || button.value;
      if (button.innerText) button.innerText = "Saving...";
    }
  });
});
const menu = document.querySelector(".menu-btn");
const side = document.querySelector(".sidebar");
if (menu && side) {
  menu.addEventListener("click", () => side.classList.toggle("open"));
}
