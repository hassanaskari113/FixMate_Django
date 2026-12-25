const menu = document.querySelector(".menu");
const links = document.getElementById("links");
menu.addEventListener("click", () => {
  menu.setAttribute("aria-expanded", links.classList.toggle("open"));
});