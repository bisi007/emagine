// Shift Handoff Log UI (specs/handoff-ui.md).
// All user text is written with textContent, never as HTML.
(function () {
  "use strict";

  var form = document.getElementById("handoff-form");
  var errorList = document.getElementById("form-errors");
  var formStatus = document.getElementById("form-status");
  var listStatus = document.getElementById("list-status");
  var rows = document.getElementById("handoff-rows");
  var table = document.getElementById("handoff-table");
  var summary = document.getElementById("summary");
  var summaryCount = document.getElementById("summary-count");
  var submitButton = document.getElementById("submit-button");

  function clear(node) {
    while (node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function showErrors(messages) {
    clear(errorList);
    messages.forEach(function (message) {
      var item = document.createElement("li");
      item.textContent = message;
      errorList.appendChild(item);
    });
  }

  function cell(text, className) {
    var td = document.createElement("td");
    td.textContent = text;
    if (className) {
      td.className = className;
    }
    return td;
  }

  function formatTime(value) {
    // 2026-12-14T08:00:00.000000Z -> 2026-12-14 08:00:00
    return String(value).replace("T", " ").replace(/\.\d+Z$/, "").replace(/Z$/, "");
  }

  function renderRows(items) {
    clear(rows);
    items.forEach(function (entry) {
      var tr = document.createElement("tr");
      tr.appendChild(cell(formatTime(entry.timestamp), "time"));
      tr.appendChild(cell(entry.severity, "severity severity-" + entry.severity));
      tr.appendChild(cell(entry.author));
      tr.appendChild(cell(entry.summary, "summary"));
      rows.appendChild(tr);
    });
    table.hidden = items.length === 0;
    listStatus.textContent = items.length === 0 ? "No handoffs yet." : "";
  }

  function loadList() {
    listStatus.textContent = "Loading...";
    return fetch("/handoffs", { headers: { Accept: "application/json" } })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("HTTP " + response.status);
        }
        return response.json();
      })
      .then(function (body) {
        renderRows(body.items);
      })
      .catch(function () {
        listStatus.textContent = "Could not load handoffs. Is the service running?";
      });
  }

  function errorMessages(body) {
    if (body && Array.isArray(body.details) && body.details.length) {
      return body.details.map(function (detail) {
        return detail.field + " " + detail.message;
      });
    }
    return ["The server rejected the handoff (" + ((body && body.error) || "unknown error") + ")."];
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    showErrors([]);
    formStatus.textContent = "";
    submitButton.disabled = true;

    var payload = {
      author: document.getElementById("author").value,
      severity: document.getElementById("severity").value,
      summary: summary.value
    };

    fetch("/handoffs", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify(payload)
    })
      .then(function (response) {
        return response.json().then(function (body) {
          return { ok: response.ok, body: body };
        });
      })
      .then(function (result) {
        if (!result.ok) {
          showErrors(errorMessages(result.body));
          return;
        }
        formStatus.textContent = "Saved handoff #" + result.body.id + ".";
        summary.value = "";
        summaryCount.textContent = "0 / 500";
        return loadList();
      })
      .catch(function () {
        showErrors(["Could not reach the service. Is it running?"]);
      })
      .then(function () {
        submitButton.disabled = false;
      });
  });

  summary.addEventListener("input", function () {
    summaryCount.textContent = summary.value.length + " / 500";
  });

  document.getElementById("refresh-button").addEventListener("click", loadList);

  loadList();
})();
