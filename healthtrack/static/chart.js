"use strict";
// Draws the 30-day severity line chart as SVG, without any library.

function svgElement(tag, attributes = {}, text = "") {
  const element = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
  element.textContent = text;
  return element;
}

function formatDay(isoDate) {
  // Adding a time makes the browser read the date as local, not UTC.
  return new Date(`${isoDate}T00:00:00`).toLocaleDateString(undefined, { day: "numeric", month: "short" });
}

function drawTrend(container, readout, days) {
  const width = Math.max(container.clientWidth, 260);
  const height = 220;
  const margin = { top: 10, right: 10, bottom: 24, left: 24 };
  const step = (width - margin.left - margin.right) / (days.length - 1);
  const x = (index) => margin.left + index * step;
  // Severity 1 sits at the bottom and 10 at the top; the scale never changes.
  const y = (severity) => margin.top + ((10 - severity) * (height - margin.top - margin.bottom)) / 9;

  const chart = svgElement("svg", {
    viewBox: `0 0 ${width} ${height}`, width, height, role: "img",
    "aria-label": "Daily average severity over the last 30 days. Values are listed in the table below.",
  });

  for (const level of [1, 4, 7, 10]) {
    chart.append(
      svgElement("line", { class: "grid", x1: margin.left, x2: width - margin.right, y1: y(level), y2: y(level) }),
      svgElement("text", { x: margin.left - 6, y: y(level) + 4, "text-anchor": "end" }, level),
    );
  }
  for (const [index, anchor] of [[0, "start"], [14, "middle"], [days.length - 1, "end"]]) {
    chart.append(svgElement("text", { x: x(index), y: height - 6, "text-anchor": anchor }, formatDay(days[index].date)));
  }

  // Start a new line segment after a day without data, leaving a visible gap.
  let path = "";
  let gap = true;
  days.forEach((day, index) => {
    if (day.average_severity !== null) {
      path += `${gap ? "M" : "L"}${x(index)} ${y(day.average_severity)}`;
    }
    gap = day.average_severity === null;
  });

  const crosshair = svgElement("line", { class: "crosshair", y1: margin.top, y2: height - margin.bottom });
  chart.append(crosshair, svgElement("path", { class: "trend-line", d: path }));
  days.forEach((day, index) => {
    if (day.average_severity !== null) {
      chart.append(svgElement("circle", { class: "dot", cx: x(index), cy: y(day.average_severity), r: 4 }));
    }
  });

  function describe(index) {
    const day = days[index];
    crosshair.setAttribute("x1", x(index));
    crosshair.setAttribute("x2", x(index));
    readout.textContent = day.count
      ? `${formatDay(day.date)}: average ${day.average_severity} (${day.count} ${day.count === 1 ? "entry" : "entries"})`
      : `${formatDay(day.date)}: no entries`;
  }

  // Hovering or tapping anywhere picks the nearest day.
  for (const type of ["pointermove", "pointerdown"]) {
    chart.addEventListener(type, (event) => {
      const offset = event.clientX - chart.getBoundingClientRect().left - margin.left;
      describe(Math.min(days.length - 1, Math.max(0, Math.round(offset / step))));
    });
  }

  describe(days.findLastIndex((day) => day.count > 0));
  container.replaceChildren(chart);
}
