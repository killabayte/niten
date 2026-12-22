const events = [
  { at: "09:12", text: "Left the supplier" },
  { at: "09:40", text: "Two boxes missing" },
  { at: "10:05", text: "Supplier called" },
];

document.getElementById("copy-reference").addEventListener("click", () => {
  navigator.clipboard.writeText(document.getElementById("reference").textContent);
});

const list = document.getElementById("events");
for (const entry of events) {
  const item = document.createElement("li");
  item.textContent = `${entry.at} ${entry.text}`;
  list.append(item);
}
