const NOMBRES = { mindefensa: "MinDefensa", medicina_legal: "Medicina Legal", fiscalia: "Fiscalía" };
const tt = document.querySelector("#tt");
const ocultar = () => delete tt.dataset.on;

function mostrar(titulo, filas, x, y) {
  tt.querySelector("p").textContent = titulo;
  tt.querySelector("dl").replaceChildren(
    ...filas.flatMap(([fuente, valor]) => {
      const dt = document.createElement("dt");
      const dd = document.createElement("dd");
      const linea = document.createElement("i");
      linea.className = `l ${fuente}`;
      dt.append(linea, NOMBRES[fuente]);
      dd.textContent = valor;
      return [dt, dd];
    }),
  );
  const { width, height } = tt.getBoundingClientRect();
  const izquierda = x + 16 + width > innerWidth - 8 ? x - 16 - width : x + 16;
  const arriba = y + 16 + height > innerHeight - 8 ? y - 16 - height : y + 16;
  tt.style.translate = `${Math.max(8, izquierda)}px ${Math.max(8, arriba)}px`;
  tt.dataset.on = "";
}

for (const zona of document.querySelectorAll(".g-z")) {
  const filas = zona.dataset.f.split("|").map((f) => f.split(":"));
  const abrir = (x, y) => mostrar(zona.dataset.t, filas, x, y);
  zona.addEventListener("pointermove", (e) => abrir(e.clientX, e.clientY));
  zona.addEventListener("pointerleave", ocultar);
  zona.addEventListener("focus", () => {
    const r = zona.getBoundingClientRect();
    abrir(r.left + r.width / 2, r.top);
  });
  zona.addEventListener("blur", ocultar);
}

for (const par of document.querySelectorAll(".par-matriz")) {
  const tabla = par.querySelector("table");
  const abrir = (e) => {
    const td = e.target.closest("td[data-v]");
    if (!td) return ocultar();
    const [a, b] = td.dataset.v.split("|");
    const depto = td.parentElement.cells[0].textContent;
    const anio = tabla.tHead.rows[0].cells[td.cellIndex].textContent;
    mostrar(`${depto}, ${anio}`, [[par.dataset.a, a], [par.dataset.b, b]], e.clientX, e.clientY);
  };
  tabla.addEventListener("pointermove", abrir);
  tabla.addEventListener("click", abrir);
  tabla.addEventListener("pointerleave", ocultar);
}

const botones = document.querySelectorAll(".pares button");
function elegir(id) {
  ocultar();
  for (const b of botones) b.setAttribute("aria-pressed", String(b.dataset.par === id));
  for (const p of document.querySelectorAll(".par-matriz")) p.toggleAttribute("data-on", p.id === id);
  const marco = document.getElementById(id).querySelector(".marco");
  marco.scrollLeft = marco.scrollWidth;
}
for (const b of botones) b.addEventListener("click", () => elegir(b.dataset.par));
elegir(botones[0].dataset.par);
addEventListener("scroll", ocultar, { passive: true });
