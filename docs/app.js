(function () {
  "use strict";

  var money = new Intl.NumberFormat("en-CA", { style: "currency", currency: "CAD", currencyDisplay: "narrowSymbol" });
  var fmt = function (n) { return n == null ? null : money.format(n); };
  var $ = function (id) { return document.getElementById(id); };
  var report = null;
  var show = "all";
  var open = null;

  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === "text") e.textContent = attrs[k];
      else if (k === "cls") e.className = attrs[k];
      else e.setAttribute(k, attrs[k]);
    });
    (kids || []).forEach(function (c) { if (c) e.appendChild(c); });
    return e;
  }

  function cell(value, cls) {
    if (value == null || value === "") return el("td", { cls: (cls || "") + " blank", text: "not found" });
    return el("td", { cls: cls || "", text: value });
  }

  function stats() {
    var c = report.counts;
    var pay = report.suppliers.reduce(function (s, r) { return s + r.ok_to_pay; }, 0);
    var hold = report.suppliers.reduce(function (s, r) { return s + r.on_hold; }, 0);
    var items = [["Invoices read", c.invoices], ["Need review", c.needs_review], ["Ok to pay", fmt(pay)], ["On hold", fmt(hold)]];
    var dl = $("stats");
    dl.textContent = "";
    items.forEach(function (it) {
      dl.appendChild(el("div", {}, [el("dt", { text: it[0] }), el("dd", { text: String(it[1]) })]));
    });
  }

  function detail(inv) {
    var td = el("td", { colspan: "6" });
    if (inv.reasons.length) {
      td.appendChild(el("p", { text: "Why it needs a look:" }));
      td.appendChild(el("ul", { cls: "why" }, inv.reasons.map(function (r) { return el("li", { text: r }); })));
    } else {
      td.appendChild(el("p", { text: "All checks passed: lines, subtotal, tax and total agree, nothing missing, not a repeat." }));
    }
    if (inv.line_items.length) {
      var body = inv.line_items.map(function (l) {
        return el("tr", {}, [el("td", { text: l.description }), el("td", { cls: "num", text: String(l.qty) }),
          el("td", { cls: "num", text: fmt(l.price) }), el("td", { cls: "num", text: fmt(l.amount) })]);
      });
      var foot = [["Subtotal", inv.subtotal], ["Tax", inv.tax], ["Total", inv.total]].map(function (r) {
        return el("tr", {}, [el("th", { scope: "row", colspan: "3", text: r[0] }), cell(fmt(r[1]), "num")]);
      });
      td.appendChild(el("div", { cls: "scroll lines" }, [el("table", {}, [
        el("thead", {}, [el("tr", {}, [el("th", { text: "Line" }), el("th", { cls: "num", text: "Qty" }),
          el("th", { cls: "num", text: "Price" }), el("th", { cls: "num", text: "Amount" })])]),
        el("tbody", {}, body.concat(foot))
      ])]));
    }
    var a = el("a", { href: "samples/" + encodeURIComponent(inv.file), target: "_blank", rel: "noopener", text: "Open " + inv.file });
    td.appendChild(el("p", {}, [a]));
    return el("tr", { cls: "detail", id: "d-" + inv.file }, [td]);
  }

  function rows() {
    var tb = $("rows");
    tb.textContent = "";
    var list = report.invoices.filter(function (r) {
      return show === "all" || (show === "ok" ? r.status === "ok" : r.status !== "ok");
    });
    list.forEach(function (inv) {
      var isOpen = open === inv.file;
      var tr = el("tr", { cls: "row", tabindex: "0", "aria-expanded": String(isOpen), "aria-controls": "d-" + inv.file }, [
        el("td", { text: inv.file }), cell(inv.supplier), cell(inv.invoice_no), cell(inv.date),
        cell(fmt(inv.total), "num"),
        el("td", {}, [el("span", { cls: "pill " + (inv.status === "ok" ? "ok" : "review"), text: inv.status === "ok" ? "OK" : "Needs review" })])
      ]);
      var toggle = function () {
        open = isOpen ? null : inv.file;
        rows();
        var again = tb.querySelector('tr.row[aria-controls="d-' + CSS.escape(inv.file) + '"]');
        if (again) again.focus();
      };
      tr.addEventListener("click", toggle);
      tr.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(); }
      });
      tb.appendChild(tr);
      if (isOpen) tb.appendChild(detail(inv));
    });
    $("status").textContent = list.length + " of " + report.invoices.length + " invoices shown";
  }

  function suppliers() {
    var tb = $("suppliers");
    tb.textContent = "";
    report.suppliers.forEach(function (s) {
      tb.appendChild(el("tr", {}, [el("td", { text: s.supplier }), el("td", { cls: "num", text: String(s.invoices) }),
        el("td", { cls: "num", text: fmt(s.ok_to_pay) }), el("td", { cls: "num", text: fmt(s.on_hold) }),
        el("td", { cls: "num", text: fmt(s.tax) })]));
    });
  }

  document.querySelectorAll(".seg button").forEach(function (b) {
    b.addEventListener("click", function () {
      show = b.dataset.show;
      document.querySelectorAll(".seg button").forEach(function (o) { o.setAttribute("aria-pressed", String(o === b)); });
      rows();
    });
  });

  // theme: follows the device until the button is used, then remembers
  var root = document.documentElement;
  var dark = function () {
    var t = root.dataset.theme;
    return t ? t === "dark" : window.matchMedia("(prefers-color-scheme: dark)").matches;
  };
  var label = function () { $("theme").textContent = dark() ? "Light theme" : "Dark theme"; };
  $("theme").addEventListener("click", function () {
    var next = dark() ? "light" : "dark";
    root.dataset.theme = next;
    try { localStorage.setItem("ir-theme", next); } catch (e) {}
    label();
  });
  label();

  fetch("report.json")
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function (data) { report = data; stats(); rows(); suppliers(); })
    .catch(function () {
      $("rows").innerHTML = '<tr><td colspan="6">Could not load report.json. Build the site with <code>python scripts/build_site.py</code>.</td></tr>';
    });
})();
