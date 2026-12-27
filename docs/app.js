(function () {
  "use strict";

  var money = new Intl.NumberFormat("en-CA", { style: "currency", currency: "CAD", currencyDisplay: "narrowSymbol" });
  var fmt = function (n) { return n == null ? null : money.format(n); };
  var $ = function (id) { return document.getElementById(id); };
  var report = null;
  var show = "all";
  var open = null;
  var sample = null;   // the batch that came with the page
  var links = {};      // file name -> object URL, for PDFs opened by the visitor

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
    var a = el("a", { href: links[inv.file] || "samples/" + encodeURIComponent(inv.file), target: "_blank", rel: "noopener", text: "Open " + inv.file });
    td.appendChild(el("p", {}, [a]));
    return el("tr", { cls: "detail", id: "d-" + inv.file }, [td]);
  }

  function shown() {
    return report.invoices.filter(function (r) {
      return show === "all" || (show === "ok" ? r.status === "ok" : r.status !== "ok");
    });
  }

  function rows() {
    var tb = $("rows");
    tb.textContent = "";
    var list = shown();
    $("csv").disabled = !list.length;
    if (!list.length) tb.appendChild(el("tr", {}, [el("td", { colspan: "6", text: "No invoices here." })]));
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
      // data-h is the column name, shown beside each value when the table becomes cards on a phone
      tb.appendChild(el("tr", {}, [el("td", { text: s.supplier }),
        el("td", { cls: "num", text: String(s.invoices), "data-h": "Invoices" }),
        el("td", { cls: "num", text: fmt(s.ok_to_pay), "data-h": "Ok to pay" }),
        el("td", { cls: "num" + (s.on_hold ? " held" : ""), text: fmt(s.on_hold), "data-h": "On hold" }),
        el("td", { cls: "num", text: fmt(s.tax), "data-h": "Tax (ok)" })]));
    });
  }

  document.querySelectorAll(".seg button").forEach(function (b) {
    b.addEventListener("click", function () {
      show = b.dataset.show;
      document.querySelectorAll(".seg button").forEach(function (o) { o.setAttribute("aria-pressed", String(o === b)); });
      rows();
    });
  });

  $("csv").addEventListener("click", async function () {
    var name = { all: "invoices.csv", review: "invoices_to_review.csv", ok: "invoices_ok.csv" }[show];
    var list = shown();
    var reader = await import("./reader.js");
    // the BOM tells Excel it's UTF-8
    var url = URL.createObjectURL(new Blob(["\ufeff" + reader.toCsv(list)], { type: "text/csv;charset=utf-8" }));
    var a = el("a", { href: url, download: name });
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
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

  function display(data) {
    report = data;
    open = null;
    stats(); rows(); suppliers();
  }

  // your own PDFs: read in the page, nothing leaves the browser
  var busy = false;
  var say = function (text) { $("own-status").textContent = text; };

  function dropLinks() {
    Object.keys(links).forEach(function (k) { URL.revokeObjectURL(links[k]); });
    links = {};
  }

  // two folders can both hold an invoice.pdf
  function freeName(name, taken) {
    var n = 2, out = name;
    while (taken[out]) out = name.replace(/(\.pdf)?$/i, " (" + n++ + ")$1");
    taken[out] = true;
    return out;
  }

  async function readFiles(list) {
    if (busy) return;
    var pdfs = Array.from(list).filter(function (f) { return /\.pdf$/i.test(f.name) || f.type === "application/pdf"; });
    var skipped = list.length - pdfs.length;
    if (!pdfs.length) { say(list.length ? "Those files aren't PDFs." : ""); return; }
    busy = true;
    $("choose").disabled = true;
    try {
      say("Loading the PDF reader…");
      var mods = await Promise.all([import("./vendor/pdfjs/pdf.min.mjs"), import("./pdf-text.js"), import("./reader.js")]);
      var pdfjs = mods[0], pdfText = mods[1].pdfText, reader = mods[2];
      pdfjs.GlobalWorkerOptions.workerSrc = "vendor/pdfjs/pdf.worker.min.mjs";
      var taken = {}, found = [], urls = {};
      for (var i = 0; i < pdfs.length; i++) {
        say("Reading " + (i + 1) + " of " + pdfs.length + "…");
        var name = freeName(pdfs[i].name, taken);
        urls[name] = URL.createObjectURL(pdfs[i]);
        try {
          found.push(reader.parseText(await pdfText(pdfjs, new Uint8Array(await pdfs[i].arrayBuffer())), name));
        } catch (e) {
          found.push(reader.blank(name, reader.NOT_OPENED));
        }
      }
      dropLinks();
      links = urls;
      display(reader.buildReport(found));
      var review = report.counts.needs_review;
      say("Showing your " + (found.length === 1 ? "invoice" : found.length + " invoices") + ": " +
        (review ? review + (review === 1 ? " needs" : " need") + " review." : "all checks passed.") +
        (skipped ? " Skipped " + skipped + (skipped === 1 ? " file that isn't a PDF." : " files that aren't PDFs.") : ""));
      $("samples").hidden = false;
    } catch (e) {
      say("The PDF reader didn't load. Check the connection and try again.");
    } finally {
      busy = false;
      $("choose").disabled = false;
    }
  }

  $("choose").addEventListener("click", function () { $("files").click(); });
  $("files").addEventListener("change", function () {
    var list = Array.from(this.files);
    this.value = ""; // so the same file can be picked again
    readFiles(list);
  });
  $("samples").addEventListener("click", function () {
    if (busy || !sample) return;
    dropLinks();
    display(sample);
    say("Back to the sample invoices.");
    this.hidden = true;
    $("choose").focus();
  });
  var hasFiles = function (e) { return e.dataTransfer && Array.from(e.dataTransfer.types).indexOf("Files") >= 0; };
  window.addEventListener("dragover", function (e) {
    if (!hasFiles(e)) return;
    e.preventDefault();
    $("own").classList.add("over");
  });
  window.addEventListener("dragleave", function (e) { if (!e.relatedTarget) $("own").classList.remove("over"); });
  window.addEventListener("drop", function (e) {
    if (!hasFiles(e)) return;
    e.preventDefault();
    $("own").classList.remove("over");
    readFiles(Array.from(e.dataTransfer.files));
  });

  fetch("report.json")
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function (data) { sample = data; if (!report) display(data); })
    .catch(function () {
      $("rows").innerHTML = '<tr><td colspan="6">Could not load report.json. Build the site with <code>python scripts/build_site.py</code>.</td></tr>';
    });
})();
