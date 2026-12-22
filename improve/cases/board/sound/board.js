const events = [
  { at: "09:12", text: "Left the supplier" },
  { at: "09:40", text: "Two boxes missing" },
  { at: "10:05", text: "Supplier called" },
];

document.getElementById("copy-reference").addEventListener("click", () => {
  navigator.clipboard.writeText(document.getElementById("reference").textContent);
});

const toggle = document.getElementById("toggle-history");
toggle.addEventListener("click", () => {
  const history = document.getElementById("history");
  history.hidden = !history.hidden;
  toggle.setAttribute("aria-expanded", String(!history.hidden));
});

const list = document.getElementById("events");
for (const entry of events) {
  const item = document.createElement("li");
  item.textContent = `${entry.at} ${entry.text}`;
  list.append(item);
}
